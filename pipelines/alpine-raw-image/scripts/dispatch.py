#!/usr/bin/env python3
"""Fetch an exact AlpinE commit; render, deliver and run its native build."""
import base64
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import urllib.request
from pathlib import Path
from jinja2 import Environment, StrictUndefined

root = Path(__file__).resolve().parents[1]
run_id = os.environ['BKC_RUN_ID']
ref = os.environ.get('BKC_INPUT_REF', 'main')
package_run = os.environ.get("BKC_INPUT_PACKAGE_RUN", "289a9238-3e71-4934-a882-de36a64c3481")
boot_mode = os.environ.get("BKC_INPUT_BOOT_MODE", "BIOS")
assert re.fullmatch("[a-f0-9-]+", package_run)
assert boot_mode in ("BIOS", "UEFI")
assert re.fullmatch('[a-f0-9-]+', run_id)
assert re.fullmatch('[a-zA-Z0-9._/-]+', ref)
ssh = ['ssh', '-i', os.environ.get('LAB_SSH_IDENTITY', '/app/keys/bkc_id_rsa'),
       '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',
       '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=3',
       '-o', 'StrictHostKeyChecking=accept-new',
       '-o', 'UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts']
raw = subprocess.check_output(ssh + ['root@192.168.1.14',
    'KUBECONFIG=/etc/kubernetes/admin.conf kubectl -n gitea get secret gitea-source-automation -o json'])
token = base64.b64decode(json.loads(raw)['data']['token']).decode()
def get(path):
    req = urllib.request.Request('http://192.168.1.14:30301/api/v1/repos/auzietek/AlpinE/'+path,
                                 headers={'Authorization': 'token '+token})
    return urllib.request.urlopen(req, timeout=60).read()
commit = json.loads(get('git/commits/'+ref))['sha']
assert re.fullmatch('[a-f0-9]{40}', commit)
host = 'root@10.20.0.130'
prior = '/var/lib/alpine-build/runs/'+package_run
log = subprocess.check_output(ssh+[host, 'cat '+prior+'/build.log']).decode()
assert 'COMPLETE: signed native APKs' in log, 'Package run is incomplete'
repository = next(line.split(': ', 1)[1] for line in log.splitlines() if line.startswith('SIGNED REPOSITORY: '))
assert re.fullmatch(r'/var/lib/alpine-build/packages/[a-f0-9]{64}/aports', repository)
key_paths = subprocess.check_output(ssh+[host,
    'find /var/lib/alpine-build/builder-home/.abuild -maxdepth 1 -name "*.rsa.pub" -type f']).decode().splitlines()
assert len(key_paths) == 1, 'Select the repository public key explicitly if keys rotate'
key_name = Path(key_paths[0]).name
assert re.fullmatch(r'[A-Za-z0-9_.-]+\.rsa\.pub', key_name)
public_key = subprocess.check_output(ssh+[host, 'cat -- '+shlex.quote(key_paths[0])])
assert b'PRIVATE KEY' not in public_key
public_url = os.environ.get('BKC_INPUT_REPOSITORY_URL',
    'https://auzix.auzietek.com/alpine/repo/v3.24').rstrip('/')
assert re.fullmatch(r'https?://[A-Za-z0-9./:_-]+', public_url), 'Invalid repository URL'
index_hash = subprocess.check_output(ssh+[host,
    'sha256sum '+shlex.quote(repository+'/x86_64/APKINDEX.tar.gz')]).decode().split()[0]
if '--public-mirror' in sys.argv:
    public_ssh = ssh + ['-F', '/dev/null', '-o', 'IdentitiesOnly=yes',
                        '-o', 'KexAlgorithms=curve25519-sha256']
    destination = 'root@74.208.45.165'
    shelf = '/srv/auzix/site/alpine'
    def publish_pages():
        script = Environment(undefined=StrictUndefined).from_string(
            (root/'templates/public-pages.py.j2').read_text()).render().encode()
        stage = '/var/lib/bkc/alpine-public-pages/'+run_id
        subprocess.run(public_ssh+[destination, 'install -d -m 0700 '+stage+' && cat > '+stage+'/pages.py'],
                       input=script, check=True, timeout=30)
        subprocess.run(public_ssh+[destination, 'cat > '+stage+'/auzix-home.html'],
                       input=(root/'templates/auzix-home.html').read_bytes(), check=True, timeout=30)
        for asset in sorted((root/'assets').glob('eifyd-*.jpg')):
            subprocess.run(public_ssh+[destination, 'cat > '+stage+'/'+asset.name],
                           input=asset.read_bytes(), check=True, timeout=60)
        subprocess.run(public_ssh+[destination, 'python3 '+stage+'/pages.py'], check=True, timeout=30)
        for suffix in ('/alpine/', '/alpine/repo/', '/alpine/repo/v3.24/', '/alpine/repo/v3.24/x86_64/'):
            assert urllib.request.urlopen('https://auzix.auzietek.com'+suffix, timeout=30).status == 200
    if os.environ.get('BKC_INPUT_PAGES_ONLY', 'false').lower() == 'true':
        publish_pages()
        sys.exit(0)
    snapshot = shelf+'/repo/releases/'+run_id
    subprocess.run(public_ssh+[destination, 'test -d /srv/auzix/site && install -d -m 0755 '+snapshot+'.staging'],
                   check=True, timeout=30)
    manifest = subprocess.check_output(ssh+[host, 'cd '+shlex.quote(repository)+
        ' && sha256sum x86_64/*.apk x86_64/APKINDEX.tar.gz'], timeout=120)
    prepare = Environment(undefined=StrictUndefined).from_string(
        (root/'templates/mirror-prepare.py.j2').read_text()).render(snapshot=snapshot, shelf=shelf)
    prepare_path = snapshot+'.prepare.py'
    subprocess.run(public_ssh+[destination, 'cat > '+prepare_path], input=prepare.encode(), check=True, timeout=30)
    changed = subprocess.check_output(public_ssh+[destination, 'python3 '+prepare_path], input=manifest, timeout=120)
    subprocess.run(public_ssh+[destination, 'rm -- '+prepare_path], check=True, timeout=30)
    print('Transferring '+str(len(changed.splitlines()))+' changed repository files.', flush=True)
    producer = subprocess.Popen(ssh+[host, 'tar -czf - -C '+shlex.quote(repository)+' -T -'],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    producer.stdin.write(changed); producer.stdin.close()
    try:
        subprocess.run(public_ssh+[destination, 'tar -xzf - -C '+snapshot+'.staging'], stdin=producer.stdout,
                       check=True, timeout=1800)
    finally:
        producer.stdout.close()
    assert producer.wait() == 0, 'Repository export failed'
    subprocess.run(public_ssh+[destination, 'cd '+snapshot+'.staging && sha256sum -c -'],
                   input=manifest, check=True, timeout=120)
    subprocess.run(public_ssh+[destination, 'cat > '+snapshot+'.staging/'+shlex.quote(key_name)],
                   input=public_key, check=True, timeout=30)
    remote_hash = subprocess.check_output(public_ssh+[destination,
        'sha256sum '+snapshot+'.staging/x86_64/APKINDEX.tar.gz'], timeout=30).decode().split()[0]
    assert remote_hash == index_hash, 'Mirror index differs from producer'
    script = Environment(undefined=StrictUndefined).from_string(
        (root/'templates/publish.sh.j2').read_text()).render(snapshot=snapshot, shelf=shelf, run_id=run_id)
    subprocess.run(public_ssh+[destination, 'cat > '+snapshot+'.staging/activate.sh'],
                   input=script.encode(), check=True, timeout=30)
    subprocess.run(public_ssh+[destination, 'sh '+snapshot+'.staging/activate.sh'], check=True, timeout=30)
    assert hashlib.sha256(urllib.request.urlopen(public_url+'/x86_64/APKINDEX.tar.gz', timeout=30).read()).hexdigest() == index_hash
    assert urllib.request.urlopen(public_url+'/'+key_name, timeout=30).read() == public_key
    publish_pages()
    print('PUBLIC SIGNED FEED: '+public_url, flush=True)
    sys.exit(0)
repository_url = public_url
if '--live-update' in sys.argv and not os.environ.get('BKC_INPUT_REPOSITORY_URL'):
    # Preserve the native signed index and APK bytes, including split packages.
    publication = '/srv/netboot/alpine/v3.24/'+run_id
    ns1 = 'root@192.168.1.10'
    producer = subprocess.Popen(ssh+[host, 'tar -czf - -C '+shlex.quote(repository)+' x86_64'], stdout=subprocess.PIPE)
    try:
        subprocess.run(ssh+[ns1, 'install -d -m 0755 '+publication+'.staging && tar -xzf - -C '+publication+'.staging'],
                       stdin=producer.stdout, check=True)
    finally:
        producer.stdout.close()
    assert producer.wait() == 0, 'Repository export failed'
    subprocess.run(ssh+[ns1, 'cat > '+publication+'.staging/'+shlex.quote(key_name)], input=public_key, check=True)
    subprocess.run(ssh+[ns1,
        "semanage fcontext -a -t httpd_sys_content_t '/srv/netboot/alpine(/.*)?' || "
        "semanage fcontext -m -t httpd_sys_content_t '/srv/netboot/alpine(/.*)?'"], check=True)
    subprocess.run(ssh+[ns1, 'test ! -e '+publication+' && mv '+publication+'.staging '+publication+
                           ' && restorecon -R '+publication], check=True)
    repository_url = 'http://192.168.1.10/netboot/alpine/v3.24/'+run_id
    assert urllib.request.urlopen(repository_url+'/x86_64/APKINDEX.tar.gz', timeout=30).status == 200
    print('SIGNED FEED: '+repository_url, flush=True)
if '--live-update' in sys.argv:
    use_public = bool(os.environ.get('BKC_INPUT_REPOSITORY_URL'))
    if use_public:
        repository_url = public_url
        assert hashlib.sha256(urllib.request.urlopen(repository_url+'/x86_64/APKINDEX.tar.gz', timeout=30).read()).hexdigest() == index_hash
        assert urllib.request.urlopen(repository_url+'/'+key_name, timeout=30).read() == public_key
    packages = os.environ.get('BKC_INPUT_PACKAGES', 'alpine-spin-themes').split()
    assert packages and all(re.fullmatch('[a-z0-9][a-z0-9+_.-]*', p) for p in packages)
    script = Environment(undefined=StrictUndefined).from_string(
        (root/'templates/live-update.sh.j2').read_text()).render(
            repository_url=repository_url, packages=' '.join(packages), use_public=use_public,
            desktop_check=os.environ.get('BKC_INPUT_DESKTOP_CHECK', 'false').lower() == 'true').encode()
    serial = (root.parent/'alpine-session-check/scripts/serial.py').read_bytes()
    stage = '/var/lib/bkc/alpine-live-update/'+run_id
    for name, data in [('serial.py', serial), ('update.sh', script)]:
        subprocess.run(ssh+['root@192.168.1.9', 'install -d -m 0700 '+stage+' && cat > '+stage+'/'+name], input=data, check=True)
    subprocess.run(ssh+['root@192.168.1.9', 'python3 -u '+stage+'/serial.py '+stage+'/update.sh'], check=True)
    if os.environ.get('BKC_INPUT_DESKTOP_CHECK', 'false').lower() == 'true':
        snapshot = (root.parent/'alpine-live-update/scripts/snapshot.py').read_bytes()
        subprocess.run(ssh+['root@192.168.1.9', 'cat > '+stage+'/snapshot.py'], input=snapshot, check=True)
        subprocess.run(ssh+['root@192.168.1.9', 'python3 '+stage+'/snapshot.py '+stage+'/desktop.ppm'], check=True)
    sys.exit(0)
archive = get('archive/'+commit+'.tar.gz')
repository_url = public_url
assert hashlib.sha256(urllib.request.urlopen(repository_url+'/x86_64/APKINDEX.tar.gz', timeout=30).read()).hexdigest() == index_hash, 'Publish the selected package repository before building public media'
assert urllib.request.urlopen(repository_url+'/'+key_name, timeout=30).read() == public_key, 'Public signing key differs'
script = Environment(undefined=StrictUndefined).from_string(
    (root/'templates/build.sh.j2').read_text()).render(run_id=run_id, commit=commit,
        key_name=key_name, repository_url=repository_url, boot_mode=boot_mode).encode()
path = '/var/lib/alpine-build/image-runs/'+run_id
for name, data in [('source.tar.gz', archive), ('build.sh', script), ('repository-key.pub', public_key)]:
    subprocess.run(ssh+[host, 'install -d -m 0700 '+path+' && cat > '+path+'/'+name+' && chmod 0600 '+path+'/'+name],
                   input=data, check=True)
subprocess.run(ssh+[host, 'chmod 0700 '+path+'/build.sh && '+path+'/build.sh'], check=True)
