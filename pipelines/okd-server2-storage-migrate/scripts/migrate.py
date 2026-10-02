#!/usr/bin/env python3
"""Server2's staged rescue migration, with verified backup before partition writes."""
import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time
from jinja2 import Template

ROOT=Path(__file__).resolve().parents[1]
RUN=os.environ['BKC_RUN_ID']
BASE='/var/lib/bkc/okd-storage-migration/20260907'
KEY=os.environ.get('LAB_SSH_IDENTITY','/app/keys/bkc_id_rsa')
FACTORY='root@10.20.0.130'
NS1='root@192.168.1.10'
NODE='core@10.20.0.241'
RESCUE='root@10.20.0.241'
WWN='0x61866da0b843f60008b71b7b029d853f'
UUID='141bd1ee-ffe9-43c4-a7d0-db097c03349f'
MAC='20:04:0f:e9:70:40'
PXE='/srv/pxe/rescue-systemrescue-13.02'
URL='http://10.20.0.10/pxe/rescue-systemrescue-13.02'
SSH=['ssh','-i',KEY,'-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','ConnectTimeout=10','-o','StrictHostKeyChecking=accept-new']

def cmd(host,command,data=None,timeout=120):
    known='/tmp/bkc-server2-installed-known_hosts' if host==NODE else ('/tmp/bkc-storage-rescue-known_hosts' if host==RESCUE else '/tmp/bkc-okd-edge-known_hosts')
    r=subprocess.run(SSH+['-o','UserKnownHostsFile='+known,host,command],input=data,text=True,capture_output=True,timeout=timeout)
    if r.returncode: raise RuntimeError(f'{host}: {r.stderr[-2500:]} {r.stdout[-2500:]}')
    return r.stdout

def stage(host,name,data,mode='0755'):
    root='/tmp/bkc-storage-migration/'+RUN if host==NODE else BASE+'/runs/'+RUN
    path=root+'/'+name
    prefix='sudo ' if host==NODE else ''
    cmd(host,f'{prefix}install -d -m 0700 {root}; {prefix}sh -c '+shlex.quote(f'umask 077; cat > {path}.new && chmod {mode} {path}.new && mv {path}.new {path}'),data)
    return path

def oc(args):
    return cmd(FACTORY,'KUBECONFIG=/var/lib/bkc/okd/cluster/auth/kubeconfig /var/lib/bkc/okd/bin/oc '+shlex.join(args))

def prepare():
    path=stage(FACTORY,'prepare-factory.sh',(ROOT/'scripts/prepare-factory.sh').read_text())
    print(cmd(FACTORY,path,timeout=1200))
    operator=subprocess.check_output(['ssh-keygen','-y','-f',KEY],text=True).strip()
    factory=cmd(FACTORY,f'cat {BASE}/rescue-key.pub').strip()
    autorun=Template((ROOT/'templates/autorun.j2').read_text()).render(operator_key=operator,factory_key=factory,migration=BASE)
    # Stream only rescue media, never factory credentials, to the public PXE path.
    cmd(NS1,f'install -d -m 0755 {PXE}')
    producer=subprocess.Popen(SSH+['-o','UserKnownHostsFile=/tmp/bkc-okd-edge-known_hosts',FACTORY,f'tar -C {BASE}/media -cf - sysresccd'],stdout=subprocess.PIPE)
    consumer=subprocess.run(SSH+['-o','UserKnownHostsFile=/tmp/bkc-okd-edge-known_hosts',NS1,f'tar -C {PXE} -xf -'],stdin=producer.stdout,timeout=600)
    producer.stdout.close()
    if producer.wait()!=0 or consumer.returncode!=0: raise RuntimeError('Rescue publication failed')
    cmd(NS1,f'cat > {PXE}/autorun',autorun)
    ipxe=f'#!ipxe\ninitrd --name rescue {URL}/sysresccd/boot/x86_64/sysresccd.img\nkernel {URL}/sysresccd/boot/x86_64/vmlinuz initrd=rescue archisobasedir=sysresccd ip=dhcp archiso_http_srv={URL}/ checksum ar_source={URL}/ ar_suffixes=no ar_nowait copytoram console=tty0 console=ttyS0,115200n8\nboot\n'
    cmd(NS1,f'cat > {PXE}/server2-rescue.ipxe',ipxe)
    cmd(NS1,f'chmod -R a+rX {PXE}; chcon -R --reference=/srv/pxe/debian-trixie.ipxe {PXE}; curl -fsSI {URL}/sysresccd/x86_64/airootfs.sfs; curl -fsS {URL}/server2-rescue.ipxe')
    print('rescue_pxe=published disk_boot=unchanged')

def status():
    print(cmd(FACTORY,f'df -h {BASE}; ls -lh {BASE}; test ! -f {BASE}/progress.log || tail -8 {BASE}/progress.log'))


def backup_etcd():
    vmis=json.loads(oc(['get','vmi','-A','-o','json']))['items']
    if vmis: raise RuntimeError('Running VM instances found; migration requires quiescing them first')
    info=json.loads(oc(['get','clusterversion','version','-o','json']))
    saved={'cluster_id':info['spec']['clusterID'],'release':info['status']['desired']['image'],'run_id':RUN}
    cmd(FACTORY,f'cat > {BASE}/cluster.before.json',json.dumps(saved))
    print(cmd(NODE,'sudo /usr/local/bin/cluster-backup.sh /var/tmp/bkc-storage-etcd-backup',timeout=300))
    producer=subprocess.Popen(SSH+['-o','UserKnownHostsFile=/tmp/bkc-server2-installed-known_hosts',NODE,'sudo tar -C /var/tmp/bkc-storage-etcd-backup -cf - .'],stdout=subprocess.PIPE)
    consumer=subprocess.run(SSH+['-o','UserKnownHostsFile=/tmp/bkc-okd-edge-known_hosts',FACTORY,f'install -d -m 0700 {BASE}/etcd; tar -C {BASE}/etcd -xf -'],stdin=producer.stdout,timeout=120)
    producer.stdout.close()
    if producer.wait()!=0 or consumer.returncode!=0: raise RuntimeError('etcd backup transfer failed')
    print(cmd(FACTORY,f'find {BASE}/etcd -type f -printf "%f %s bytes\n"'))

def ipmi(arguments):
    return cmd(NS1,'export IPMI_PASSWORD="$(cat /root/.secrets/lab-ipmi-root-password)"; ipmitool -I lanplus -H 10.20.0.102 -U root -E '+shlex.join(arguments))

def boot_rescue():
    # Idempotent only after identifying this rescue environment and physical disk.
    try:
        out=cmd(RESCUE,'cat /run/bkc-storage-rescue; lsblk -dn -o WWN /dev/sda',timeout=15)
        if BASE in out and WWN in out: print('rescue=already_running'); return
    except Exception: pass
    powered_off='off' in ipmi(['chassis','power','status']).lower()
    if powered_off:
        cmd(FACTORY,f'test -s {BASE}/cluster.before.json; test -n "$(find {BASE}/etcd -name \'snapshot_*.db\' -size +1M -print -quit)"')
        print('Graceful shutdown already completed; continuing rescue boot')
    else:
        identity=cmd(NODE,'sudo lsblk -dn -o WWN /dev/sda; sudo blkid -s UUID -o value /dev/sda4')
        if WWN not in identity or UUID not in identity: raise RuntimeError('Installed disk identity mismatch')
    path=stage(NS1,'arm-rescue.py',(ROOT/'scripts/arm-rescue-ns1.py').read_text())
    print(cmd(NS1,'BKC_RUN_ID='+shlex.quote(RUN)+' '+path))
    print(ipmi(['chassis','bootdev','pxe']))
    if not powered_off:
        print(cmd(NODE,'sudo systemd-run --unit=bkc-storage-poweroff --on-active=10s /usr/bin/systemctl poweroff'))
        deadline=time.monotonic()+900
        while time.monotonic()<deadline:
            if 'off' in ipmi(['chassis','power','status']).lower(): break
            time.sleep(5)
        else: raise RuntimeError('Graceful poweroff did not complete; no hard power cycle issued')
    subprocess.run(['ssh-keygen','-R','10.20.0.241','-f','/tmp/bkc-storage-rescue-known_hosts'],capture_output=True)
    print(ipmi(['chassis','power','on']))
    deadline=time.monotonic()+900
    while time.monotonic()<deadline:
        try:
            out=cmd(RESCUE,'cat /run/bkc-storage-rescue; lsblk -dn -o WWN /dev/sda; command -v xfsdump; command -v xfsrestore',timeout=15)
            if BASE in out and WWN in out:
                print(out)
                # Disarm DHCP boot immediately after rescue handoff; retain reservation.
                path=stage(NS1,'disarm-pxe.sh',(ROOT/'scripts/disarm-pxe.sh').read_text())
                print(cmd(NS1,'bash '+path))
                return
        except (RuntimeError,subprocess.TimeoutExpired): pass
        time.sleep(10)
    raise RuntimeError('Rescue handoff deadline exceeded; original partitions remain intact')

def factory_step(name):
    path=stage(FACTORY,name,(ROOT/'scripts'/name).read_text())
    print(cmd(FACTORY,path,timeout=7200))


def repartition():
    evidence=cmd(FACTORY,f'test -s {BASE}/offline-backup.complete && test -s {BASE}/trial-restore.complete && cat {BASE}/root.xfsdump.sha256').split()[0]
    attestation={'trial_restore_verified':True,'disk_wwn':WWN,'root_uuid':UUID,'dump_sha256':evidence,'run_id':RUN}
    att=stage(RESCUE,'backup-attestation.json',json.dumps(attestation),'0600')
    path=stage(RESCUE,'repartition-rescue.py',(ROOT/'scripts/repartition-rescue.py').read_text())
    output=cmd(RESCUE,'flock -n /run/bkc-storage-change.lock env BKC_BACKUP_ATTESTATION='+shlex.quote(att)+' '+path,timeout=300)
    cmd(FACTORY,f'cat > {BASE}/repartition.complete',output)
    print(output)

def storage_layout():
    cmd(FACTORY,f'test -s {BASE}/restore-root.complete')
    path=stage(RESCUE,'storage-layout.py',(ROOT/'scripts/storage-layout.py').read_text())
    output=cmd(RESCUE,'flock -n /run/bkc-storage-change.lock '+path,timeout=900)
    manifest=cmd(RESCUE,'cat /run/bkc-storage-machineconfig.json')
    cmd(FACTORY,f'cat > {BASE}/storage-machineconfig.json',manifest)
    cmd(FACTORY,f'cat > {BASE}/storage-layout.complete',output)
    print(output)

def boot_installed():
    cmd(FACTORY,f'test -s {BASE}/storage-layout.complete')
    print(ipmi(['chassis','bootdev','disk']))
    print(cmd(RESCUE,'systemd-run --unit=bkc-return-installed --on-active=10s /usr/bin/systemctl reboot'))
    deadline=time.monotonic()+1200
    while time.monotonic()<deadline:
        try:
            out=cmd(NODE,'test ! -e /run/bkc-storage-rescue; sudo findmnt -n -o UUID /sysroot; sudo findmnt -n -o SOURCE /var/hpvolumes; sudo blockdev --getsize64 /dev/sda4',timeout=20)
            if UUID in out and 'bkc_storage-vm_disks' in out and str(384*1024**3) in out:
                print(out); return
        except (RuntimeError,subprocess.TimeoutExpired): pass
        time.sleep(15)
    raise RuntimeError('Installed OS/storage readiness deadline exceeded; use SSH and boot diagnostics')

def persist_storage():
    deadline=time.monotonic()+600
    while time.monotonic()<deadline:
        try:
            before=json.loads(cmd(FACTORY,f'cat {BASE}/cluster.before.json'))
            info=json.loads(oc(['get','clusterversion','version','-o','json']))
            if info['spec']['clusterID']!=before['cluster_id']: raise RuntimeError('Cluster identity changed')
            print(oc(['apply','-f',BASE+'/storage-machineconfig.json'])); return
        except (RuntimeError,subprocess.TimeoutExpired): time.sleep(15)
    raise RuntimeError('Cluster API did not return to persist the storage MachineConfig')

def verify():
    deadline=time.monotonic()+1800
    while time.monotonic()<deadline:
        try:
            mcp=json.loads(oc(['get','mcp','master','-o','json']))
            cond={c['type']:c['status'] for c in mcp['status']['conditions']}
            if cond.get('Updated')!='True' or cond.get('Updating')!='False' or cond.get('Degraded')!='False': raise RuntimeError('MachineConfig rollout still progressing')
            # Updated must refer to the new desired config, not the prior render.
            sources=[x['name'] for x in mcp['spec']['configuration'].get('source',[])]
            if '99-master-bkc-vm-storage' not in sources: raise RuntimeError('Storage MachineConfig not rendered yet')
            if mcp['status']['configuration']['name']!=mcp['spec']['configuration']['name']: raise RuntimeError('MachineConfig not applied yet')
            co=json.loads(oc(['get','co','-o','json']))
            bad=[]
            for item in co['items']:
                conditions={c['type']:c['status'] for c in item['status']['conditions']}
                if conditions.get('Available')!='True' or conditions.get('Degraded')!='False' or conditions.get('Progressing')!='False': bad.append(item['metadata']['name'])
            if bad: raise RuntimeError('Operators reconciling: '+', '.join(bad))
            hco=json.loads(oc(['get','hco','kubevirt-hyperconverged','-n','kubevirt-hyperconverged','-o','json']))
            hc={c['type']:c['status'] for c in hco['status']['conditions']}
            if hc.get('Available')!='True' or hc.get('Degraded')!='False': raise RuntimeError('Virtualization reconciling')
            output=cmd(NODE,'sudo findmnt -T /var/hpvolumes; sudo df -hT /sysroot /var/hpvolumes; sudo vgs --devices /dev/disk/by-partlabel/bkc-vm-storage; sudo systemctl is-active var-hpvolumes.mount bkc-storage-activate.service')
            if 'bkc_storage-vm_disks' not in output: raise RuntimeError('VM filesystem is not mounted separately')
            print(output)
            # Reuse the existing PVC write/read proof on the new backing filesystem.
            proof=stage(FACTORY,'storage-proof.py',(ROOT/'scripts/storage-proof.py').read_text())
            print(cmd(FACTORY,'BKC_RUN_ID='+shlex.quote(RUN)+' '+proof,timeout=1500))
            receipt={'run_id':RUN,'root_gib':384,'vm_filesystem_gib':2048,'cluster_identity_preserved':True,'operators_healthy':True,'pvc_persistence_verified':True}
            cmd(FACTORY,f'cat > {BASE}/migration.complete',json.dumps(receipt,indent=2))
            print(json.dumps(receipt,indent=2)); return
        except (RuntimeError,subprocess.TimeoutExpired) as exc:
            print(str(exc)[:200],flush=True);time.sleep(20)
    raise RuntimeError('Post-migration readiness deadline exceeded')

if __name__=='__main__':
    action=os.environ.get('BKC_INPUT_ACTION','prepare')
    step=sys.argv[1]
    if action not in ('prepare','rescue','migrate','status','smoke','finish'): raise SystemExit('Unknown migration action')
    early=('prepare','rescue-smoke','backup-etcd','boot-rescue','backup-filesystem','trial-restore')
    ordered=early+('repartition','restore-root','storage-layout','boot-installed','persist-storage','verify')
    resume=os.environ.get('BKC_INPUT_RESUME_FROM','').strip()
    if resume:
        if resume not in ordered: raise SystemExit('Unknown resume stage')
        if ordered.index(step)<ordered.index(resume):
            print('skip '+step+'; resume_from='+resume); sys.exit(0)
    if action=='status':
        if step=='prepare': status()
        else: print('skip '+step+'; status-only run')
        sys.exit(0)
    if (action=='finish' and step in early) or (action=='rescue' and step not in early) or (action=='smoke' and step not in ('prepare','rescue-smoke')) or (action=='prepare' and step!='prepare'):
        print('skip '+step+'; action='+action); sys.exit(0)
    {'prepare':prepare,'backup-etcd':backup_etcd,'boot-rescue':boot_rescue,
     'rescue-smoke':lambda:factory_step('rescue-smoke.sh'),
     'backup-filesystem':lambda:factory_step('backup-filesystem.sh'),
     'trial-restore':lambda:factory_step('trial-restore.sh'),
     'repartition':repartition,'restore-root':lambda:factory_step('restore-root.sh'),
     'storage-layout':storage_layout,'boot-installed':boot_installed,
     'persist-storage':persist_storage,'verify':verify,'status':status}[step]()
