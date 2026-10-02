#!/usr/bin/env python3
"""Apply the reviewed partition map only after factory backup/trial attestations."""
import json, os, subprocess
from pathlib import Path

BASE=Path('/run/bkc-storage-work')
BASE.mkdir(exist_ok=True)
WWN='0x61866da0b843f60008b71b7b029d853f'
ROOT_UUID='141bd1ee-ffe9-43c4-a7d0-db097c03349f'
PART_UUID='3597fc6a-c857-4005-9545-5da0d2c99896'
DISK='/dev/disk/by-id/wwn-'+WWN
SIZE=384*1024**3
START=1050624

def run(args): return subprocess.check_output(args,text=True).strip()
def call(args): subprocess.run(args,check=True)

assert Path('/run/bkc-storage-rescue').exists(), 'Must run in enrolled rescue'
assert run(['lsblk','-dn','-o','WWN',DISK])==WWN
attestation=json.loads(Path(os.environ['BKC_BACKUP_ATTESTATION']).read_text())
assert attestation['trial_restore_verified'] is True
assert attestation['disk_wwn']==WWN and attestation['root_uuid']==ROOT_UUID
assert len(attestation['dump_sha256'])==64
layout=json.loads(run(['sfdisk','--json',DISK]))['partitiontable']
parts=layout['partitions']
assert len(parts)==4, 'Expected original four-partition disk; never repeat repartition automatically'
assert parts[3]['start']==START and parts[3]['size']*512>3_000_000_000_000
assert parts[3]['uuid'].lower()==PART_UUID
assert run(['blkid','-s','UUID','-o','value','/dev/sda4'])==ROOT_UUID
# Verify format features in tmpfs before any partition write. CoreOS kernel is 6.12.
probe=BASE/'format-test.img'
call(['truncate','-s','1G',str(probe)])
options='uuid='+ROOT_UUID+',reflink=1,rmapbt=1,bigtime=1,inobtcount=1'
call(['mkfs.xfs','-f','-m',options,'-i','nrext64=1,exchange=0','-n','parent=0',str(probe)])
features=run(['xfs_info',str(probe)])
assert 'metadir=1' not in features and 'exchange=1' not in features and 'parent=1' not in features, 'New mkfs defaults incompatible with the installed baseline'
probe.unlink()
if subprocess.run(['mountpoint','-q','/mnt/bkc-source']).returncode==0:
 call(['umount','/mnt/bkc-source'])
# Independently inspect mountinfo: no target-disk partitions may be mounted.
for p in parts:
 if subprocess.run(['findmnt','-rn','-S',p['node']],stdout=subprocess.DEVNULL).returncode==0:
  raise SystemExit('Target disk still has a mounted partition')
call(['sgdisk','--delete=4',f'--new=4:{START}:+384G','--typecode=4:8300','--change-name=4:root','--partition-guid=4:'+PART_UUID,'--new=5:0:0','--typecode=5:8e00','--change-name=5:bkc-vm-storage',DISK])
call(['partprobe',DISK]); call(['udevadm','settle'])
after=json.loads(run(['sfdisk','--json',DISK]))['partitiontable']['partitions']
assert len(after)==5
for old,new in zip(parts[:3],after[:3]):
 for k in ('start','size','type','uuid','name'): assert old.get(k)==new.get(k),(k,old,new)
assert after[3]['start']==START and after[3]['size']*512==SIZE
assert after[3]['uuid'].lower()==PART_UUID
call(['mkfs.xfs','-f','-L','root','-m',options,'-i','nrext64=1,exchange=0','-n','parent=0','/dev/sda4'])
call(['mkdir','-p','/mnt/bkc-newroot'])
call(['mount','-o','prjquota','/dev/sda4','/mnt/bkc-newroot'])
print(json.dumps({'partitioning':'complete','root_bytes':SIZE,'root_uuid':ROOT_UUID,'storage_partition':'/dev/sda5'}))
