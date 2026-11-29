"""Run the reviewed rotation on IONOS through the BKC worker identity."""
import hashlib
import os
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
run = os.environ['BKC_RUN_ID']
assert re.fullmatch('[a-f0-9-]+', run)
stage = '/var/lib/bkc/ionos-auzietek-certificate-renewal/20261026'
ssh = ['ssh', '-F', '/dev/null', '-i', '/app/keys/bkc_id_rsa',
       '-o', 'IdentitiesOnly=yes', '-o', 'KexAlgorithms=curve25519-sha256',
       '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',
       '-o', 'StrictHostKeyChecking=yes', '-o', 'UserKnownHostsFile=' + str(root / 'known_hosts'),
       'root@74.208.45.165']
expected = hashlib.sha256((root / 'scripts/rotate.py').read_bytes()).hexdigest()
remote = subprocess.check_output(ssh + ['sha256sum ' + stage + '/rotate.py'], timeout=30).decode().split()[0]
assert remote == expected, 'Remote rotation script differs from reviewed pipeline'
subprocess.run(ssh + ['python3 ' + stage + '/rotate.py ' + stage + ' apply ' + run], check=True, timeout=240)
