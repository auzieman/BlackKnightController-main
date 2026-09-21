#!/usr/bin/env python3
"""Operate only the dedicated VM146 proof disk; never change VM145 scsi0."""
import json
from pathlib import Path
import socket
import subprocess
import sys
import time

phase, stage = sys.argv[1], Path(sys.argv[2])
live_vmid, live_disk = sys.argv[3], sys.argv[4]
assert live_vmid in ('135', '145')
base = Path('/var/lib/bkc/alpine-installer-proof')
assert stage.parent == base
base = base/('source-'+live_vmid)
base.mkdir(exist_ok=True)
marker = base/'target.json'
def run(*args):
    return subprocess.run(args, check=True, text=True, capture_output=True).stdout
def config(vmid):
    return dict(line.split(': ', 1) for line in run('qm', 'config', str(vmid)).splitlines() if ': ' in line)

def serial(timeout):
    log = stage/'proof.log'
    current = base/'current.log'
    current.unlink(missing_ok=True)
    current.symlink_to(log)
    command = ['python3', '-u', str(stage/'serial.py'), str(stage/'guest.sh'), str(timeout), live_vmid]
    with log.open('w') as output:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in process.stdout:
            output.write(line); output.flush()
            print(line, end='', flush=True)
        if process.wait():
            raise RuntimeError('Guest proof failed; retained log: '+str(log))

live = config(live_vmid)
assert live['scsi0'].split(',')[0] == live_disk, 'Live source disk identity changed'
if phase == 'prepare':
    assert not marker.exists(), 'A proof disk already exists; inspect it instead of allocating another'
    assert 'scsi1' not in live, 'Live VM scsi1 is already occupied'
    if Path('/etc/pve/qemu-server/146.conf').exists():
        prior = config(146)
        assert prior.get('name') == 'Eifyd-installer-proof-146', 'VM146 is not the installer proof VM'
        assert run('qm', 'status', '146').strip() == 'status: stopped'
        assert 'serial=EIFYDPROOF' in prior.get('scsi0', '')
        (stage/'target-before.json').write_text(json.dumps(prior, indent=2)+'\n')
        print(run('qm', 'set', '146', '--delete', 'scsi0'))
        assert prior['scsi0'].split(',')[0] in config(146).values(), 'Prior proof volume not retained'
        print(run('qm', 'set', '146', '--scsi0', 'local-lvm:100,serial=EIFYDPROOF'))
    else:
        print(run('qm', 'create', '146', '--name', 'Eifyd-installer-proof-146', '--memory', '8192',
              '--cores', '4', '--cpu', 'host', '--ostype', 'l26', '--scsihw', 'virtio-scsi-single',
              '--scsi0', 'local-lvm:100,serial=EIFYDPROOF', '--boot', 'order=scsi0',
              '--serial0', 'socket', '--vga', 'std', '--net0', 'virtio,bridge=vmbr0'))
    volume = config(146)['scsi0'].split(',')[0]
    assert volume.startswith('local-lvm:vm-146-disk-')
    marker.write_text(json.dumps(dict(volume=volume, live_disk=live['scsi0']))+'\n')
    print(run('qm', 'set', live_vmid, '--scsi1', volume+',serial=EIFYDPROOF'))
    print('PREPARED: dedicated 100 GiB proof disk '+volume+' attached to VM'+live_vmid+' scsi1; VM146 remains stopped.')
else:
    data = json.loads(marker.read_text())
    assert config(146)['scsi0'].split(',')[0] == data['volume']
    assert live['scsi0'] == data['live_disk']
    if phase == 'ui':
        serial(60)
    elif phase in ('install', 'preserve', 'flatpak-check'):
        assert live['scsi1'].split(',')[0] == data['volume']
        assert run('qm', 'status', '146').strip() == 'status: stopped'
        serial(6500)
        if phase != 'flatpak-check':
            (base/(phase+'.complete')).write_text(str(stage)+'\n')
    else:
        assert (base/'install.complete').exists(), 'Installation phase not completed'
        if 'scsi1' in live:
            assert live['scsi1'].split(',')[0] == data['volume']
            print(run('qm', 'set', live_vmid, '--delete', 'scsi1'))
        assert 'scsi1' not in config(live_vmid), 'Proof disk still attached to running source'
        if run('qm', 'status', '146').strip() == 'status: stopped':
            print(run('qm', 'start', '146'))
        time.sleep(40)
        with socket.socket(socket.AF_UNIX) as conn:
            conn.settimeout(15)
            conn.connect('/var/run/qemu-server/146.qmp')
            stream = conn.makefile('rwb')
            assert 'QMP' in json.loads(stream.readline())
            for number, command in enumerate([
                {'execute':'qmp_capabilities'},
                {'execute':'screendump','arguments':{'filename':str(stage/'installed-desktop.ppm')}}]):
                command['id'] = number
                stream.write(json.dumps(command).encode()+b'\n'); stream.flush()
                while True:
                    response = json.loads(stream.readline())
                    if response.get('id') == number:
                        assert 'error' not in response, response
                        break
        print('BOOT SNAPSHOT: '+str(stage/'installed-desktop.ppm'))
