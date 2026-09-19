#!/usr/bin/env python3
"""Render, retain and apply Gitea on edge. Credentials never enter run logs."""
import json
import os
import re
import secrets
import shlex
import subprocess
import sys
from pathlib import Path
from jinja2 import Environment, StrictUndefined

root = Path(__file__).resolve().parents[1]
cfg = json.loads((root / 'defaults.json').read_text())
run_id = os.environ['BKC_RUN_ID']
assert re.fullmatch('[a-f0-9-]+', run_id)
base = '/var/lib/bkc/edge-gitea/runs/' + run_id
ssh = ['ssh', '-i', os.environ.get('LAB_SSH_IDENTITY', '/app/keys/bkc_id_rsa'),
       '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',
       '-o', 'StrictHostKeyChecking=accept-new',
       '-o', 'UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts']

def remote(host, command, data=None, timeout=600):
    p = subprocess.run(ssh + ['root@' + host, command], input=data,
                       capture_output=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors='replace')[-2000:])
    return p.stdout

def kube(*args, data=None):
    return remote(cfg['control'], 'KUBECONFIG=/etc/kubernetes/admin.conf kubectl ' + shlex.join(args), data)

def deliver(host, name, data):
    path = base + '/' + name
    remote(host, 'install -d -m 0700 ' + base + ' && cat > ' + path + ' && chmod 0600 ' + path, data)
    return path

phase = sys.argv[1]
if phase == 'deploy':
    for name in ('gitea', 'gitea-db'):
        pvc = json.loads(kube('-n', 'gitea', 'get', 'pvc', name, '-o', 'json'))
        assert pvc['status']['phase'] == 'Bound', name
    manifest = Environment(undefined=StrictUndefined).from_string(
        (root / 'templates/gitea.yaml.j2').read_text()).render(**cfg).encode()
    path = deliver(cfg['control'], 'gitea.yaml', manifest)
    print(kube('apply', '-f', path).decode(), flush=True)
    print(kube('-n', 'gitea', 'rollout', 'status', 'deployment/gitea', '--timeout=300s').decode(), flush=True)
elif phase == 'account':
    users = kube('-n', 'gitea', 'exec', 'deployment/gitea', '--', 'gitea', 'admin', 'user', 'list').decode()
    if not any(len(line.split()) > 1 and line.split()[1] == cfg['admin'] for line in users.splitlines()):
        existing = json.loads(kube('-n', 'gitea', 'get', 'secret', 'gitea-bootstrap', '--ignore-not-found', '-o', 'json') or b'null')
        if existing:
            import base64
            password = base64.b64decode(existing['data']['password']).decode()
        else:
            password = secrets.token_urlsafe(30)
            secret = {'apiVersion': 'v1', 'kind': 'Secret', 'metadata': {'name': 'gitea-bootstrap', 'namespace': 'gitea'},
                      'type': 'Opaque', 'stringData': {'username': cfg['admin'], 'password': password}}
            kube('create', '-f', '-', data=json.dumps(secret).encode())
        # Password enters stdin only; shell expansion occurs inside the container.
        command = 'IFS= read -r password; exec gitea admin user create --username ' + shlex.quote(cfg['admin']) + ' --email ' + shlex.quote(cfg['email']) + ' --admin --must-change-password --password "$password"'
        kube('-n', 'gitea', 'exec', '-i', 'deployment/gitea', '--', 'sh', '-c', command, data=(password+'\n').encode())
    print('Admin account ready: ' + cfg['admin'] + '; initial password retained in gitea/gitea-bootstrap, never printed.')
elif phase == 'publish':
    for name in ('publish.py',):
        path = deliver(cfg['edge'], name, (root / 'scripts' / name).read_bytes())
    deliver(cfg['edge'], 'defaults.json', json.dumps(cfg).encode())
    print(remote(cfg['edge'], 'python3 ' + path, timeout=600).decode(), flush=True)
elif phase == 'verify':
    print(kube('-n', 'gitea', 'get', 'pods,svc,pvc').decode())
    print(remote(cfg['edge'], 'curl --max-time 20 --resolve lab.auzietek.com:443:192.168.1.15 --fail --silent --show-error ' + shlex.quote(cfg['root_url'] + 'api/healthz')).decode())
    path = deliver(cfg['control'], 'acceptance.py', (root / 'scripts/acceptance.py').read_bytes())
    print(remote(cfg['control'], 'python3 ' + path).decode(), flush=True)
else:
    raise ValueError(phase)
