#!/usr/bin/env python3
"""Create quota-controlled OKD project foundations and verify admission."""
import json, os, subprocess, sys, time
from pathlib import Path

manifest=Path(os.environ['BKC_ZONE_MANIFEST'])
items=json.loads(manifest.read_text())['items']
oc=['/var/lib/bkc/okd/bin/oc','--kubeconfig=/var/lib/bkc/okd/cluster/auth/kubeconfig','--request-timeout=30s']
names={'bkc-shared-services','bkc-operations','bkc-workstations'}
def call(args,payload=None,check=True):
 return subprocess.run(oc+args,input=json.dumps(payload) if payload is not None else None,text=True,capture_output=True,check=check,timeout=45)
def read(args):return json.loads(call(args+['-o','json']).stdout)
def apply(objects,dry=False):
 result=call(['apply','-f','-']+(['--dry-run=server'] if dry else []),{'apiVersion':'v1','kind':'List','items':objects})
 print(result.stdout.strip(),flush=True)
cluster=read(['get','clusterversion','version'])
assert cluster['spec']['clusterID']=='0853f2a8-3d00-4054-a6f0-c2196a442b17','Wrong cluster'
assert {x['metadata']['name'] for x in items if x['kind']=='Namespace'}==names
for x in items:
 assert x['kind'] in ('Namespace','ResourceQuota','LimitRange')
 assert x['metadata'].get('namespace',x['metadata']['name']) in names
existing=read(['get','namespaces'])['items']
for ns in existing:
 if ns['metadata']['name'] in names:
  assert ns['metadata'].get('labels',{}).get('app.kubernetes.io/managed-by')=='bkc','Existing unmanaged project: '+ns['metadata']['name']
phase=sys.argv[1]
if phase=='prepare':
 (manifest.parent/'preflight.json').write_text(json.dumps({'cluster_id':cluster['spec']['clusterID'],'projects':sorted(names),'run_id':os.environ['BKC_RUN_ID']}))
 print('Cluster identity and project ownership verified; manifests rendered.')
elif phase=='apply':
 assert (manifest.parent/'preflight.json').exists()
 apply([x for x in items if x['kind']=='Namespace'])
 resources=[x for x in items if x['kind']!='Namespace']
 apply(resources,dry=True)
 apply(resources)
elif phase=='verify':
 receipts=[]
 for expected in (x for x in items if x['kind']=='ResourceQuota'):
  namespace=expected['metadata']['namespace']
  actual=read(['get','resourcequota','zone-budget','-n',namespace])
  assert actual['spec']['hard']==expected['spec']['hard']
  # Prove the budget is enforced without creating or running a pod.
  pod={'apiVersion':'v1','kind':'Pod','metadata':{'name':'bkc-quota-proof','namespace':namespace},'spec':{'restartPolicy':'Never','containers':[{'name':'proof','image':'registry.k8s.io/pause:3.10','resources':{'requests':{'cpu':'100m','memory':'64Mi'},'limits':{'cpu':'100m','memory':'64Mi'}}}]}}
  deadline=time.monotonic()+90
  while True:
   allowed=call(['create','--dry-run=server','-f','-'],pod,check=False)
   if allowed.returncode==0:break
   if time.monotonic()>deadline:raise RuntimeError(allowed.stderr)
   time.sleep(3)
  pod['spec']['containers'][0]['resources']={'requests':{'cpu':'9','memory':'64Mi'},'limits':{'cpu':'9','memory':'64Mi'}}
  denied=call(['create','--dry-run=server','-f','-'],pod,check=False)
  assert denied.returncode!=0 and 'exceeded quota' in denied.stderr,denied.stderr
  receipts.append({'project':namespace,'hard':actual['spec']['hard'],'small_pod_admitted':True,'over_budget_pod_rejected':True})
 receipt={'run_id':os.environ['BKC_RUN_ID'],'projects':receipts,'applications_deployed':False}
 (manifest.parent/'verified.json').write_text(json.dumps(receipt,indent=2))
 print(json.dumps(receipt,indent=2))
else:raise SystemExit('Unknown phase')
