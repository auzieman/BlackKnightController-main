#!/usr/bin/env python3
"""Real Git push/clone and native Alpine registry roundtrip, using a test owner."""
import base64
import hashlib
import io
import json
import os
import secrets
import subprocess
import tarfile
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

os.environ['KUBECONFIG'] = '/etc/kubernetes/admin.conf'
def kube(*args, data=None):
    return subprocess.check_output(['kubectl', '-n', 'gitea', *args], input=data)

secret = json.loads(kube('get', 'secret', 'gitea-bkc', '--ignore-not-found', '-o', 'json') or b'null')
if secret:
    password = base64.b64decode(secret['data']['password']).decode()
else:
    password = secrets.token_urlsafe(30)
    secret = {'apiVersion': 'v1', 'kind': 'Secret', 'metadata': {'name': 'gitea-bkc', 'namespace': 'gitea'},
              'type': 'Opaque', 'stringData': {'username': 'bkc', 'password': password}}
    kube('create', '-f', '-', data=json.dumps(secret).encode())
users = kube('exec', 'deployment/gitea', '--', 'gitea', 'admin', 'user', 'list').decode()
if not any(len(line.split()) > 1 and line.split()[1] == 'bkc' for line in users.splitlines()):
    kube('exec', '-i', 'deployment/gitea', '--', 'sh', '-c',
         'IFS= read -r password; exec gitea admin user create --username bkc --email bkc@lab.auzietek.com --must-change-password=false --password "$password"',
         data=(password+'\n').encode())

base = 'http://192.168.1.14:30301'
auth = 'Basic ' + base64.b64encode(('bkc:' + password).encode()).decode()
def request(path, method='GET', data=None, content_type='application/json'):
    req = urllib.request.Request(base + path, data=data, method=method,
          headers={'Authorization': auth, 'Content-Type': content_type})
    return urllib.request.urlopen(req, timeout=60).read()

try:
    request('/api/v1/repos/bkc/service-acceptance')
except urllib.error.HTTPError as e:
    if e.code != 404:
        raise
    request('/api/v1/user/repos', 'POST', json.dumps({'name': 'service-acceptance', 'private': True, 'default_branch': 'main'}).encode())

env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_CONFIG_COUNT='1',
           GIT_CONFIG_KEY_0='http.extraHeader', GIT_CONFIG_VALUE_0='Authorization: ' + auth)
def git(*args):
    p = subprocess.run(['git', *args], env=env, capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors='replace').replace(auth, '[redacted]'))
    return p.stdout

with tempfile.TemporaryDirectory(prefix='gitea-proof-') as work:
    source = work + '/source'
    url = base + '/bkc/service-acceptance.git'
    git('clone', url, source)
    git('-C', source, 'checkout', '-B', 'main')
    Path(source, 'README.md').write_text('Gitea deployment acceptance: Git push/clone and package registry.\n')
    git('-C', source, 'add', 'README.md')
    git('-C', source, '-c', 'user.name=BKC', '-c', 'user.email=bkc@lab.auzietek.com', 'commit', '--allow-empty', '-m', 'Verify persistent Git service')
    git('-C', source, 'push', 'origin', 'refs/heads/main:refs/heads/main')
    git('clone', '--branch', 'main', url, work + '/clone')
    assert git('-C', source, 'rev-parse', 'HEAD') == git('-C', work + '/clone', 'rev-parse', 'HEAD')
print('PASS: authenticated Git push and fresh clone have identical commit IDs.')

# Small, real upstream APK exercises Gitea APK parsing, signing and indexing.
# This remains under the acceptance owner, not the AlpinE release repository.
upstream = 'https://dl-cdn.alpinelinux.org/alpine/v3.22/main/x86_64/'
index = urllib.request.urlopen(upstream + 'APKINDEX.tar.gz', timeout=60).read()
with tarfile.open(fileobj=io.BytesIO(index), mode='r:gz', ignore_zeros=True) as archive:
    records = archive.extractfile('APKINDEX').read().decode().split('\n\n')
record = next(r for r in records if '\nP:zlib\n' in '\n' + r + '\n')
version = next(line[2:] for line in record.splitlines() if line.startswith('V:'))
filename = 'zlib-' + version + '.apk'
apk = urllib.request.urlopen(upstream + filename, timeout=60).read()
try:
    request('/api/packages/bkc/alpine/validation/main', 'PUT', apk, 'application/octet-stream')
except urllib.error.HTTPError as e:
    if e.code != 409:
        raise
key = request('/api/packages/bkc/alpine/key')
assert b'PUBLIC KEY' in key
idx = request('/api/packages/bkc/alpine/validation/main/x86_64/APKINDEX.tar.gz')
with tarfile.open(fileobj=io.BytesIO(idx), mode='r:gz', ignore_zeros=True) as archive:
    assert b'P:zlib\n' in archive.extractfile('APKINDEX').read()
download = request('/api/packages/bkc/alpine/validation/main/x86_64/' + filename)
# Gitea signs the APK; compare actual file payloads rather than archive bytes.
def files(blob):
    with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz', ignore_zeros=True) as archive:
        return {m.name: hashlib.sha256(archive.extractfile(m).read()).hexdigest()
                for m in archive if m.isfile() and not m.name.startswith('.SIGN.')}
assert files(apk) == files(download), 'Registry changed APK payload'
print('PASS: real APK upload, signed index/public key and download; payload hashes match.')
print('Acceptance repository: bkc/service-acceptance; APK feed: bkc/alpine/validation/main.')
