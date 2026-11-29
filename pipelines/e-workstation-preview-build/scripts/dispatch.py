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
stage = '/var/lib/bkc/e-workstation-preview-build/' + run
subprocess.run(ssh + ['install -d -m 0700 ' + stage], check=True, timeout=30)
remote_bundle = manifest.get('remote_bundle')
if remote_bundle:
    assert remote_bundle == '/var/lib/bkc/e-native-inputs/' + manifest['sha256'] + '.tgz'
    actual = subprocess.check_output(ssh + ['sha256sum ' + remote_bundle], timeout=30).decode().split()[0]
    assert actual == manifest['sha256']
    subprocess.run(ssh + ['tar -xzf ' + remote_bundle + ' -C ' + stage], check=True, timeout=60)
else:
    subprocess.run(ssh + ['tar -xzf - -C ' + stage], input=bundle.read_bytes(), check=True, timeout=60)
image = 'sha256:95b932cbd2899218225a6783074acfba1cd26abae142f1ec26ba8f13c3c83f8f'
command = ('docker run --rm --cpus=2 --memory=2g -v ' + stage + ':/work -w /work '
           + image + ' sh /work/build/prototype/build.sh')
subprocess.run(ssh + [command], check=True, timeout=900)
artifacts = root / 'artifacts' / run
artifacts.mkdir(parents=True, exist_ok=True)
result = subprocess.check_output(ssh + ['tar -czf - -C ' + stage + '/build/out .'], timeout=60)
(artifacts / 'native-output.tgz').write_bytes(result)
(artifacts / 'source.json').write_text(json.dumps(manifest, indent=2) + '\n')
print('SOURCE SHA256: ' + manifest['sha256'])
print('REMOTE STAGE: ' + stage)
print('ARTIFACTS: ' + str(artifacts))
print('COMPLETE: retained native build artifacts; graphical/audio acceptance separate.')
