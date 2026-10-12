"""Hash-pinned native source bundle -> private remote container build -> artifacts."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
run = os.environ['BKC_RUN_ID']
assert re.fullmatch('[a-f0-9-]+', run)
manifest = json.loads((root / 'source.json').read_text())
bundle = root / 'source.tgz'
if not manifest.get('remote_bundle'):
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == manifest['sha256']
ssh = ['ssh', '-i', '/app/keys/bkc_id_rsa', '-o', 'BatchMode=yes',
       '-o', 'StrictHostKeyChecking=yes', '-o', 'UserKnownHostsFile=' + str(root / 'known_hosts'),
       '-o', 'ConnectTimeout=10', 'root@192.168.1.15']
stage = '/var/lib/bkc/alpine-apps-build/' + run
subprocess.run(ssh + ['install -d -m 0700 ' + stage], check=True, timeout=30)
remote_bundle = manifest.get('remote_bundle')
if remote_bundle:
    assert remote_bundle == '/var/lib/bkc/e-native-inputs/' + manifest['sha256'] + '.tgz'
    actual = subprocess.check_output(ssh + ['sha256sum ' + remote_bundle], timeout=30).decode().split()[0]
    assert actual == manifest['sha256']
    subprocess.run(ssh + ['tar -xzf ' + remote_bundle + ' -C ' + stage], check=True, timeout=60)
else:
    subprocess.run(ssh + ['tar -xzf - -C ' + stage], input=bundle.read_bytes(), check=True, timeout=60)
cache = '/var/lib/bkc/alpine-apps-build/75f2ec94-6b84-4e1b-ac3a-6e95882923be/distfiles'
subprocess.run(ssh + ['install -d -m 0755 ' + stage + '/distfiles'], check=True, timeout=30)
for repo, name in [('E-Jamz', 'ejamz'), ('BlackKnight-E-Theme', 'blackknight-wallpapers')]:
    source = cache + '/' + name + '-0.1.0.tar.gz'
    assert subprocess.check_output(ssh + ['sha256sum ' + source], timeout=30).decode().split()[0] == manifest['sources'][repo]['sha256']
    subprocess.run(ssh + ['cp ' + source + ' ' + stage + '/distfiles/'], check=True, timeout=30)
image = manifest['compiler_image']
assert re.fullmatch('sha256:[a-f0-9]{64}', image)
subprocess.run(ssh + ['install -d -m 0700 /var/lib/bkc/alpine-app-signing && chown 1000:1000 /var/lib/bkc/alpine-app-signing'], check=True, timeout=30)
command = ('docker run --rm --cpus=2 --memory=2g -v ' + stage + ':/work -w /work '
           + '-v /var/lib/bkc/alpine-app-signing:/home/builder/.abuild ' + image + ' sh /work/build/apps.sh')
if manifest.get('resume_run'):
    prior = manifest['resume_run']; assert re.fullmatch('[a-f0-9-]+', prior)
    previous = '/var/lib/bkc/alpine-apps-build/' + prior
    for name in ['ejamz', 'blackknight-wallpapers']:
        before = subprocess.check_output(ssh + ['sha256sum ' + previous + '/aports/' + name + '/APKBUILD'], timeout=30).decode().split()[0]
        after = subprocess.check_output(ssh + ['sha256sum ' + stage + '/aports/' + name + '/APKBUILD'], timeout=30).decode().split()[0]
        assert before == after, name + ': changed recipe cannot reuse packages'
    command = ('docker run --rm --cpus=2 --memory=2g -v ' + stage + ':/work -v ' + previous + ':/previous:ro -w /work ' + image + ' sh /work/build/finalize.sh')
subprocess.run(ssh + [command + ' >' + stage + '/build.log 2>&1; result=$?; tail -n 120 ' + stage + '/build.log; exit $result'], check=True, timeout=1800)
subprocess.run(ssh + ['docker image inspect --format="{{.Id}}" ' + image + ' >' + stage + '/build/out/compiler-image.txt'], check=True, timeout=30)
artifacts = root / 'artifacts' / run
artifacts.mkdir(parents=True, exist_ok=True)
result = subprocess.check_output(ssh + ['tar -czf - -C ' + stage + '/build/out .'], timeout=60)
(artifacts / 'native-output.tgz').write_bytes(result)
(artifacts / 'source.json').write_text(json.dumps(manifest, indent=2) + '\n')
print('SOURCE SHA256: ' + manifest['sha256'])
print('REMOTE STAGE: ' + stage)
print('ARTIFACTS: ' + str(artifacts))
print('COMPLETE: retained native build artifacts; graphical/audio acceptance separate.')
