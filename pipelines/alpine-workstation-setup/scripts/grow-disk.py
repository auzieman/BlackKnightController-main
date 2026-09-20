#!/usr/bin/env python3
import re
import subprocess

config = subprocess.check_output(['qm', 'config', '145'], text=True)
values = dict(line.split(': ', 1) for line in config.splitlines() if ': ' in line)
assert values.get('name') == 'AlpinE-live-145'
disk = values['scsi0']
assert disk.startswith('local-lvm:vm-145-disk-')
size = re.search(r'(?:^|,)size=([0-9.]+)([MGT])(?:,|$)', disk)
assert size
gib = float(size[1]) * {'M': 1/1024, 'G': 1, 'T': 1024}[size[2]]
if gib < 100:
    subprocess.run(['qm', 'resize', '145', 'scsi0', '100G'], check=True)
print('VM145 disk capacity is at least 100GiB; guest partition growth follows.')
