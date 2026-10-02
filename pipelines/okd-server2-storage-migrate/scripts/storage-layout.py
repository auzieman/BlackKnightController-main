#!/usr/bin/env python3
import json, os, subprocess
from pathlib import Path

ROOT=Path('/mnt/bkc-newroot')
STORE=Path('/mnt/bkc-vm-disks')
PV='/dev/disk/by-partlabel/bkc-vm-storage'
VG='bkc_storage'
LV='/dev/bkc_storage/vm_disks'

def run(args): return subprocess.check_output(args,text=True).strip()
def call(args): subprocess.run(args,check=True)
assert Path('/run/bkc-storage-rescue').exists()
assert run(['findmnt','-n','-o','UUID','/mnt/bkc-newroot'])=='141bd1ee-ffe9-43c4-a7d0-db097c03349f'
assert run(['lsblk','-dn','-o','WWN','/dev/sda'])=='0x61866da0b843f60008b71b7b029d853f'
assert Path(PV).resolve()==Path('/dev/sda5')
assert run(['blockdev','--getsize64','/dev/sda4'])==str(384*1024**3)
# No force flags: existing PV/VG state requires inspection rather than reinitialization.
assert not run(['wipefs','--noheadings','--output','TYPE',PV]), 'Storage partition is not empty'
assert subprocess.run(['vgs',VG],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode!=0
call(['pvcreate',PV]); call(['vgcreate',VG,PV])
call(['lvcreate','--size','2048G','--name','vm_disks',VG])
call(['mkfs.xfs','-L','bkc-vm-disks','-m','reflink=1,rmapbt=1,bigtime=1,inobtcount=1','-i','nrext64=1,exchange=0','-n','parent=0',LV])
info=run(['xfs_info',LV])
assert 'metadir=1' not in info and 'exchange=1' not in info and 'parent=1' not in info
STORE.mkdir(exist_ok=True)
call(['mount','-o','prjquota',LV,str(STORE)])
source=ROOT/'ostree/deploy/scos/var/hpvolumes'
assert source.is_dir()
call(['rsync','-aHAXS','--numeric-ids',str(source)+'/',str(STORE)+'/'])
diff=run(['rsync','-aHAXnci','--delete','--numeric-ids',str(source)+'/',str(STORE)+'/'])
assert not diff, 'VM disk copy differs: '+diff[:500]
units={
'bkc-storage-activate.service':'''[Unit]
Description=Activate the dedicated BKC VM storage volume
DefaultDependencies=no
After=systemd-udev-trigger.service
Before=var-hpvolumes.mount
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/sbin/vgchange --activate y --devices /dev/disk/by-partlabel/bkc-vm-storage bkc_storage
''',
'var-hpvolumes.mount':'''[Unit]
Description=Dedicated filesystem for BKC VM disks
Requires=bkc-storage-activate.service
After=bkc-storage-activate.service
Before=kubelet.service crio.service
[Mount]
What=/dev/mapper/bkc_storage-vm_disks
Where=/var/hpvolumes
Type=xfs
Options=defaults,prjquota
[Install]
WantedBy=local-fs.target
'''}
dropin='[Unit]\nRequires=var-hpvolumes.mount\nAfter=var-hpvolumes.mount\n'
configs=[]
for etc in (ROOT/'ostree/deploy/scos/deploy').glob('*/etc'):
 if not etc.is_dir(): continue
 systemd=etc/'systemd/system';systemd.mkdir(parents=True,exist_ok=True)
 # Rescue has SELinux disabled: explicitly preserve the installed unit label.
 unit_label=os.getxattr(systemd,'security.selinux')
 for name,text in units.items():
  (systemd/name).write_text(text)
  os.setxattr(systemd/name,'security.selinux',unit_label)
 wants=systemd/'local-fs.target.wants';wants.mkdir(exist_ok=True)
 link=wants/'var-hpvolumes.mount'
 if not link.exists(): link.symlink_to('../var-hpvolumes.mount')
 os.setxattr(link,'security.selinux',unit_label,follow_symlinks=False)
 directory=systemd/'kubelet.service.d';directory.mkdir(exist_ok=True)
 (directory/'10-bkc-storage.conf').write_text(dropin)
 os.setxattr(directory,'security.selinux',unit_label)
 os.setxattr(directory/'10-bkc-storage.conf','security.selinux',unit_label)
 configs.append(str(etc))
assert configs
# Only delete the now-verified duplicate in the restored OS, never the saved dump.
call(['find',str(source),'-mindepth','1','-maxdepth','1','-exec','rm','-rf','--','{}','+'])
call(['sync'])
manifest={'apiVersion':'machineconfiguration.openshift.io/v1','kind':'MachineConfig','metadata':{'name':'99-master-bkc-vm-storage','labels':{'machineconfiguration.openshift.io/role':'master'}},'spec':{'config':{'ignition':{'version':'3.4.0'},'systemd':{'units':[{'name':name,'contents':text,**({'enabled':True} if name.endswith('.mount') else {})} for name,text in units.items()]+[{'name':'kubelet.service','dropins':[{'name':'10-bkc-storage.conf','contents':dropin}]}]}}}}
Path('/run/bkc-storage-machineconfig.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps({'root_gib':384,'vg':VG,'vm_lv_gib':2048,'remaining_vg_free':run(['vgs','--noheadings','-o','vg_free',VG]),'vm_data_copy_verified':True,'configured_deployments':configs},indent=2))
call(['umount',str(STORE)]);call(['umount',str(ROOT)])
