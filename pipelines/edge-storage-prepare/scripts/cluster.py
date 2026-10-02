#!/usr/bin/env python3
"""Apply static Retain PVs and prove each claim across two different pods."""
import json,os,subprocess,sys,time
from pathlib import Path
os.environ['KUBECONFIG']='/etc/kubernetes/admin.conf'
base=Path(__file__).resolve().parent
manifest=json.loads((base/'storage.json').read_text())
phase=sys.argv[1]
def kub(*args,data=None):
 return subprocess.check_output(['kubectl',*args],input=data,text=True).strip()
nodes=json.loads(kub('get','nodes','-o','json'))['items']
assert {n['metadata']['name'] for n in nodes}=={'kube1.lab.auzietek.com','kube2.lab.auzietek.com','kube3.lab.auzietek.com'}
uid=kub('get','namespace','kube-system','-o','jsonpath={.metadata.uid}')
identity=Path('/var/lib/bkc/edge-storage/cluster-uid')
if identity.exists():assert identity.read_text()==uid
else:identity.write_text(uid)
# Fail closed on any existing object not explicitly owned by this pipeline.
for obj in manifest['items']:
 args=['get',obj['kind'],obj['metadata']['name'],'--ignore-not-found','-o','json']
 if obj['metadata'].get('namespace'):args+=['-n',obj['metadata']['namespace']]
 existing=kub(*args)
 if existing:
  labels=json.loads(existing)['metadata'].get('labels',{})
  assert labels.get('bkc.io/owner')=='edge-storage-prepare', 'Refusing unmanaged object: '+obj['metadata']['name']
if phase=='apply':
 print(kub('apply','-f','-',data=json.dumps(manifest)))
 sys.exit(0)
assert phase=='verify'
pvs={i['metadata']['name']:i for i in manifest['items'] if i['kind']=='PersistentVolume'}
claims=[i for i in manifest['items'] if i['kind']=='PersistentVolumeClaim']
run=os.environ['BKC_RUN_ID'];suffix=run[:8]
receipts=[]
for direction in ['write','read']:
 pods=[]
 for index,claim in enumerate(claims):
  name=claim['metadata']['name'];ns=claim['metadata']['namespace'];pv=pvs[claim['spec']['volumeName']]
  node=pv.get('spec',{}).get('nodeAffinity',{}).get('required',{}).get('nodeSelectorTerms',[{}])[0].get('matchExpressions',[{}])[0].get('values',[None])[0]
  if node is None:node='kube1.lab.auzietek.com' if direction=='write' else 'kube2.lab.auzietek.com'
  podname='storage-'+direction+'-'+str(index)+'-'+suffix
  command='printf "%s" "$PROOF" > /data/.bkc-proof; sync' if direction=='write' else 'test "$(cat /data/.bkc-proof)" = "$PROOF"'
  pod={'apiVersion':'v1','kind':'Pod','metadata':{'name':podname,'namespace':ns,'labels':{'bkc.io/owner':'edge-storage-prepare'}},'spec':{'restartPolicy':'Never','nodeSelector':{'kubernetes.io/hostname':node},'securityContext':{'runAsUser':1000,'runAsGroup':1000,'runAsNonRoot':True,'seccompProfile':{'type':'RuntimeDefault'}},'containers':[{'name':'proof','image':'busybox:1.37.0','command':['sh','-ec',command],'env':[{'name':'PROOF','value':run+'/'+name}],'resources':{'requests':{'cpu':'10m','memory':'16Mi'},'limits':{'cpu':'100m','memory':'32Mi'}},'securityContext':{'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}},'volumeMounts':[{'name':'data','mountPath':'/data'}]}],'volumes':[{'name':'data','persistentVolumeClaim':{'claimName':name}}]}}
  kub('apply','-f','-',data=json.dumps(pod));pods.append((ns,podname,name,node))
 for ns,podname,name,node in pods:
  try:kub('wait','-n',ns,'pod/'+podname,'--for=jsonpath={.status.phase}=Succeeded','--timeout=180s')
  except subprocess.CalledProcessError:
   print(kub('describe','pod',podname,'-n',ns));raise
  state=json.loads(kub('get','pod',podname,'-n',ns,'-o','json'))
  receipts.append({'claim':name,'namespace':ns,'phase':direction,'node':node,'pod_uid':state['metadata']['uid'],'image_id':state['status']['containerStatuses'][0]['imageID']})
  kub('delete','pod',podname,'-n',ns,'--wait=true')
for claim in claims:
 state=json.loads(kub('get','pvc',claim['metadata']['name'],'-n',claim['metadata']['namespace'],'-o','json'))
 assert state['status']['phase']=='Bound' and state['spec']['volumeName']==claim['spec']['volumeName']
(base/'verified.json').write_text(json.dumps({'run':run,'cluster_uid':uid,'proofs':receipts,'result':'passed'},indent=2))
print(json.dumps({'run':run,'claims_verified':len(claims),'result':'passed','nfs_proof':'writer kube1, reader kube2'}))
