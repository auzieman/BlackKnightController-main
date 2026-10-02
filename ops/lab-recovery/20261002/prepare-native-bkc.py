#!/usr/bin/env python3
"""Factory-side native app delivery and acceptance. Secrets stay in private files/stdin."""
import base64,hashlib,json,os,subprocess,sys,time,secrets,urllib.request,ssl,shlex
from pathlib import Path
base=Path(__file__).resolve().parent
cfg={};runid='r730-20261002';phase='prepare'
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

assert read('get','clusterversion','version')['spec']['clusterID']=='0853f2a8-3d00-4054-a6f0-c2196a442b17'
ns='bkc-operations'
apply([resource('Namespace',ns)])
for attempt in range(30):
 annotations=read('get','namespace',ns)['metadata'].get('annotations',{})
 if 'openshift.io/sa.scc.uid-range' in annotations:break
 time.sleep(1)
uid=int(annotations['openshift.io/sa.scc.uid-range'].split('/')[0])
items=[resource('StorageClass','bkc-app-local',api='storage.k8s.io/v1',provisioner='kubernetes.io/no-provisioner',volumeBindingMode='WaitForFirstConsumer',reclaimPolicy='Retain')]
for name,size in [('bkc-data',100),('bkc-redis',8)]:
 path=Path('/var/hpvolumes/apps')/ns/name;path.mkdir(parents=True,exist_ok=True);os.chown(path,uid,uid);path.chmod(0o750)
 command(['chcon','-t','container_file_t',str(path)])
 items.append(resource('PersistentVolume','bkc-app-'+ns+'-'+name,spec={'capacity':{'storage':str(size)+'Gi'},'accessModes':['ReadWriteOnce'],'persistentVolumeReclaimPolicy':'Retain','storageClassName':'bkc-app-local','local':{'path':str(path)},'nodeAffinity':{'required':{'nodeSelectorTerms':[{'matchExpressions':[{'key':'kubernetes.io/hostname','operator':'In','values':['openshift01']}]}]}}}))
 items.append(pvc(name,ns,size))
apply(items)
print('Prepared BKC retained PVCs; namespace-owned directories mode 0750 on OKD root. Capacity reservations are not hard quotas.')
