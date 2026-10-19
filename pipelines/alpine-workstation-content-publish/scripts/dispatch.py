"""Stage verified public payload, then run scoped repository/content promotion."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
run = os.environ['BKC_RUN_ID']
assert re.fullmatch('[a-f0-9-]+', run)
mode = sys.argv[1]
assert mode in ('repository', 'content')
manifest = json.loads((root / 'payload.json').read_text())
ssh = ['ssh', '-i', '/app/keys/bkc_id_rsa', '-o', 'BatchMode=yes',
       '-o', 'ConnectTimeout=10', '-o', 'StrictHostKeyChecking=yes',
       '-o', 'UserKnownHostsFile=' + str(root / 'known_hosts'), 'root@74.208.45.165']
edge = ssh[:-1] + ['root@192.168.1.15']
remote = manifest['remote_payload']
assert remote == '/var/lib/bkc/alpine-workstation-content-publish-inputs/' + manifest['sha256'] + '.tgz'
payload_bytes = subprocess.check_output(edge + ['cat ' + remote], timeout=60)
assert hashlib.sha256(payload_bytes).hexdigest() == manifest['sha256']
stage = '/var/lib/bkc/alpine-workstation-content-publish/' + run
subprocess.run(ssh + ['install -d -m 0700 ' + stage], check=True, timeout=30)
for name, data in [('payload.tgz', payload_bytes),
                   ('publish.py', (root / 'templates' / ('publish-' + mode + '.py')).read_bytes())]:
    subprocess.run(ssh + ['cat > ' + stage + '/' + name], input=data, check=True, timeout=60)
subprocess.run(ssh + ['python3 ' + stage + '/publish.py ' + run + ' ' + stage], check=True, timeout=480)
if mode == 'repository':
    subprocess.run(edge + ['install -d -m 0700 ' + stage], check=True, timeout=30)
    subprocess.run(edge + ['cat > ' + stage + '/consume.sh'],
                   input=(root / 'templates/consume-public.sh').read_bytes(), check=True, timeout=30)
    image = 'alpine:3.24.2@sha256:d56c381f961d307a21b3ca004cf1e3910f106644aefb1f43e654c8a56c4fd395'
    command = 'docker run --rm --cpus=1 --memory=512m -v ' + stage + ':/work:ro ' + image + ' sh /work/consume.sh'
    subprocess.run(edge + [command + ' >' + stage + '/consumer.log 2>&1; result=$?; tail -n 20 ' + stage + '/consumer.log; exit $result'],
                   check=True, timeout=180)
