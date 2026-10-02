#!/usr/bin/env python3
"""Read-only cluster inventory. Never retain Secret, ConfigMap, env or pod specs."""
import datetime,json,os,subprocess
cli=os.environ['BKC_KUBE_CLI']
def get(resource):
 p=subprocess.run([cli,'get',resource,'--all-namespaces','-o','json','--request-timeout=45s'],capture_output=True,text=True,timeout=90)
 if p.returncode:raise RuntimeError(resource+': '+p.stderr[-1000:])
 return json.loads(p.stdout)['items']
resources=['nodes','namespaces','deployments.apps','statefulsets.apps','daemonsets.apps','replicasets.apps','jobs.batch','cronjobs.batch','pods','services','ingresses.networking.k8s.io','persistentvolumeclaims','persistentvolumes','storageclasses.storage.k8s.io']
p=subprocess.run([cli,'api-resources','-o','name','--request-timeout=45s'],capture_output=True,text=True,check=True,timeout=90)
available=set(p.stdout.split())
optional=['routes.route.openshift.io','virtualmachines.kubevirt.io','virtualmachineinstances.kubevirt.io','clusteroperators.config.openshift.io','clusterversions.config.openshift.io']
resources += [r for r in optional if r in available]
objects=[]
for resource in resources:
 for obj in get(resource):
  m=obj['metadata'];s=obj.get('status',{});spec=obj.get('spec',{});kind=obj['kind']
  facts={}
  for key in ['phase','replicas','readyReplicas','availableReplicas','currentNumberScheduled','desiredNumberScheduled','numberReady','succeeded','failed','printableStatus']:
   if key in s:facts[key]=s[key]
  for key in ['nodeName','clusterIP','type','storageClassName','volumeName','accessModes','capacity','persistentVolumeReclaimPolicy','host','schedule']:
   if key in spec:facts[key]=spec[key]
  if kind=='Node':facts.update(addresses=s.get('addresses',[]),capacity=s.get('capacity',{}),allocatable=s.get('allocatable',{}),nodeInfo=s.get('nodeInfo',{}))
  if kind=='PersistentVolumeClaim':facts['requestedStorage']=spec.get('resources',{}).get('requests',{}).get('storage','')
  if kind=='PersistentVolume':facts['claimRef']={k:v for k,v in spec.get('claimRef',{}).items() if k in ('name','namespace')}
  if kind=='StorageClass':facts.update(provisioner=obj.get('provisioner'),reclaimPolicy=obj.get('reclaimPolicy'),volumeBindingMode=obj.get('volumeBindingMode'))
  if kind=='Service':facts['ports']=[{k:v for k,v in port.items() if k in ('name','port','targetPort','nodePort','protocol')} for port in spec.get('ports',[])]
  if kind=='Route':facts['backend']=spec.get('to',{}).get('name')
  if kind=='Ingress':facts['hosts']=[r.get('host') for r in spec.get('rules',[])]
  if kind=='ClusterVersion':facts.update(clusterID=spec.get('clusterID'),desired=s.get('desired',{}))
  if kind=='Pod':
   facts['podIP']=s.get('podIP');facts['containers']=[{'name':c['name'],'ready':c.get('ready',False),'restarts':c.get('restartCount',0),'image':c.get('image')} for c in s.get('containerStatuses',[])]
   facts['claims']=[v['persistentVolumeClaim']['claimName'] for v in spec.get('volumes',[]) if 'persistentVolumeClaim' in v]
  conditions=[{k:c[k] for k in ('type','status','reason') if k in c} for c in s.get('conditions',[])]
  objects.append({'uid':m['uid'],'kind':kind,'name':m['name'],'namespace':m.get('namespace',''),'labels':{k:v for k,v in m.get('labels',{}).items() if k.startswith(('app.kubernetes.io/','kubernetes.io/','node-role.kubernetes.io/')) or k=='app'},'owners':[{k:o[k] for k in ('uid','kind','name') if k in o} for o in m.get('ownerReferences',[])],'facts':facts,'conditions':conditions})
assert any(o['kind']=='Node' for o in objects),'No nodes returned'
print(json.dumps({'id':os.environ['BKC_CLUSTER_ID'],'platform':'openshift' if 'routes.route.openshift.io' in available else 'kubernetes','captured_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'objects':objects,'unavailable_optional_resources':[r for r in optional if r not in available]}))
