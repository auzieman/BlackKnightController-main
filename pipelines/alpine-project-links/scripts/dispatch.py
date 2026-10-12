"""Stage the project-link public update through the existing trusted BKC SSH key."""
import os
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
run_id = os.environ['BKC_RUN_ID']
assert re.fullmatch('[a-f0-9-]+', run_id)
ssh = ['ssh', '-i', '/app/keys/bkc_id_rsa', '-o', 'BatchMode=yes',
       '-o', 'ConnectTimeout=10', '-o', 'StrictHostKeyChecking=yes',
       '-o', 'UserKnownHostsFile=' + str(root / 'known_hosts'), 'root@74.208.45.165']
stage = '/var/lib/bkc/alpine-project-links/' + run_id
subprocess.run(ssh + ['install -d -m 0700 ' + stage], check=True, timeout=30)
subprocess.run(ssh + ['cat > ' + stage + '/publish.py'],
               input=(root / 'templates/publish.py').read_bytes(), check=True, timeout=30)
subprocess.run(ssh + ['python3 ' + stage + '/publish.py ' + run_id], check=True, timeout=240)
