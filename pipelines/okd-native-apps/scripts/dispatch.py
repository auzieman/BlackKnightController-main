#!/usr/bin/env python3
"""BKC render/stage/execute coordinator for native OKD applications."""
import json,os,re,shlex,shutil,sqlite3,subprocess,sys,tarfile
from pathlib import Path
from jinja2 import Environment,StrictUndefined
root=Path(__file__).resolve().parents[1];cfg=json.loads((root/'defaults.json').read_text())
run=os.environ['BKC_RUN_ID'];assert re.fullmatch(r'[a-f0-9-]+',run)
phase=sys.argv[1];action=os.environ.get('BKC_INPUT_ACTION','apply')
assert action in ('apply','verify')
stages=['prepare','storage','registry','images','bkc','rx-demo','routes','expose','topology','verify']
start=os.environ.get('BKC_INPUT_START_AT','prepare');assert start in stages
if phase!='prepare' and stages.index(phase)<stages.index(start):
 print('Resume: skip '+phase);sys.exit(0)
if action=='verify' and phase not in ('prepare','verify'):
 print('Verification-only: skip '+phase);sys.exit(0)
base='/var/lib/bkc/okd/native-apps/runs/'+run
key=os.environ.get('LAB_SSH_IDENTITY','/app/keys/bkc_id_rsa')
ssh=['ssh','-i',key,'-o','BatchMode=yes','-o','ConnectTimeout=10','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=/tmp/bkc-okd-edge-known_hosts']
def remote(host,cmd,data=None,timeout=600):
 r=subprocess.run(ssh+[host,cmd],input=data,capture_output=True,timeout=timeout)
 if r.returncode:raise RuntimeError(host+' failed: '+r.stderr.decode(errors='replace')[-1800:])
 return r.stdout.decode()
def deliver(host,name,data,mode='0600'):
 path=base+'/'+name
 if isinstance(data,str):data=data.encode()
 cmd='install -d -m 0700 '+base+' && umask 077 && cat > '+shlex.quote(path+'.new')+' && chmod '+mode+' '+shlex.quote(path+'.new')+' && mv '+shlex.quote(path+'.new')+' '+shlex.quote(path)
 remote(host,cmd,data);return path
def render(name,**context):return Environment(undefined=StrictUndefined).from_string((root/'templates'/name).read_text()).render(**context)
factory=cfg['factory']
# Every stage has its own durable script/config snapshot, not hidden shell setup.
for name in ['defaults.json','sources.json']:deliver(factory,name,(root/name).read_bytes())
script=deliver(factory,'apps.py',(root/'scripts/apps.py').read_bytes(),'0755')
if phase=='prepare':
 for source in ['bkc','rx-demo']:deliver(factory,source+'-source.tgz',(root/'assets'/(source+'-source.tgz')).read_bytes())
 for name in ['apps.yaml','config.yaml','otel-collector.yaml']:deliver(factory,name,(root/'templates'/name).read_bytes())
 deliver(factory,'bkc.Dockerfile',render('bkc.Dockerfile.j2',base=cfg['bkc_base']))
 if action=='apply':
  seed=root/'private-seed';seed.mkdir(mode=0o700,exist_ok=True)
  for directory in ['dictionaries','file_templates','keys']:
   shutil.copytree('/app/'+directory,seed/directory,dirs_exist_ok=True)
  for suffix in ['-wal','-shm']:(seed/'dictionaries'/('bkc.db'+suffix)).unlink(missing_ok=True)
  src=sqlite3.connect('file:/app/dictionaries/bkc.db?mode=ro',uri=True);dest=sqlite3.connect(seed/'dictionaries/bkc.db');src.backup(dest);dest.close();src.close()
  shutil.copytree('/app/runtime/pipelines',seed/'runtime/pipelines',dirs_exist_ok=True)
  archive=root/'private-runtime.tgz'
  with tarfile.open(archive,'w:gz') as tar:
   for child in seed.iterdir():tar.add(child,arcname=child.name)
  deliver(factory,'bkc-runtime.tgz',archive.read_bytes())
  env={k:os.environ[k] for k in ['BKC_SECRET_KEY','BKC_MASTER_SECRET'] if os.environ.get(k)}
  deliver(factory,'bkc-env.json',json.dumps(env))
  archive.unlink();shutil.rmtree(seed)
elif phase=='storage':
 claims=[('openshift-image-registry','bkc-registry'),('bkc-operations','bkc-data'),('bkc-operations','bkc-redis'),('bkc-shared-services','mssql'),('bkc-shared-services','rabbitmq'),('bkc-shared-services','rx-redis')]
 # core can stage in /var/tmp; privilege is used only for the identified data mount.
 nodebase='/var/tmp/bkc-native-apps-'+run
 remote(cfg['node'],'install -d -m 0700 '+nodebase)
 path=nodebase+'/storage.sh';remote(cfg['node'],'cat > '+path+' && chmod 0755 '+path,render('node-storage.sh.j2',claims=claims).encode())
 print(remote(cfg['node'],'sudo '+path),flush=True)
elif phase=='routes':
 cid=remote(cfg['edge'],"docker ps --filter label=com.docker.swarm.service.name=lab-edge_nginx --format '{{.ID}}'").strip();assert re.fullmatch('[a-f0-9]+',cid)
 tls={'certificate':remote(cfg['edge'],'docker exec '+cid+' cat /run/secrets/lab_auzietek_fullchain.pem'),'key':remote(cfg['edge'],'docker exec '+cid+' cat /run/secrets/lab_auzietek_privkey.pem')}
 deliver(factory,'route-tls.json',json.dumps(tls));del tls
elif phase=='expose':
 hosts=[cfg['bkc_host'],cfg['rx_host'],cfg['api_host']]
 mapping={'zone_scope':'lab.auzietek.com','default_ttl':300,'desired_records':[{'name':h,'type':'CNAME','content':'swarm1.lab.auzietek.com','ttl':300,'purpose':'Native OKD application route'} for h in hosts]}
 path=deliver(cfg['ns1'],'dns-map.json',json.dumps(mapping));helper=deliver(cfg['ns1'],'ionos_dns.py',(root/'scripts/ionos_dns.py').read_bytes(),'0755')
 print(remote(cfg['ns1'],'IONOS_DNS_HELPER='+helper+' LAB_DNS_MAP_FILE='+path+' /opt/bkc-lab-certs/apply-and-validate-lab-map.sh'),flush=True)
 ip=json.loads(remote('root@10.20.0.254','ip -j -4 addr show dev red0'));red=next(a['local'] for i in ip for a in i['addr_info'] if a['scope']=='global')
 cid=remote(cfg['edge'],"docker ps --filter label=com.docker.swarm.service.name=lab-edge_nginx --format '{{.ID}}'").strip();assert re.fullmatch('[a-f0-9]+',cid)
 live=remote(cfg['edge'],'docker exec '+cid+' cat /etc/nginx/nginx.conf')
 block=render('nginx.conf.j2',hosts=hosts,red=red)
 pattern=r'    # BEGIN BKC NATIVE APPS\n.*?    # END BKC NATIVE APPS'
 if re.search(pattern,live,re.S):candidate=re.sub(pattern,lambda _:block,live,flags=re.S)
 else:
  assert all(h not in live for h in hosts),'Unmanaged route collision'
  pos=live.rfind('}');candidate=live[:pos]+block+'\n'+live[pos:]
 if candidate!=live:
  deliver(cfg['edge'],'nginx-before.conf',live)
  path=deliver(cfg['edge'],'nginx.conf',candidate,'0644')
  remote(cfg['edge'],'docker cp '+path+' '+cid+':/tmp/bkc-native-test.conf && docker exec '+cid+' nginx -t -c /tmp/bkc-native-test.conf')
  info=json.loads(remote(cfg['edge'],'docker service inspect lab-edge_nginx'))[0]
  old=next(c['ConfigName'] for c in info['Spec']['TaskTemplate']['ContainerSpec']['Configs'] if c.get('File',{}).get('Name')=='/etc/nginx/nginx.conf')
  name='lab-edge_native_'+run
  remote(cfg['edge'],'docker config create '+name+' '+path)
  print(remote(cfg['edge'],'docker service update --detach=false --update-failure-action rollback --config-rm '+old+' --config-add source='+name+',target=/etc/nginx/nginx.conf,mode=0444 lab-edge_nginx',timeout=300))
 sys.exit(0)
# Stream build and rollout logs into BKC as they happen. No secret argv or stdin.
command=shlex.join(['env','BKC_RUN_ID='+run,script,phase])
r=subprocess.run(ssh+[factory,command],timeout=5400)
if r.returncode:raise SystemExit(r.returncode)
if phase=='verify':
 remote(factory,'rm -f '+shlex.join([base+'/'+n for n in ['route-tls.json','bkc-env.json','bkc-runtime.tgz','apps.py']]))
 print('Verified native applications; private temporary payloads cleaned, receipts retained.')
