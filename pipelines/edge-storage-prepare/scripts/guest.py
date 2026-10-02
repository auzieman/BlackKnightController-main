#!/usr/bin/env python3
"""Prepare only serial-identified new disks; preserve existing disks and exports."""
import json, os, subprocess, time
from pathlib import Path
cfg=json.loads(os.environ['BKC_STORAGE_NODE'])
base=Path('/var/lib/bkc/edge-storage');base.mkdir(parents=True,exist_ok=True)
def run(*args):return subprocess.check_output(args,text=True).strip()
def call(*args):subprocess.run(args,check=True)
assert run('hostname')==cfg['hostname']
for attempt in range(20):
 devices=json.loads(run('lsblk','-J','-b','-o','PATH,SERIAL,SIZE,TYPE,FSTYPE,MOUNTPOINTS'))['blockdevices']
 matches=[d for d in devices if (d.get('serial') or '').strip()==cfg['serial']]
 if matches:break
 time.sleep(1)
assert len(matches)==1, 'Disk serial not found or ambiguous'
d=matches[0];dev=d['path']
assert d['type']=='disk' and int(d['size'])==cfg['size_gib']*2**30
assert not d.get('children') or cfg['role']=='root-relief', 'Unexpected partitions'
marker=base/(cfg['serial']+'.json')
if not marker.exists():
 # Ownership receipt is written BEFORE first mutation, allowing safe resume.
 assert not d.get('fstype') and not d.get('children') and not any(d.get('mountpoints') or []), 'Refusing existing content'
 assert not run('wipefs','--no-act','--noheadings','--output','TYPE',dev), 'Refusing disk signatures'
 marker.write_text(json.dumps({'serial':cfg['serial'],'size_gib':cfg['size_gib'],'device':dev}))
else:
 old=json.loads(marker.read_text());assert old['serial']==cfg['serial'] and old['size_gib']==cfg['size_gib']
if cfg['role']=='root-relief':
 root=run('findmnt','-n','-o','SOURCE','/')
 info=json.loads(run('lvs','--reportformat','json','-o','vg_name,lv_name',root))['report'][0]['lv'][0]
 vg=info['vg_name'];assert vg=='fedora_syn-2600-6c51-65f0-81d0-0000-0000-0000-1d5a' and info['lv_name']=='root'
 if not d.get('fstype'):call('pvcreate',dev)
 pv=json.loads(run('pvs','--reportformat','json','--units','b','--nosuffix','-o','vg_name,pv_free',dev))['report'][0]['pv'][0]
 assert pv['vg_name'] in ('',vg)
 if not pv['vg_name']:call('vgextend',vg,dev)
 free=float(json.loads(run('pvs','--reportformat','json','--units','b','--nosuffix','-o','pv_free',dev))['report'][0]['pv'][0]['pv_free'])
 if free>=4*2**20:call('lvextend','-l','+100%PVS',root,dev)
 call('xfs_growfs','/')
 call('dracut','-f')
 (base/(cfg['serial']+'-verified.json')).write_text(json.dumps({'config':cfg,'root_lv':root,'df':run('df','-hT','/'),'pvs':run('pvs',dev)},indent=2))
else:
 mount='/srv/bkc-pv' if cfg['role']=='local' else '/srv/nfs/kubernetes'
 fs='ext4' if cfg['role']=='local' else 'xfs'
 if not d.get('fstype'):call('mkfs.'+fs,'-L',('bkc-pv' if fs=='ext4' else 'bkc-nfs'),dev)
 else:assert d['fstype']==fs
 uuid=run('blkid','-s','UUID','-o','value',dev);assert uuid
 dest=Path(mount);dest.mkdir(parents=True,exist_ok=True)
 line=f'UUID={uuid} {mount} {fs} defaults 0 '+('2' if fs=='ext4' else '0')
 fstab=Path('/etc/fstab');lines=fstab.read_text().splitlines()
 present=[s for s in lines if s.strip() and not s.startswith('#') and len(s.split())>1 and s.split()[1]==mount]
 assert not present or present==[line], 'Conflicting fstab mount'
 if not present:
  (base/('fstab-before-'+cfg['serial'])).write_text(fstab.read_text());fstab.write_text(fstab.read_text().rstrip()+'\n'+line+'\n')
 call('systemctl','daemon-reload')
 if subprocess.run(['mountpoint','-q',mount]).returncode:
  assert not list(dest.iterdir()), 'Refusing to hide existing data under mount'
  call('mount',mount)
 assert run('findmnt','-n','-o','UUID','--target',mount)==uuid
 for volume in cfg['volumes']:
  folder=dest/volume;folder.mkdir(exist_ok=True);folder.chmod(0o777)
 services=['kubelet','containerd'] if cfg['role']=='local' else ['nfs-server']
 for service in services:
  drop=Path('/etc/systemd/system')/(service+'.service.d');drop.mkdir(parents=True,exist_ok=True)
  (drop/'bkc-storage.conf').write_text('[Unit]\nRequiresMountsFor='+mount+'\n')
 call('systemctl','daemon-reload')
 if cfg['role']=='local':
  if not Path('/sbin/mount.nfs').exists() and not Path('/usr/sbin/mount.nfs').exists():
   call('apt-get','update');call('apt-get','install','-y','nfs-common')
 else:
  # Dedicated export, restricted to current edge nodes. Keep /etc/exports intact.
  exports=Path('/etc/exports.d');exports.mkdir(exist_ok=True)
  text=mount+' '+ ' '.join(h+'(rw,sync,no_subtree_check,root_squash)' for h in ['192.168.1.14','192.168.1.59','192.168.1.239'])+'\n'
  target=exports/'bkc-kubernetes.exports'
  if target.exists():assert target.read_text()==text, 'Conflicting managed export'
  target.write_text(text);call('exportfs','-ra')
 receipt={'config':cfg,'uuid':uuid,'mount':mount,'findmnt':run('findmnt','--target',mount)}
 (base/(cfg['serial']+'-verified.json')).write_text(json.dumps(receipt,indent=2))
print(run('df','-hT','/' if cfg['role']=='root-relief' else mount))
