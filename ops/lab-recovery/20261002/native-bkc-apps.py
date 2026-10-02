#!/usr/bin/env python3
"""Factory-side native app delivery and acceptance. Secrets stay in private files/stdin."""
import base64,hashlib,json,os,subprocess,sys,time,secrets,urllib.request,ssl,shlex
from pathlib import Path
base=Path(__file__).resolve().parent
cfg=json.loads((base/'defaults.json').read_text());runid=os.environ['BKC_RUN_ID'];phase=sys.argv[1]
state=Path('/var/lib/bkc/r730-recovery');state.mkdir(parents=True,exist_ok=True);state.chmod(0o700)
os.environ['KUBECONFIG']='/etc/kubernetes/static-pod-resources/kube-apiserver-certs/secrets/node-kubeconfigs/localhost-recovery.kubeconfig'
ocbin='/usr/bin/oc'
def oc(*args,data=None):
 r=subprocess.run([ocbin,*args],input=data,text=True,capture_output=True)
 if r.returncode:raise RuntimeError('oc '+args[0]+' failed: '+r.stderr[-1600:])
 return r.stdout.strip()
def read(*args):return json.loads(oc(*args,'-o','json'))
def apply(items,secret=False):
 args=['apply','-f','-']
 if secret:args+=['--server-side','--field-manager=bkc-native-apps']
 print(oc(*args,data=json.dumps({'apiVersion':'v1','kind':'List','items':items})),flush=True)
def command(args,**kw):subprocess.run(args,check=True,**kw)
def meta(name,ns=None):
 m={'name':name,'labels':{'bkc.io/owner':'okd-native-apps'}}
 if ns:m['namespace']=ns
 return m
def resource(kind,name,ns=None,spec=None,api='v1',**extra):
 o={'apiVersion':api,'kind':kind,'metadata':meta(name,ns)}
 if spec is not None:o['spec']=spec
 o.update(extra);return o
def pvc(name,ns,size):return resource('PersistentVolumeClaim',name,ns,{'accessModes':['ReadWriteOnce'],'storageClassName':'bkc-app-local','volumeName':'bkc-app-'+ns+'-'+name,'resources':{'requests':{'storage':str(size)+'Gi'}}})
def service(name,ns,port,target=None):return resource('Service',name,ns,{'selector':{'app':name},'ports':[{'name':'http' if port in (5000,8080) else 'tcp','port':port,'targetPort':target or port}]})
def res(memory='512Mi',cpu='500m',request='128Mi'):
 return {'requests':{'cpu':'100m','memory':request},'limits':{'cpu':cpu,'memory':memory}}
def container(name,image,port=None,env=None,args=None,volume=None,memory='512Mi'):
 c={'name':name,'image':image,'resources':res(memory),'securityContext':{'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}},'env':[{'name':k,'value':v} for k,v in (env or {}).items()]}
 if port:c['ports']=[{'containerPort':port,'name':'http' if port in (5000,8080) else 'tcp'}]
 if args:c['args']=args
 if volume:c['volumeMounts']=[{'name':'data','mountPath':volume[1]}]
 return c
def deploy(name,ns,c,claim=None,sa='default',extra=None):
 pod={'serviceAccountName':sa,'automountServiceAccountToken':False,'containers':[c],'securityContext':{'seccompProfile':{'type':'RuntimeDefault'}}}
 if claim:pod['volumes']=[{'name':'data','persistentVolumeClaim':{'claimName':claim}}]
 if extra:pod.update(extra)
 return resource('Deployment',name,ns,{'replicas':1,'strategy':{'type':'Recreate'},'selector':{'matchLabels':{'app':name}},'template':{'metadata':{'labels':{'app':name}},'spec':pod}},api='apps/v1')
def rollout(ns,name):print(oc('rollout','status','deployment/'+name,'-n',ns,'--timeout=600s'),flush=True)
def secret(name,ns,data):return resource('Secret',name,ns,type='Opaque',stringData=data)
def runpod(name,ns,image,claim,cmd):
 c=container(name,image,memory='1Gi');c['command']=['sh','-ec',cmd];c['volumeMounts']=[{'name':'data','mountPath':'/data'}]
 p=resource('Pod',name,ns,{'restartPolicy':'Never','containers':[c],'volumes':[{'name':'data','persistentVolumeClaim':{'claimName':claim}}],'securityContext':{'seccompProfile':{'type':'RuntimeDefault'},'fsGroupChangePolicy':'OnRootMismatch'},'automountServiceAccountToken':False})
 apply([p]);oc('wait','pod/'+name,'-n',ns,'--for=condition=Ready','--timeout=300s')
def image(name,ns):return json.loads((state/'images.json').read_text())[ns+'/'+name]
assert read('get','clusterversion','version')['spec']['clusterID']==cfg['cluster_id']
if phase=='prepare':
 for name,source in json.loads((base/'sources.json').read_text()).items():
  assert hashlib.sha256((base/(name+'-source.tgz')).read_bytes()).hexdigest()==source['bundle_sha256']
 (base/'prepared.json').write_text(json.dumps({'cluster_id':cfg['cluster_id'],'sources':json.loads((base/'sources.json').read_text())}))
 print('Cluster identity and source bundle checksums verified.')
elif phase=='storage':
 items=[resource('StorageClass','bkc-app-local',api='storage.k8s.io/v1',provisioner='kubernetes.io/no-provisioner',volumeBindingMode='WaitForFirstConsumer',reclaimPolicy='Retain')]
 for ns,name,size in [('openshift-image-registry','bkc-registry',40),('bkc-operations','bkc-data',100),('bkc-operations','bkc-redis',8),('bkc-shared-services','mssql',20),('bkc-shared-services','rabbitmq',8),('bkc-shared-services','rx-redis',4)]:
  items.append(resource('PersistentVolume','bkc-app-'+ns+'-'+name,spec={'capacity':{'storage':str(size)+'Gi'},'accessModes':['ReadWriteOnce'],'storageClassName':'bkc-app-local','persistentVolumeReclaimPolicy':'Retain','local':{'path':'/var/hpvolumes/apps/'+ns+'/'+name},'claimRef':{'namespace':ns,'name':name},'nodeAffinity':{'required':{'nodeSelectorTerms':[{'matchExpressions':[{'key':'kubernetes.io/hostname','operator':'In','values':['openshift01']}]}]}}}))
  items.append(pvc(name,ns,size))
 apply(items)
elif phase=='registry':
 prior=read('get','configs.imageregistry.operator.openshift.io','cluster')
 (base/'registry-before.json').write_text(json.dumps(prior))
 assert prior['spec']['managementState'] in ('Removed','Managed')
 existing=prior['spec'].get('storage',{}).get('pvc',{}).get('claim')
 assert existing in (None,'','bkc-registry'), 'Registry already uses other storage'
 print(oc('patch','configs.imageregistry.operator.openshift.io','cluster','--type=merge','-p',json.dumps({'spec':{'managementState':'Managed','replicas':1,'rolloutStrategy':'Recreate','defaultRoute':True,'storage':{'pvc':{'claim':'bkc-registry'}}}})))
 for _ in range(60):
  if oc('get','deployment','image-registry','-n','openshift-image-registry','--ignore-not-found'):break
  time.sleep(5)
 rollout('openshift-image-registry','image-registry')
 # Factory resolves the private route locally; trust its actual ingress CA.
 hosts=Path('/etc/hosts');line='10.20.0.241 '+cfg['registry_host']
 if line not in hosts.read_text():hosts.write_text(hosts.read_text().rstrip()+'\n'+line+'\n')
 cert=base64.b64decode(read('get','secret','router-ca','-n','openshift-ingress-operator')['data']['tls.crt'])
 certdir=state/'registry-ca';certdir.mkdir(exist_ok=True);(certdir/'ca.crt').write_bytes(cert)
 apply([resource('ServiceAccount','bkc-image-publisher','bkc-operations')])
 for ns in ['bkc-operations','bkc-shared-services']:
  apply([resource('RoleBinding','bkc-image-publisher',ns,api='rbac.authorization.k8s.io/v1',roleRef={'apiGroup':'rbac.authorization.k8s.io','kind':'ClusterRole','name':'system:image-builder'},subjects=[{'kind':'ServiceAccount','name':'bkc-image-publisher','namespace':'bkc-operations'}])])
elif phase=='images':
 token=oc('create','token','bkc-image-publisher','-n','bkc-operations','--duration=2h')
 auth=base/'registry-auth.json';auth.write_text(json.dumps({'auths':{cfg['registry_host']:{'auth':base64.b64encode(('serviceaccount:'+token).encode()).decode()}}}));auth.chmod(0o600)
 images={};sources=json.loads((base/'sources.json').read_text())
 try:
  for project in ['bkc','rx-demo']:
   work=state/('source-'+sources[project]['bundle_sha256'][:16]);work.mkdir(exist_ok=True)
   command(['tar','-xzf',str(base/(project+'-source.tgz')),'-C',str(work)])
   if project=='bkc':
    (work/'Dockerfile.okd').write_text((base/'bkc.Dockerfile').read_text())
    builds=[('bkc','bkc-operations','Dockerfile.okd')]
   else:builds=[(n,'bkc-shared-services','src/'+('rx-ui/Rx.Ui' if n=='rx-ui' else n)+'/Dockerfile') for n in ['api-gateway','legacy-sync-worker','read-model-projection','rx-ui']]
   for name,ns,dockerfile in builds:
    tag=sources[project]['bundle_sha256'][:16];local='localhost/bkc-native/'+name+':'+tag
    command(['podman','build','--network=host','--tls-verify=false','-f',str(work/dockerfile),'-t',local,str(work)],stdout=sys.stdout,stderr=sys.stdout)
    target=cfg['registry_host']+'/'+ns+'/'+name+':'+tag
    digest=base/(name+'-digest')
    command(['podman','push','--authfile',str(auth),'--cert-dir',str(state/'registry-ca'),'--digestfile',str(digest),local,'docker://'+target])
    images[ns+'/'+name]='image-registry.openshift-image-registry.svc:5000/'+ns+'/'+name+'@'+digest.read_text().strip()
    (state/'images.json').write_text(json.dumps(images,indent=2))
 finally:auth.unlink(missing_ok=True)
 print(json.dumps(images,indent=2))
elif phase=='bkc':
 ns='bkc-operations';bkcimage=image('bkc',ns)
 secrets_path=state/'bkc-env.json'
 if not secrets_path.exists():secrets_path.write_text((base/'bkc-env.json').read_text());secrets_path.chmod(0o600)
 apply([secret('bkc-env',ns,json.loads(secrets_path.read_text()))],secret=True)
 c=container('redis','docker.io/library/redis:7-alpine',6379,args=['redis-server','--appendonly','yes'],volume=('bkc-redis','/data'));c['readinessProbe']={'tcpSocket':{'port':6379}}
 apply([deploy('bkc-redis',ns,c,'bkc-redis'),service('bkc-redis',ns,6379)])
 rollout(ns,'bkc-redis')
 # Initial PVC copy only. Re-runs preserve live code and state.
 seed='bkc-seed-'+runid[:8]
 runpod(seed,ns,bkcimage,'bkc-data','mkdir -p /data/source; sleep 3600')
 seeded=oc('exec',seed,'-n',ns,'--','sh','-c','test ! -f /data/source/.bkc-seeded || echo yes')
 if not seeded:
  oc('exec',seed,'-n',ns,'--','sh','-ec','mkdir -p /data/source; cp -r /app/. /data/source/')
  with (base/'bkc-runtime.tgz').open('rb') as f:
   result=subprocess.run([ocbin,'exec','-i',seed,'-n',ns,'--','tar','--no-same-owner','-xzf','-','-C','/data/source'],stdin=f,capture_output=True)
   if result.returncode:raise RuntimeError('Runtime seed extraction failed')
  oc('exec',seed,'-n',ns,'--','sh','-ec','mkdir -p /data/source/runtime/home /data/source/runtime/kube; chmod 0700 /data/source/keys; chmod 0600 /data/source/keys/*; touch /data/source/.bkc-seeded')
 oc('delete','pod',seed,'-n',ns,'--wait=true')
 env={'BKC_JOB_QUEUE_URL':'redis://bkc-redis:6379/2','BKC_RATELIMIT_STORAGE_URI':'redis://bkc-redis:6379/0','BKC_BEHIND_PROXY':'1','HOME':'/app/runtime/home','PYTHONUNBUFFERED':'1'}
 items=[]
 for name,queues in [('bkc-web',None),('bkc-worker','bkc'),('bkc-slow-worker','bkc-slow')]:
  c=container(name,bkcimage,5000 if queues is None else None,env=env,volume=('bkc-data','/app'),memory='1Gi')
  c['volumeMounts'][0]['subPath']='source';c['envFrom']=[{'secretRef':{'name':'bkc-env'}}]
  c['workingDir']='/app'
  if queues:
   c['command']=['python','bkc_worker.py'];c['env'].append({'name':'BKC_WORKER_QUEUES','value':queues})
  else:
   c['command']=['python','-m','flask','--app','bkc_server','run','--host=0.0.0.0','--port=5000','--reload','--no-debugger']
   c['readinessProbe']={'httpGet':{'path':'/ready','port':5000},'initialDelaySeconds':10,'periodSeconds':10}
   c['startupProbe']={'httpGet':{'path':'/ready','port':5000},'failureThreshold':30,'periodSeconds':10}
  c['command']=['sh','-ec','chmod 0700 /app/keys; find /app/keys -maxdepth 1 -type f -exec chmod 0600 {} +; exec '+shlex.join(c['command'])]
  items.append(deploy(name,ns,c,'bkc-data',extra={'securityContext':{'seccompProfile':{'type':'RuntimeDefault'},'fsGroupChangePolicy':'OnRootMismatch'}}))
 items.append(service('bkc-web',ns,5000));apply(items)
 for name in ['bkc-web','bkc-worker','bkc-slow-worker']:rollout(ns,name)
elif phase=='rx-demo':
 import yaml
 ns='bkc-shared-services';secretpath=state/'rx-secrets.json'
 if not secretpath.exists():secretpath.write_text(json.dumps({'SA_PASSWORD':'Rx!'+secrets.token_urlsafe(24),'RABBITMQ_DEFAULT_USER':'rxapp','RABBITMQ_DEFAULT_PASS':secrets.token_urlsafe(24)}));secretpath.chmod(0o600)
 apply([secret('rx-demo-secrets',ns,json.loads(secretpath.read_text()))],secret=True)
 items=[]
 for filename in ['apps.yaml','config.yaml','otel-collector.yaml']:
  for o in yaml.safe_load_all((base/filename).read_text()):
   if not o:continue
   o['metadata']['namespace']=ns;o['metadata'].setdefault('labels',{})['bkc.io/owner']='okd-native-apps'
   if o['kind']=='Deployment':
    ps=o['spec']['template']['spec'];ps['securityContext']={'seccompProfile':{'type':'RuntimeDefault'}}
    for c in ps['containers']:
     if c['image'].startswith('rx-demo/'):c['image']=image(c['image'].split('/')[1].split(':')[0],ns)
     c.setdefault('env',[]).append({'name':'HOME','value':'/tmp'});c['resources']=res('512Mi');c['securityContext']={'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}}
   if o['kind']=='Service':
    o['spec']['type']='ClusterIP'
    for p in o['spec']['ports']:p.pop('nodePort',None)
   if o['kind']=='ConfigMap' and o['metadata']['name']=='rx-demo-config':
    o['data'].update(OTEL_ENDPOINT_HTTP='http://otel-collector:4318',API_BASE_URL='http://api-gateway:8080',REDIS_ENDPOINT='rx-redis:6379',OTEL_ENVIRONMENT='okd-server2',LOKI_ENDPOINT='http://192.168.1.15:3100/loki/api/v1/push',TEMPO_ENDPOINT='http://192.168.1.15:4319')
   items.append(o)
 # SQL Server's supported UID is isolated to a dedicated service account.
 apply([resource('ServiceAccount','rx-mssql',ns)])
 print(oc('adm','policy','add-scc-to-user','nonroot-v2','-z','rx-mssql','-n',ns))
 c=container('mssql','mcr.microsoft.com/mssql/server:2022-latest',1433,env={'ACCEPT_EULA':'Y','MSSQL_PID':'Developer','MSSQL_MEMORY_LIMIT_MB':'2048'},volume=('mssql','/var/opt/mssql'),memory='3Gi')
 c['env'].append({'name':'MSSQL_SA_PASSWORD','valueFrom':{'secretKeyRef':{'name':'rx-demo-secrets','key':'SA_PASSWORD'}}});c['securityContext']['runAsUser']=10001;c['securityContext']['capabilities']['add']=['NET_BIND_SERVICE'];c['resources']=res('3Gi','1','2Gi')
 c['readinessProbe']={'tcpSocket':{'port':1433},'initialDelaySeconds':20,'periodSeconds':10}
 items += [deploy('mssql',ns,c,'mssql',sa='rx-mssql',extra={'securityContext':{'runAsUser':10001,'fsGroup':10001,'seccompProfile':{'type':'RuntimeDefault'}}}),service('mssql',ns,1433)]
 c=container('rabbitmq','docker.io/library/rabbitmq:3.12-management',5672,env={'HOME':'/var/lib/rabbitmq'},volume=('rabbitmq','/var/lib/rabbitmq'),memory='1Gi')
 c['envFrom']=[{'secretRef':{'name':'rx-demo-secrets'}}];c['readinessProbe']={'tcpSocket':{'port':5672},'initialDelaySeconds':15}
 items += [deploy('rabbitmq',ns,c,'rabbitmq'),service('rabbitmq',ns,5672)]
 c=container('redis','docker.io/library/redis:7-alpine',6379,args=['redis-server','--appendonly','yes'],volume=('rx-redis','/data'));c['readinessProbe']={'tcpSocket':{'port':6379}}
 items += [deploy('rx-redis',ns,c,'rx-redis'),service('rx-redis',ns,6379)]
 apply(items)
 for name in ['mssql','rabbitmq','rx-redis','otel-collector','legacy-sync-worker','read-model-projection','api-gateway','rx-ui']:rollout(ns,name)
elif phase=='routes':
 tls=json.loads((base/'route-tls.json').read_text());items=[]
 for name,ns,host,service_name,port in [('bkc','bkc-operations',cfg['bkc_host'],'bkc-web',5000),('rx-ui','bkc-shared-services',cfg['rx_host'],'rx-ui',8080),('rx-api','bkc-shared-services',cfg['api_host'],'api-gateway',8080)]:
  items.append(resource('Route',name,ns,{'host':host,'to':{'kind':'Service','name':service_name},'port':{'targetPort':port},'tls':{'termination':'edge','insecureEdgeTerminationPolicy':'Redirect',**tls}},api='route.openshift.io/v1'))
 apply(items,secret=True)
elif phase=='topology':
 groups={'bkc-operations':'blackknight','bkc-shared-services':'rx-demo'}
 links={'bkc-web':['bkc-redis'],'bkc-worker':['bkc-redis'],'bkc-slow-worker':['bkc-redis'],
        'rx-ui':['api-gateway'],'api-gateway':['rabbitmq','rx-redis','otel-collector'],
        'legacy-sync-worker':['rabbitmq','mssql','otel-collector'],
        'read-model-projection':['rabbitmq','rx-redis','otel-collector']}
 receipt=[]
 for ns,group in groups.items():
  for kind in ['deployment','service','route','pvc']:
   for item in read('get',kind,'-n',ns,'-l','bkc.io/owner=okd-native-apps')['items']:
    name=item['metadata']['name']
    labels={'app.kubernetes.io/part-of':group,'app.kubernetes.io/name':name,'app.kubernetes.io/managed-by':'bkc'}
    metadata={'labels':labels}
    if kind=='deployment':
     metadata['annotations']={'app.openshift.io/connects-to':json.dumps([{'apiVersion':'apps/v1','kind':'Deployment','name':n} for n in links.get(name,[])])}
    print(oc('patch',kind,name,'-n',ns,'--type=merge','-p',json.dumps({'metadata':metadata})))
    receipt.append({'namespace':ns,'kind':kind,'name':name,'group':group})
 (base/'topology.json').write_text(json.dumps(receipt,indent=2))
elif phase=='verify':
 results={}
 for host,path in [(cfg['bkc_host'],'/ready'),(cfg['rx_host'],'/readyz'),(cfg['api_host'],'/readyz')]:
  with urllib.request.urlopen('https://'+host+path,timeout=30) as response:results[host]=json.load(response)
 api='https://'+cfg['api_host'];rxid='bkc-okd-'+runid[:8]
 request=urllib.request.Request(api+'/prescriptions/'+rxid+'/approve',data=json.dumps({'approvedBy':'BKC pipeline','notes':'Synthetic deployment verification'}).encode(),headers={'Content-Type':'application/json'},method='POST')
 with urllib.request.urlopen(request,timeout=30) as r:assert r.status==202
 for _ in range(60):
  with urllib.request.urlopen(api+'/prescriptions/'+rxid,timeout=20) as r:prescription=json.load(r)
  if str(prescription.get('status','')).lower()=='approved':break
  time.sleep(2)
 else:raise RuntimeError('rx-demo approval did not reach the read model')
 results['rx-demo-transaction']=prescription
 # Exercise the real native BKC queue/worker through an existing read-only pipeline.
 import re
 trigger=oc('exec','deployment/bkc-web','-n','bkc-operations','--','python','bkc_cli.py','trigger-pipeline','--pipeline-id','edge-storage-status','--notes','Native OKD worker acceptance: read-only storage inventory')
 child=re.search(r'run_id: ([a-f0-9-]+)',trigger)
 assert child, 'Native BKC did not return a pipeline run ID'
 child=child.group(1)
 code=f"from services.automation_runs import load_runs; print(next(r for r in load_runs() if r['id']=={child!r})['status'])"
 for _ in range(90):
  status=oc('exec','deployment/bkc-web','-n','bkc-operations','--','python','-c',code).strip()
  if status=='complete':break
  if status in ('failed','cancelled'):raise RuntimeError('Native worker proof '+status+': '+child)
  time.sleep(3)
 else:raise RuntimeError('Native worker proof timed out: '+child)
 results['native-bkc-pipeline']={'run_id':child,'status':status,'pipeline_id':'edge-storage-status'}

 for ns in ['bkc-operations','bkc-shared-services']:
  results[ns]=[{'name':p['metadata']['name'],'phase':p['status']['phase']} for p in read('get','pvc','-n',ns)['items']]
 (base/'verified.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
else:raise ValueError(phase)
