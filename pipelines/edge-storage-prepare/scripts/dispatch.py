#!/usr/bin/env python3
"""Render -> atomically deliver executable payload -> run -> retain receipts."""
import json,os,re,shlex,subprocess,sys
from pathlib import Path
from jinja2 import Environment,StrictUndefined
root=Path(__file__).resolve().parents[1]
cfg=json.loads((root/'defaults.json').read_text())
run=os.environ['BKC_RUN_ID'];assert re.fullmatch(r'[a-f0-9-]+',run)
phase=sys.argv[1];assert phase in ('prepare','allocate','guest-storage','pvc','verify','status')
action=os.environ.get('BKC_INPUT_ACTION','apply');assert action in ('apply','verify')
if action=='verify' and phase in ('allocate','guest-storage','pvc'):
 print('Read-only allocation mode: skip '+phase);sys.exit(0)
key=os.environ.get('LAB_SSH_IDENTITY','/app/keys/bkc_id_rsa')
base='/var/lib/bkc/edge-storage/runs/'+run
ssh=['ssh','-i',key,'-o','BatchMode=yes','-o','ConnectTimeout=10','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts']
def remote(host,command,data=None,timeout=600):
 return subprocess.check_output(ssh+['root@'+host,command],input=data,text=True,timeout=timeout)
def deliver(host,name,data,mode='0600'):
 remote(host,'install -d -m 0700 '+base)
 path=base+'/'+name
 remote(host,'sh -c '+shlex.quote(f'umask 077; cat > {path}.new && chmod {mode} {path}.new && mv {path}.new {path}'),data)
 return path
def payload(host,name):return deliver(host,name,(root/'scripts'/name).read_text(),'0755')
if phase=='status':
 inventory={}
 inventory['proxmox']=json.loads(remote(cfg['pve_host'],'pvesh get /nodes/pve/storage --output-format json'))
 for host in sorted({n['host'] for n in cfg['nodes']}):
  paths='/ /srv/nfs/kubernetes' if host=='192.168.1.10' else '/ /srv/bkc-pv'
  inventory[host]=remote(host,'df -hT '+paths+'; df -i '+paths+'; findmnt --verify --verbose 2>&1')
 inventory['kubernetes']=remote(cfg['nodes'][0]['host'],'export KUBECONFIG=/etc/kubernetes/admin.conf; kubectl get nodes; kubectl get sc; kubectl get pv; kubectl get pvc -A')
 inventory['warnings']=[]
 for pool in inventory['proxmox']:
  if pool['total'] and pool['avail']/pool['total']<0.15:
   inventory['warnings'].append('Proxmox '+pool['storage']+' has less than 15% available')
  if pool['storage']==cfg['pool'] and pool['avail']/2**30<cfg['minimum_free_gib_after_allocation']:
   inventory['warnings'].append('VM thin pool is below configured free-space floor')
 print(json.dumps(inventory,indent=2))
 deliver(cfg['pve_host'],'status.json',json.dumps(inventory,indent=2))
elif phase in ('prepare','allocate'):
 host=cfg['pve_host'];deliver(host,'defaults.json',json.dumps(cfg))
 if phase=='allocate':deliver(host,'automation.pub',subprocess.check_output(['ssh-keygen','-y','-f',key],text=True))
 path=payload(host,'proxmox.py');print(remote(host,shlex.join([path,phase])))
elif phase=='guest-storage':
 # Relieve the existing full ns1 root first, then mount dedicated new storage.
 for node in sorted(cfg['nodes'],key=lambda n:n['role']!='root-relief'):
  path=payload(node['host'],'guest.py')
  print(remote(node['host'],shlex.join(['env','BKC_STORAGE_NODE='+json.dumps(node),path]),timeout=900),flush=True)
else:
 owner={'bkc.io/owner':'edge-storage-prepare'}
 items=[]
 def obj(kind,name,spec=None,namespace=None,api='v1'):
  o={'apiVersion':api,'kind':kind,'metadata':{'name':name,'labels':owner.copy()}}
  if namespace:o['metadata']['namespace']=namespace
  if spec is not None:o['spec']=spec
  items.append(o);return o
 for ns in ['monitoring','gitea','shared-storage']:obj('Namespace',ns)
 for name,mode in [('bkc-edge-local','WaitForFirstConsumer'),('bkc-ns1-nfs','Immediate')]:
  o=obj('StorageClass',name,api='storage.k8s.io/v1');o.update(provisioner='kubernetes.io/no-provisioner',reclaimPolicy='Retain',volumeBindingMode=mode)
 for node in cfg['nodes']:
  for name,size in node['volumes'].items():
   local=node['role']=='local';ns=('gitea' if name.startswith('gitea') else 'monitoring') if local else 'shared-storage'
   sc='bkc-edge-local' if local else 'bkc-ns1-nfs';access=['ReadWriteOnce' if local else 'ReadWriteMany']
   pvname='bkc-edge-'+name
   spec={'capacity':{'storage':str(size)+'Gi'},'volumeMode':'Filesystem','accessModes':access,'persistentVolumeReclaimPolicy':'Retain','storageClassName':sc,'claimRef':{'namespace':ns,'name':name}}
   if local:
    spec.update(local={'path':'/srv/bkc-pv/'+name},nodeAffinity={'required':{'nodeSelectorTerms':[{'matchExpressions':[{'key':'kubernetes.io/hostname','operator':'In','values':[node['hostname']]}]}]}})
   else:spec.update(nfs={'server':node['host'],'path':'/srv/nfs/kubernetes/'+name},mountOptions=['nfsvers=4.2','hard'])
   obj('PersistentVolume',pvname,spec)
   obj('PersistentVolumeClaim',name,{'accessModes':access,'storageClassName':sc,'volumeName':pvname,'resources':{'requests':{'storage':str(size)+'Gi'}}},ns)
 manifest={'apiVersion':'v1','kind':'List','items':items}
 data=Environment(undefined=StrictUndefined).from_string((root/'templates/storage.json.j2').read_text()).render(manifest=manifest)
 host=cfg['nodes'][0]['host'];deliver(host,'storage.json',data)
 path=payload(host,'cluster.py')
 print(remote(host,shlex.join(['env','BKC_RUN_ID='+run,path,'apply' if phase=='pvc' else 'verify']),timeout=1200))
 if phase=='verify':
  # Receipts/manifests stay; only disposable executable payloads and enrollment key go.
  for host in {n['host'] for n in cfg['nodes']}|{cfg['pve_host']}:
   remote(host,'rm -f '+shlex.join([base+'/'+n for n in ['guest.py','proxmox.py','cluster.py','automation.pub']]))
