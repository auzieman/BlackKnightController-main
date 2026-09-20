#!/usr/bin/env python3
"""Import a verified image and boot VM145 without deleting reference volumes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

run = Path(sys.argv[1])
expected = sys.argv[2]
vmid = '145'
def command(*args):
    print('+', *args, flush=True)
    return subprocess.check_output(args, text=True).strip()
def config():
    return dict(line.split(': ', 1) for line in command('qm','config',vmid).splitlines() if ': ' in line)
image = run/'alpine-BIOS.img'
with image.open('rb') as stream:
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
        digest.update(block)
    assert digest.hexdigest() == expected, 'Image transfer checksum mismatch'
before = config()
(run/'before.json').write_text(json.dumps(before,indent=2)+'\n')
assert before.get('bios','seabios') == 'seabios'
assert 'scsi0' not in before, 'Test slot scsi0 is already occupied'
old = {k:v for k,v in before.items() if k.startswith(('scsi','sata','ide','virtio')) and ':' in v and 'media=cdrom' not in v}
assert old, 'Expected a reference disk'
command('qm','disk','import',vmid,str(image),'local-lvm')
imported = config()
new = {k:v for k,v in imported.items() if k.startswith('unused') and k not in before}
assert len(new)==1, 'Cannot identify imported disk unambiguously'
volume = next(iter(new.values()))
(run/'imported.json').write_text(json.dumps({'volume':volume,'old_disks':old},indent=2)+'\n')
if 'running' in command('qm','status',vmid):
    command('qm','shutdown',vmid,'--timeout','120')
assert 'stopped' in command('qm','status',vmid), 'Clean shutdown required'
for slot in old:
    command('qm','set',vmid,'--delete',slot)
command('qm','set',vmid,'--scsi0',volume,'--boot','order=scsi0')
after = config()
for spec in old.values():
    assert any(v.split(',')[0] == spec.split(',')[0] for k,v in after.items() if k.startswith('unused')), 'Reference volume not retained'
(run/'after.json').write_text(json.dumps(after,indent=2)+'\n')
command('qm','start',vmid)
print(command('qm','status',vmid),flush=True)
print('BOOT STARTED: VM145; desktop acceptance remains to be checked.',flush=True)
