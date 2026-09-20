#!/usr/bin/env python3
"""Fetch an exact AlpinE commit; render, deliver and run its native build."""
import base64
import json
import os
import re
import shlex
import subprocess
import urllib.request
from pathlib import Path
from jinja2 import Environment, StrictUndefined

root = Path(__file__).resolve().parents[1]
run_id = os.environ['BKC_RUN_ID']
ref = os.environ.get('BKC_INPUT_REF', 'main')
resume_run = os.environ.get('BKC_INPUT_RESUME_RUN', '')
assets_run = os.environ.get('BKC_INPUT_ASSETS_RUN', '')
addons_run = os.environ.get('BKC_INPUT_ADDONS_RUN', '')
addons_order = os.environ.get('BKC_INPUT_ADDONS_ORDER', 'addons-order')
assert re.fullmatch('[a-z][a-z0-9-]*', addons_order)
assert not addons_run or re.fullmatch('[a-f0-9-]+', addons_run)
assert sum(bool(x) for x in (assets_run, addons_run, resume_run)) <= 1
assert not assets_run or re.fullmatch('[a-f0-9-]+', assets_run)
assert not (assets_run and resume_run)
assert not resume_run or re.fullmatch('[a-f0-9-]+', resume_run)
assert re.fullmatch('[a-f0-9-]+', run_id)
assert re.fullmatch('[a-zA-Z0-9._/-]+', ref)
ssh = ['ssh', '-i', os.environ.get('LAB_SSH_IDENTITY', '/app/keys/bkc_id_rsa'),
       '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',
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
archive = get('archive/'+commit+'.tar.gz')
script = Environment(undefined=StrictUndefined).from_string(
    (root/'templates/build.sh.j2').read_text()).render(run_id=run_id, commit=commit, resume_run=resume_run, assets_run=assets_run, addons_run=addons_run, addons_order=addons_order).encode()
host = 'root@10.20.0.130'
path = '/var/lib/alpine-build/runs/'+run_id
for name, data in [('source.tar.gz', archive), ('build.sh', script),
                   ('check-resume.py', (root/'scripts/check-resume.py').read_bytes())]:
    subprocess.run(ssh+[host, 'install -d -m 0700 '+path+' && cat > '+path+'/'+name+' && chmod 0600 '+path+'/'+name], input=data, check=True)
subprocess.run(ssh+[host, 'chmod 0700 '+path+'/build.sh && '+shlex.quote(path+'/build.sh')], check=True)
