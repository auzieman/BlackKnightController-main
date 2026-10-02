#!/usr/bin/env python3
import json,os,re,shlex,subprocess,sys
from pathlib import Path
import yaml
from jinja2 import Environment,StrictUndefined
root=Path(__file__).resolve().parents[1];cfg=json.loads((root/'defaults.json').read_text())
run=os.environ['BKC_RUN_ID'];assert re.fullmatch('[a-f0-9-]+',run)
phase=sys.argv[1];assert phase in ('agents','paths','register','verify')
base='/var/lib/bkc/portainer/runs/'+run
ssh=['ssh','-i',os.environ.get('LAB_SSH_IDENTITY','/app/keys/bkc_id_rsa'),'-o','BatchMode=yes','-o','ConnectTimeout=10','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts']
def remote(host,cmd,data=None):
 transport=ssh+(['-o','ProxyCommand='+shlex.join(ssh+['-W','%h:%p','root@'+cfg['ns1']])] if host.startswith('admin-deploy@') else [])
 r=subprocess.run(transport+[host,cmd],input=data,capture_output=True,timeout=700)
 if r.returncode:raise RuntimeError(host+': '+r.stderr.decode(errors='replace')[-1600:])
 return r.stdout

def deliver(host,name,data,mode='0600'):
 if isinstance(data,str):data=data.encode()
 path=base+'/'+name
 remote(host,'install -d -m 0700 '+base+' && cat > '+path+'.new && chmod '+mode+' '+path+'.new && mv '+path+'.new '+path,data)
 return path

edge='root@'+cfg['edge']
if phase=='agents':
 docs=list(yaml.safe_load_all((root/'templates/agent-upstream.yaml').read_text()))
 for d in docs:
  d['metadata'].setdefault('labels',{}).update({'bkc.io/owner':'lab-portainer-reconcile','app.kubernetes.io/part-of':'portainer'})
  if d['kind']=='Service' and d['metadata']['name']=='portainer-agent-headless':d['spec']['publishNotReadyAddresses']=True
  if d['kind']=='Deployment':
   pod=d['spec']['template']['spec'];c=pod['containers'][0]
   c['command']=['/app/agent'];c['workingDir']='/tmp';c['volumeMounts']=[{'name':'agent-tmp','mountPath':'/tmp'}];pod['volumes']=[{'name':'agent-tmp','emptyDir':{}}]
   c['imagePullPolicy']='IfNotPresent';c['resources']={'requests':{'cpu':'50m','memory':'64Mi'},'limits':{'cpu':'500m','memory':'256Mi'}}
   c['securityContext']={'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}}
   c['env'][0]['value']='INFO';pod['securityContext']={'runAsNonRoot':True,'seccompProfile':{'type':'RuntimeDefault'}}
   c['readinessProbe']={'tcpSocket':{'port':9001},'initialDelaySeconds':5}
 # Upstream agent requires administrative Kubernetes API access for Portainer management.
 # Restricted non-root pod admission; no host paths or privileged container.
 for host,prefix,okd in [('root@'+cfg['control'],'KUBECONFIG=/etc/kubernetes/admin.conf kubectl',False),('root@'+cfg['factory'],'KUBECONFIG=/var/lib/bkc/okd/cluster/auth/kubeconfig /var/lib/bkc/okd/bin/oc',True)]:
  items=json.loads(json.dumps(docs))
  if not okd:
   for d in items:
    if d['kind']=='Deployment':d['spec']['template']['spec']['securityContext']['runAsUser']=1000
  path=deliver(host,'agent.json',json.dumps({'apiVersion':'v1','kind':'List','items':items}))
  print(remote(host,prefix+' apply -f '+path).decode(),flush=True)
  print(remote(host,prefix+' rollout status deployment/portainer-agent -n portainer --timeout=300s').decode(),flush=True)
elif phase=='paths':
 # Existing replicated agent moved away from the fixed published host. Swarm routing mesh
 # makes port 9001 independent of its current task placement.
 host='admin-deploy@'+cfg['openstack']
 spec=json.loads(remote(host,'docker service inspect portainer_agent'))[0]
 deliver(edge,'openstack-agent-before.json',json.dumps(spec))
 ports=spec.get('Endpoint',{}).get('Ports',[])
 if not any(p.get('PublishedPort')==9001 and p.get('PublishMode')=='ingress' for p in ports):
  print(remote(host,'docker service update --detach=false --publish-rm published=9001,target=9001,mode=host --publish-add published=9001,target=9001,mode=ingress portainer_agent').decode(),flush=True)
 ns1='root@'+cfg['ns1']
 for ext in ['service']:
  content=Environment(undefined=StrictUndefined).from_string((root/'templates'/('okd-agent.'+ext+'.j2')).read_text()).render(**cfg)
  path=deliver(ns1,'bkc-okd-portainer.'+ext,content,'0644')
  remote(ns1,'install -m 0644 '+path+' /etc/systemd/system/bkc-okd-portainer.'+ext)
 remote(ns1,'command -v socat >/dev/null || dnf -y install socat')
 remote(ns1,'systemctl disable --now bkc-okd-portainer.socket >/dev/null 2>&1 || true')
 remote(ns1,'systemctl daemon-reload && systemctl enable --now bkc-okd-portainer.service')
 # Permit only the known edge management/monitoring clients through ns1 firewalld.
 for port,sources in [(19093,[cfg['edge']]),(19094,['192.168.1.14','192.168.1.59','192.168.1.239'])]:
  for source in sources:
   rule='rule family=ipv4 source address='+source+'/32 port port='+str(port)+' protocol=tcp accept'
   for permanent in [False,True]:remote(ns1,'firewall-cmd --zone=FedoraServer '+('--permanent ' if permanent else '')+'--add-rich-rule='+shlex.quote(rule))
 # Verify TLS ping from the actual Portainer host before changing its endpoint URL.
 check="import urllib.request,ssl; hosts=%r; print([(h,urllib.request.urlopen('https://'+h+'/ping',context=ssl._create_unverified_context(),timeout=10).status) for h in hosts])"%[cfg['openstack']+':9001',cfg['control']+':30778',cfg['ns1']+':19093']
 print(remote(edge,'python3 -c '+shlex.quote(check)).decode())
else:
 deliver(edge,'defaults.json',json.dumps(cfg))
 path=deliver(edge,'portainer.py',(root/'scripts/portainer.py').read_bytes(),'0755')
 print(remote(edge,shlex.join([path,phase])).decode())
 if phase=='verify':remote(edge,'rm -f '+path)
