#!/usr/bin/env python3
import os
from pathlib import Path
import re
import shlex
import subprocess
from jinja2 import Environment, StrictUndefined

root=Path(__file__).resolve().parents[1]
run_id=os.environ['BKC_RUN_ID']
image_run=os.environ.get('BKC_INPUT_IMAGE_RUN','14917583-e289-4ed0-aa7e-26c2461beb55')
resume_run=os.environ.get('BKC_INPUT_RESUME_RUN','')
vmid=os.environ.get("BKC_INPUT_VMID","145")
assert vmid in ("135", "145"), "Select an AlpinE test VM"
hard_stop=os.environ.get('BKC_INPUT_HARD_STOP','false').lower() == 'true'
assert re.fullmatch('[a-f0-9-]+',run_id) and re.fullmatch('[a-f0-9-]+',image_run)
assert not resume_run or re.fullmatch('[a-f0-9-]+',resume_run)
ssh=['ssh','-i','/app/keys/bkc_id_rsa','-o','BatchMode=yes','-o','ConnectTimeout=10',
     '-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts']
builder='root@10.20.0.130'
pve='root@192.168.1.9'
source='/var/lib/alpine-build/image-runs/'+image_run
log=subprocess.check_output(ssh+[builder,'cat '+source+'/build.log']).decode()
assert 'RAW IMAGE COMPLETE:' in log and '[configure] COMPLETE' in log and '> Completed' in log
checksum=subprocess.check_output(ssh+[builder,'cat '+source+'/output/alpine-BIOS.img.sha256']).decode().split()[0]
assert re.fullmatch('[a-f0-9]{64}',checksum)
stage='/dev/shm/alpine-'+(resume_run or run_id)
receipt='/var/lib/bkc/alpine-vm-test/'+run_id
subprocess.run(ssh+[pve,'install -d -m 0700 '+stage+' '+receipt],check=True)
if resume_run:
    prior = '/var/lib/bkc/alpine-vm-test/'+resume_run
    previous = subprocess.check_output(ssh+[pve,'cat '+prior+'/deploy.sh']).decode()
    assert checksum in previous and stage in previous, 'Resume must refer to this same verified image'
    subprocess.run(ssh+[pve,'test -s '+stage+'/imported.json'],check=True)
else:
    # GNU tar preserves holes; parallel gzip avoids saturating a single core.
    prepare = (root.parent/'alpine-raw-image/scripts/prepare-transfer.sh').read_bytes()
    subprocess.run(ssh+[builder,'cat > '+source+'/prepare-transfer.sh'],input=prepare,check=True)
    subprocess.run(ssh+[builder,'sh '+source+'/prepare-transfer.sh'],check=True)
    producer=subprocess.Popen(ssh+[builder,"tar -I 'pigz -1' -Scf - -C "+source+'/output alpine-BIOS.img'],stdout=subprocess.PIPE)
    try:
        subprocess.run(ssh+[pve,'tar -Sxzf - -C '+stage],stdin=producer.stdout,check=True)
    finally:
        producer.stdout.close()
    assert producer.wait()==0
files={'deploy.py':(root/'scripts/deploy.py').read_bytes(),
       'deploy.sh':Environment(undefined=StrictUndefined).from_string((root/'templates/deploy.sh.j2').read_text()).render(stage=stage,receipt=receipt,checksum=checksum,hard_stop=hard_stop,vmid=vmid).encode()}
for name,data in files.items():
    subprocess.run(ssh+[pve,'cat > '+receipt+'/'+name],input=data,check=True)
subprocess.run(ssh+[pve,'bash '+receipt+'/deploy.sh'],check=True)
