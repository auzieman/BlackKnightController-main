#!/usr/bin/env python3
import os
from pathlib import Path
import re
import subprocess

root=Path(__file__).resolve().parent
vmid=os.environ.get("BKC_INPUT_VMID","145")
assert vmid in ("135", "145")
run_id=os.environ['BKC_RUN_ID']
assert re.fullmatch('[a-f0-9-]+',run_id)
ssh=['ssh','-i','/app/keys/bkc_id_rsa','-o','BatchMode=yes','-o','ConnectTimeout=10',
     '-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts','root@192.168.1.9']
path='/var/lib/bkc/alpine-session-check/'+run_id
script = 'validate.sh' if os.environ.get('BKC_INPUT_CHECK_ONLY', 'false').lower() == 'true' else 'repair.sh'
for name in ['serial.py', script]:
    subprocess.run(ssh+['install -d -m 0700 '+path+' && cat > '+path+'/'+name],input=(root/name).read_bytes(),check=True)
subprocess.run(ssh+['python3 -u '+path+'/serial.py '+path+'/'+script+' 900 '+vmid],check=True)
