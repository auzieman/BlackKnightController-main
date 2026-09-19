#!/usr/bin/env python3
"""Stage the source-hub operation; retain its common log and receipt."""
import json
import os
import re
import shlex
import subprocess
from pathlib import Path

run = os.environ['BKC_RUN_ID']
assert re.fullmatch('[a-f0-9-]+', run)
root = Path(__file__).resolve().parents[1]
base = '/var/lib/bkc/alpine-sources/runs/' + run
action = os.environ.get('BKC_INPUT_ACTION', 'mirrors')
assert action in ('bootstrap', 'mirrors')
cfg = {'action': action, 'ref': os.environ.get('BKC_INPUT_REF', 'main'),
       'public_key': os.environ.get('BKC_INPUT_LAPTOP_PUBLIC_KEY', '')}
ssh = ['ssh', '-i', os.environ.get('LAB_SSH_IDENTITY', '/app/keys/bkc_id_rsa'),
       '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',
       '-o', 'StrictHostKeyChecking=accept-new',
       '-o', 'UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts', 'root@192.168.1.14']
for name, data in [('sources.py', (root / 'scripts/sources.py').read_bytes()),
                   ('inputs.json', json.dumps(cfg).encode())]:
    subprocess.run(ssh + ['install -d -m 0700 '+base+' && cat > '+base+'/'+name+' && chmod 0600 '+base+'/'+name], input=data, check=True)
command = 'set -o pipefail; python3 -u '+base+'/sources.py 2>&1 | tee '+base+'/sources.log'
subprocess.run(ssh + ['bash -c ' + shlex.quote(command)], check=True)
