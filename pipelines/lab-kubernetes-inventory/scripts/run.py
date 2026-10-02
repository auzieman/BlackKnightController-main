#!/usr/bin/env python3
import collections,json,os,re,shlex,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
run=os.environ['BKC_RUN_ID'];assert re.fullmatch('[a-f0-9-]+',run)
phase=sys.argv[1]
key=os.environ.get('LAB_SSH_IDENTITY','/app/keys/bkc_id_rsa')
ssh=['ssh','-i',key,'-o','BatchMode=yes','-o','ConnectTimeout=10','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=/tmp/bkc-kube-inventory-known_hosts']
def call(args,data=None):
 p=subprocess.run(args,input=data,capture_output=True,timeout=900)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-1800:]+p.stdout.decode(errors='replace')[-1800:])
 return p.stdout
if phase=='collect':
 clusters=[]
 for c in json.loads((root/'defaults.json').read_text())['clusters']:
  base='/var/tmp/bkc-kube-inventory/'+run
  remote=ssh+['root@'+c['host']]
  call(remote+['install -d -m 0700 '+base+' && cat > '+base+'/collect.py && chmod 0755 '+base+'/collect.py'],(root/'scripts/collect.py').read_bytes())
  try:
   payload=call(remote+[shlex.join(['env','BKC_CLUSTER_ID='+c['id'],'BKC_KUBE_CLI='+c['cli'],'KUBECONFIG='+c['kubeconfig'],base+'/collect.py'])])
   snapshot=json.loads(payload);assert snapshot['id']==c['id']
   clusters.append(snapshot)
   print(c['id']+': '+json.dumps(dict(collections.Counter(o['kind'] for o in snapshot['objects']))),flush=True)
  finally:call(remote+['rm -f '+base+'/collect.py && rmdir '+base])
 (root/'inventory.json').write_text(json.dumps({'schema_version':1,'run_id':run,'clusters':clusters},indent=2))
elif phase=='publish':
 # The worker and primary web share the tenant dictionary volume.
 sys.path.insert(0,'/app')
 from services.integration_store import get_kubernetes_snapshot_path
 target=get_kubernetes_snapshot_path().with_name('kubernetes_inventory.json')
 target.parent.mkdir(parents=True,exist_ok=True)
 if target.exists():(root/'previous-inventory.json').write_bytes(target.read_bytes())
 temp=target.with_name(target.name+'.'+run+'.tmp');temp.write_bytes((root/'inventory.json').read_bytes());temp.replace(target)
 print('Published complete two-cluster snapshot: '+str(target))
elif phase=='enable':
 remote=ssh+['-o','ProxyCommand='+shlex.join(ssh+['-W','%h:%p','root@192.168.1.10']),'admin-deploy@10.20.0.232']
 base='/var/tmp/bkc-kube-inventory/'+run
 for filename,source in [('enable.py',root/'scripts/enable.py'),('kubernetes_inventory.py',root/'assets/kubernetes_inventory.py'),('graph-inventory.js',root/'assets/graph-inventory.js')]:
  call(remote+['install -d -m 0700 '+base+' && cat > '+base+'/'+filename+' && chmod 0755 '+base+'/'+filename],source.read_bytes())
 print(call(remote+[base+'/enable.py']).decode(),flush=True)
 call(remote+['rm -f '+base+'/enable.py '+base+'/kubernetes_inventory.py '+base+'/graph-inventory.js'])
elif phase=='verify':
 sys.path.insert(0,'/app')
 from services.integration_store import get_kubernetes_snapshot_path
 p=json.loads(get_kubernetes_snapshot_path().with_name('kubernetes_inventory.json').read_text())
 assert p['run_id']==run
 assert {c['id'] for c in p['clusters']}=={'okd-server2','edge-kubernetes'}
 for c in p['clusters']:
  assert any(o['kind']=='Node' for o in c['objects'])
  assert len({o['uid'] for o in c['objects']})==len(c['objects'])
 print('Verified snapshot identity, node inventory, and unique resource UIDs for both clusters.')
else:raise ValueError(phase)
