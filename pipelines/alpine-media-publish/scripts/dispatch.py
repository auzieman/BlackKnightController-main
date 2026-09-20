#!/usr/bin/env python3
"""Publish an operator-validated native raw image through the public shelf."""
import os
from pathlib import Path
import re
import subprocess
import urllib.request
from jinja2 import Environment, StrictUndefined

root = Path(__file__).resolve().parents[1]
image_run = os.environ['BKC_INPUT_IMAGE_RUN']
run_id = os.environ['BKC_RUN_ID']
note = os.environ['BKC_INPUT_VALIDATION_NOTE']
assert re.fullmatch('[a-f0-9-]+', image_run)
assert re.fullmatch('[a-f0-9-]+', run_id)
assert note.strip(), 'Supply actual boot validation evidence'
ssh = ['ssh', '-i', '/app/keys/bkc_id_rsa', '-o', 'BatchMode=yes',
       '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=15',
       '-o', 'ServerAliveCountMax=3', '-o', 'StrictHostKeyChecking=accept-new',
       '-o', 'UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts']
builder = 'root@10.20.0.130'
public = ssh + ['-F', '/dev/null', '-o', 'IdentitiesOnly=yes',
                '-o', 'KexAlgorithms=curve25519-sha256', 'root@74.208.45.165']
source = '/var/lib/alpine-build/image-runs/' + image_run
log = subprocess.check_output(ssh + [builder, 'cat '+source+'/build.log']).decode()
assert 'RAW IMAGE COMPLETE:' in log and '[configure] COMPLETE' in log
digest = subprocess.check_output(ssh + [builder, 'cat '+source+'/output/alpine-BIOS.img.sha256']).decode().split()[0]
assert re.fullmatch('[a-f0-9]{64}', digest)
name = 'alpine-eifyd-x86_64-bios-' + image_run + '.img.gz'
stage = '/srv/auzix/site/alpine/downloads/.' + run_id + '.staging'
destination = '/srv/auzix/site/alpine/downloads/' + image_run
subprocess.run(public + ['install -d -m 0755 '+stage], check=True)
prepare = (root.parent/'alpine-raw-image/scripts/prepare-transfer.sh').read_bytes()
subprocess.run(ssh + [builder, 'cat > '+source+'/prepare-transfer.sh'], input=prepare, check=True)
subprocess.run(ssh + [builder, 'sh '+source+'/prepare-transfer.sh'], check=True)
producer = subprocess.Popen(ssh + [builder, 'pigz -6 -c '+source+'/output/alpine-BIOS.img'], stdout=subprocess.PIPE)
try:
    subprocess.run(public + ['cat > '+stage+'/'+name], stdin=producer.stdout, check=True)
finally:
    producer.stdout.close()
assert producer.wait() == 0, 'Image compression/transfer failed'
script = Environment(undefined=StrictUndefined).from_string(
    (root/'templates/publish.py.j2').read_text()).render(
        stage=repr(stage), destination=repr(destination), name=repr(name),
        digest=repr(digest), note=repr(note), image_run=repr(image_run))
receipt = '/var/lib/bkc/alpine-media-publish/' + run_id
subprocess.run(public + ['install -d -m 0700 '+receipt+' && cat > '+receipt+'/publish.py'], input=script.encode(), check=True)
subprocess.run(public + ['python3 '+receipt+'/publish.py'], check=True)
url = 'https://auzix.auzietek.com/alpine/downloads/' + image_run + '/'
assert urllib.request.urlopen(url+'SHA256SUMS', timeout=30).status == 200
request = urllib.request.Request(url+name, method='HEAD')
assert urllib.request.urlopen(request, timeout=30).status == 200
print('PUBLIC MEDIA: '+url+name, flush=True)
