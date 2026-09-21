#!/usr/bin/env python3
"""Import a verified image and boot a selected test VM without deleting reference volumes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import fcntl
import socket
import time

run = Path(sys.argv[1])
expected = sys.argv[2]
vmid = sys.argv[sys.argv.index("--vmid")+1] if "--vmid" in sys.argv else "145"
assert vmid in ("135", "145")
def command(*args):
    print('+', *args, flush=True)
    return subprocess.check_output(args, text=True).strip()
def config():
    return dict(line.split(': ', 1) for line in command('qm','config',vmid).splitlines() if ': ' in line)
def console_poweroff():
    with open(f'/var/lock/bkc-vm{vmid}-console.lock', 'w') as lock, socket.socket(socket.AF_UNIX) as console:
        fcntl.flock(lock, fcntl.LOCK_EX)
        console.settimeout(3)
        console.connect(f'/var/run/qemu-server/{vmid}.serial0')
        def exchange(data):
            console.sendall(data)
            output = b''
            try:
                while True:
                    block = console.recv(65536)
                    if not block: break
                    output += block
            except socket.timeout:
                pass
            return output.decode(errors='replace')
        prompt = exchange(b'\n')
        if 'login:' in prompt:
            prompt = exchange(b'root\n')
        assert 'alpine-live:' in prompt and '#' in prompt, 'Expected live root console before poweroff'
        console.sendall(b'poweroff\n')
    for _ in range(60):
        if 'stopped' in command('qm', 'status', vmid): return
        time.sleep(2)
    raise RuntimeError('Guest poweroff did not complete; no forced stop performed')
image = run/'alpine-BIOS.img'
resuming = (run/'imported.json').is_file()
if resuming:
    # This receipt is written only after the transfer hash and import succeed.
    imported = json.loads((run/'imported.json').read_text())
    volume, old = imported['volume'], imported['old_disks']
    current = config()
    assert all(current.get(k) == v for k,v in old.items()), 'Original disk assignment changed'
    assert any(k.startswith('unused') and v == volume for k,v in current.items()), 'Imported volume is not available'
    print('RESUMING VERIFIED IMPORT: '+volume, flush=True)
else:
    with image.open('rb') as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            digest.update(block)
        assert digest.hexdigest() == expected, 'Image transfer checksum mismatch'
    before = config()
    (run/'before.json').write_text(json.dumps(before,indent=2)+'\n')
    assert before.get('bios','seabios') == 'seabios'
    old = {k:v for k,v in before.items() if k.startswith(('scsi','sata','ide','virtio')) and ':' in v and 'media=cdrom' not in v}
    assert old, 'Expected a reference disk'
    subprocess.run(['qm','disk','import',vmid,str(image),'local-lvm'],check=True)
    imported = config()
    new = {k:v for k,v in imported.items() if k.startswith('unused') and k not in before}
    assert len(new)==1, 'Cannot identify imported disk unambiguously'
    volume = next(iter(new.values()))
    (run/'imported.json').write_text(json.dumps({'volume':volume,'old_disks':old,'sha256':expected},indent=2)+'\n')
if 'running' in command('qm','status',vmid):
    if '--hard-stop' in sys.argv[3:]:
        command('qm','stop',vmid)
    elif resuming:
        console_poweroff()
    else:
        try:
            command('qm','shutdown',vmid,'--timeout','120')
        except subprocess.CalledProcessError:
            console_poweroff()
assert 'stopped' in command('qm','status',vmid), 'VM must be stopped before switching disks'
for slot in old:
    command('qm','set',vmid,'--delete',slot)
command('qm','set',vmid,'--scsi0',volume,'--boot','order=scsi0','--name',f'AlpinE-live-{vmid}')
after = config()
for spec in old.values():
    assert any(v.split(',')[0] == spec.split(',')[0] for k,v in after.items() if k.startswith('unused')), 'Reference volume not retained'
(run/'after.json').write_text(json.dumps(after,indent=2)+'\n')
command('qm','start',vmid)
print(command('qm','status',vmid),flush=True)
print(f'BOOT STARTED: VM{vmid}; desktop acceptance remains to be checked.',flush=True)
