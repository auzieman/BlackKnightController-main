#!/usr/bin/env python3
import base64
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import urllib.request
from jinja2 import Environment, StrictUndefined

root = Path(__file__).resolve().parents[1]
run = os.environ['BKC_RUN_ID']
ref = os.environ.get('BKC_INPUT_REF', 'main')
assert re.fullmatch('[a-f0-9-]+', run)
assert re.fullmatch('[A-Za-z0-9._/-]+', ref)
ssh = ['ssh', '-i', '/app/keys/bkc_id_rsa', '-o', 'BatchMode=yes',
       '-o', 'ConnectTimeout=10', '-o', 'StrictHostKeyChecking=accept-new',
       '-o', 'UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts']
secret = subprocess.check_output(ssh+['root@192.168.1.14',
    'KUBECONFIG=/etc/kubernetes/admin.conf kubectl -n gitea get secret gitea-source-automation -o json'])
token = base64.b64decode(json.loads(secret)['data']['token']).decode()
def get(path):
    request = urllib.request.Request('http://192.168.1.14:30301/api/v1/repos/auzietek/AlpinE/'+path,
                                    headers={'Authorization': 'token '+token})
    return urllib.request.urlopen(request, timeout=60).read()
commit = json.loads(get('git/commits/'+ref))['sha']
assert re.fullmatch('[a-f0-9]{40}', commit)
archive = tarfile.open(fileobj=io.BytesIO(get('archive/'+commit+'.tar.gz')))
def source(name):
    members = [m for m in archive.getmembers() if m.name.endswith('/image/'+name) and m.isfile()]
    assert len(members) == 1
    return base64.b64encode(archive.extractfile(members[0]).read()).decode()
script = Environment(undefined=StrictUndefined).from_string(
    (root/'templates/setup.sh.j2').read_text()).render(
        commit=commit, native=source('packages'), apps=source('workstation-flatpaks'), setup=source('workstation-setup.sh')).encode()
serial = (root.parent/'alpine-session-check/scripts/serial.py').read_bytes()
path = '/var/lib/bkc/alpine-workstation-setup/'+run
for name, data in [('serial.py', serial), ('setup.sh', script), ('grow-disk.py', (root/'scripts/grow-disk.py').read_bytes())]:
    subprocess.run(ssh+['root@192.168.1.9', 'install -d -m 0700 '+path+' && cat > '+path+'/'+name], input=data, check=True)
subprocess.run(ssh+['root@192.168.1.9', 'python3 '+path+'/grow-disk.py'], check=True)
subprocess.run(ssh+['root@192.168.1.9', 'python3 -u '+path+'/serial.py '+path+'/setup.sh 7000'], check=True)
