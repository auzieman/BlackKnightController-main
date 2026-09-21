#!/usr/bin/env python3
import os
from pathlib import Path
import re
import shlex
import subprocess
from jinja2 import Environment, StrictUndefined

root = Path(__file__).resolve().parents[1]
run_id = os.environ['BKC_RUN_ID']
phase = os.environ.get('BKC_INPUT_PHASE', 'prepare')
live_vmid = os.environ.get('BKC_INPUT_LIVE_VMID', '145')
live_disk = os.environ.get('BKC_INPUT_LIVE_DISK', 'local-lvm:vm-145-disk-4')
assert live_vmid in ('135', '145')
assert re.fullmatch('local-lvm:vm-'+live_vmid+'-disk-[0-9]+', live_disk)
assert re.fullmatch('[a-f0-9-]+', run_id)
assert phase in ('prepare', 'install', 'preserve', 'boot', 'ui', 'flatpak-check')
env = Environment(undefined=StrictUndefined)
env.filters['shellquote'] = shlex.quote
guest = env.from_string((root/'templates/guest.sh.j2').read_text()).render(
    phase=phase, code=(root/'scripts'/('guest-ui.py' if phase == 'ui' else 'guest-proof.py')).read_text()).encode()
ssh = ['ssh', '-i', '/app/keys/bkc_id_rsa', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',
       '-o', 'StrictHostKeyChecking=accept-new', '-o', 'UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts',
       'root@192.168.1.9']
stage = '/var/lib/bkc/alpine-installer-proof/' + run_id
files = {'host.py': (root/'scripts/host.py').read_bytes(), 'guest.sh': guest,
         'serial.py': (root.parent/'alpine-session-check/scripts/serial.py').read_bytes()}
for name, data in files.items():
    subprocess.run(ssh+['install -d -m 0700 '+stage+' && cat > '+stage+'/'+name], input=data, check=True)
subprocess.run(ssh+['python3 -u '+stage+'/host.py '+phase+' '+stage+' '+live_vmid+' '+live_disk], check=True)
