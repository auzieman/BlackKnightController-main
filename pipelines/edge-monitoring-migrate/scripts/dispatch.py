#!/usr/bin/env python3
"""BKC-owned migration: private snapshots, quiesced copy, apply, acceptance, cutover."""
import json,os,re,shlex,subprocess,sys,time
import yaml
from pathlib import Path
from jinja2 import Environment,StrictUndefined
root=Path(__file__).resolve().parents[1]
cfg=json.loads((root/'defaults.json').read_text());run=os.environ['BKC_RUN_ID']
assert re.fullmatch('[a-f0-9-]+',run)
phase=sys.argv[1];stages=['prepare','migrate','collectors','publish','verify']
assert phase in stages
start=os.environ.get('BKC_INPUT_START_AT','prepare');assert start in stages
action=os.environ.get('BKC_INPUT_ACTION','apply');assert action in ('apply','dashboards','verify')
if phase!='prepare' and (stages.index(phase)<stages.index(start) or (action=='verify' and phase!='verify') or (action=='dashboards' and phase not in ('collectors','verify'))):
 print('Skip '+phase);sys.exit(0)
base='/var/lib/bkc/edge-monitoring/runs/'+run
key=os.environ.get('LAB_SSH_IDENTITY','/app/keys/bkc_id_rsa')
ssh=['ssh','-i',key,'-o','BatchMode=yes','-o','ConnectTimeout=10','-o','ControlMaster=auto','-o','ControlPersist=60','-o','ControlPath=/tmp/bkc-monitor-%C','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts']
def remote(host,command,data=None,timeout=900):
 r=subprocess.run(ssh+['root@'+host,command],input=data,capture_output=True,timeout=timeout)
 if r.returncode:raise RuntimeError(host+': '+r.stderr.decode(errors='replace')[-2000:])
 return r.stdout

def deliver(host,name,data,mode='0600'):
 if isinstance(data,str):data=data.encode()
 path=base+'/'+name
 remote(host,'install -d -m 0700 '+base+' && cat > '+path+'.new && chmod '+mode+' '+path+'.new && mv '+path+'.new '+path,data)
 return path

def kube(*args,data=None):
 return remote(cfg['control'],'KUBECONFIG=/etc/kubernetes/admin.conf kubectl '+shlex.join(args),data)

def stop_destination():
 deployments=json.loads(kube('get','deployments','-n','monitoring','-l','bkc.io/owner=edge-monitoring-migrate','-o','json'))['items']
 for d in deployments:kube('scale','deployment/'+d['metadata']['name'],'-n','monitoring','--replicas=0')

def invoke(stage):
 if stage=='deploy':
  from telemetry import stage_plugins
  stage_plugins(cfg,remote,deliver)
 command=shlex.join(['env','BKC_RUN_ID='+run,base+'/monitor.py',stage])
 r=subprocess.run(ssh+['root@'+cfg['control'],command],timeout=1200)
 if r.returncode:raise RuntimeError('monitor.py '+stage+' failed')

for name in ['defaults.json']:deliver(cfg['control'],name,(root/name).read_bytes())
deliver(cfg['control'],'refresh.py',(root/'scripts/refresh.py').read_bytes(),'0644')
deliver(cfg['control'],'monitor.py',(root/'scripts/monitor.py').read_bytes(),'0755')
if phase=='prepare':
 specs=json.loads(remote(cfg['edge'],'docker service inspect '+' '.join('monitoring_'+n for n in cfg['services'])))
 deliver(cfg['control'],'swarm-before.json',json.dumps(specs))
 files={'prometheus.yml':'/srv/stacks/monitoring/prometheus.yml','loki.yml':'/srv/stacks/monitoring/loki-config.yml','tempo.yml':'/srv/tempo/config/tempo.yml','datasources.yml':'/srv/stacks/monitoring/grafana-datasources.yml','dashboards.yml':'/srv/stacks/monitoring/grafana-dashboards.yml'}
 parsed={}
 for name,path in files.items():
  content=remote(cfg['edge'],'cat '+path);deliver(cfg['control'],name,content);parsed[name]=yaml.safe_load(content)
 deliver(cfg['control'],'parsed-config.json',json.dumps(parsed,default=str))
 dashboards=json.loads(remote(cfg['edge'],"python3 -c "+shlex.quote("import json,pathlib; print(json.dumps({p.name:p.read_text() for p in pathlib.Path('/srv/stacks/monitoring/dashboards').glob('*.json')}))")))
 for asset in (root/'assets').glob('*.json'):dashboards[asset.name]=asset.read_text()
 deliver(cfg['control'],'dashboards.json',json.dumps(dashboards))
 for n,s in cfg['services'].items():
  pv=json.loads(kube('get','pv','bkc-edge-'+n,'-o','json'))
  assert pv['spec']['local']['path']=='/srv/bkc-pv/'+n and pv['spec']['claimRef']['namespace']=='monitoring'
  assert pv['status']['phase']=='Bound'
  remote(s['host'],'mountpoint -q /srv/bkc-pv && test -d /srv/bkc-pv/'+n)
 print('Existing services/configuration captured privately; all four retained PVCs and data mounts verified.')
 invoke('prepare')
elif phase=='migrate':
 migrated=remote(cfg['control'],'test -f /var/lib/bkc/edge-monitoring/accepted.json && echo yes || true').strip()==b'yes'
 if migrated:
  print('Accepted migration exists; preserve live Kubernetes data.');invoke('deploy');invoke('verify');sys.exit(0)
 stopped=False
 try:
  print('Quiescing four Swarm services for consistent filesystem capture.',flush=True)
  remote(cfg['edge'],'docker service scale '+' '.join('monitoring_'+n+'=0' for n in cfg['services']))
  stopped=True
  for _ in range(60):
   running=remote(cfg['edge'],"docker ps --format '{{.Names}}'").decode().splitlines()
   if not any(any(x.startswith('monitoring_'+n+'.') for n in cfg['services']) for x in running):break
   time.sleep(2)
  else:raise RuntimeError('Source containers did not stop')
  stop_destination()
  # In a retry, require any destination writers to terminate before copying.
  for _ in range(60):
   pods=json.loads(kube('get','pods','-n','monitoring','-l','bkc.io/owner=edge-monitoring-migrate','-o','json'))['items']
   if not pods:break
   time.sleep(2)
  else:raise RuntimeError('Destination pods still present')
  for n,s in cfg['services'].items():
   target='/srv/bkc-pv/'+n
   # A failed previous seed is preserved separately; only known seed data is moved.
   listing=remote(s['host'],'find '+target+' -mindepth 1 -maxdepth 1 -printf "%f\\n"').decode().splitlines()
   allowed=all(x.startswith('bkc-') or x.startswith('.bkc-') or x=='lost+found' for x in listing)
   if not allowed and '.bkc-seed-started' not in listing:raise RuntimeError('Unmanaged destination data: '+n)
   remote(s['host'],'mountpoint -q /srv/bkc-pv && '+('mv '+target+' '+target+'.retry-'+run+' && mkdir '+target+' && ' if '.bkc-seed-started' in listing else '')+'touch '+target+'/.bkc-seed-started')
   if n!='grafana' and not cfg.get('preserve_telemetry_history',False):
    remote(s['host'],'chown -R '+str(s['uid'])+':'+str(s['uid'])+' '+target)
    deliver(cfg['control'],n+'-copy.json',json.dumps({'fresh_telemetry':True,'source_preserved':True}))
    print('Start fresh '+n+' telemetry; original source history retained.',flush=True)
    continue
   print('Streaming quiesced '+n+' data to its retained PVC.',flush=True)
   src=subprocess.Popen(ssh+['root@'+cfg['edge'],'tar --numeric-owner -C '+s['source']+' -cpf - .'],stdout=subprocess.PIPE)
   dest=subprocess.run(ssh+['root@'+s['host'],'tar --numeric-owner -C '+target+' -xpf - && chown -R '+str(s['uid'])+':'+str(s['uid'])+' '+target],stdin=src.stdout,timeout=1200)
   src.stdout.close();assert src.wait()==0 and dest.returncode==0,'Capture failed: '+n
   # Verify every copied regular file before application startup (credentials remain private).
   script="import pathlib,hashlib,json; p=pathlib.Path(%r); print(json.dumps({str(f.relative_to(p)):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in p.rglob('*') if f.is_file() and not f.is_symlink() and not f.name.startswith('.bkc-')}))"
   before=json.loads(remote(cfg['edge'],'python3 -c '+shlex.quote(script%s['source'])))
   after=json.loads(remote(s['host'],'python3 -c '+shlex.quote(script%target)))
   assert all(after.get(k)==v for k,v in before.items()),'Copied contents differ: '+n
   deliver(cfg['control'],n+'-copy.json',json.dumps({'files':len(before),'sha256_verified':True}))
  invoke('deploy');invoke('verify')
 except Exception:
  if stopped:
   print('Migration failed; restoring source service replicas.',flush=True)
   try:stop_destination()
   finally:remote(cfg['edge'],'docker service scale '+' '.join('monitoring_'+n+'=1' for n in cfg['services']))
  raise
elif phase=='collectors':
 if action=='dashboards':
  invoke('dashboards');sys.exit(0)
 from telemetry import enroll
 enroll(root,cfg,base,run,ssh,remote,deliver)
 path=deliver('10.20.0.130','okd-federate.py',(root/'scripts/okd-federate.py').read_bytes(),'0755')
 credentials=remote('10.20.0.130',path)
 deliver(cfg['control'],'okd-metrics.json',credentials)
 for ext in ['service']:
  content=Environment(undefined=StrictUndefined).from_string((root/'templates'/('okd-metrics.'+ext+'.j2')).read_text()).render(**cfg)
  path=deliver('192.168.1.10','bkc-okd-metrics.'+ext,content,'0644')
  remote('192.168.1.10','install -m 0644 '+path+' /etc/systemd/system/bkc-okd-metrics.'+ext)
 remote('192.168.1.10','command -v socat >/dev/null || dnf -y install socat')
 remote('192.168.1.10','systemctl disable --now bkc-okd-metrics.socket >/dev/null 2>&1 || true')
 remote('192.168.1.10','systemctl daemon-reload && systemctl enable --now bkc-okd-metrics.service')
 for source in cfg['nodes']:
  rule='rule family=ipv4 source address='+source+'/32 port port=19094 protocol=tcp accept'
  for permanent in [False,True]:remote('192.168.1.10','firewall-cmd --zone=FedoraServer '+('--permanent ' if permanent else '')+'--add-rich-rule='+shlex.quote(rule))
 invoke('collectors')
 remote(cfg['control'],'rm -f '+base+'/okd-metrics.json')
elif phase=='publish':
 invoke('verify')
 forward=Environment(undefined=StrictUndefined).from_string((root/'templates/forward.conf.j2').read_text()).render(**cfg)
 path=deliver(cfg['edge'],'forward.conf',forward,'0644')
 deliver(cfg['edge'],'publish.py',(root/'scripts/publish.py').read_bytes(),'0755')
 deliver(cfg['edge'],'defaults.json',json.dumps(cfg))
 r=subprocess.run(ssh+['root@'+cfg['edge'],shlex.join(['env','BKC_RUN_ID='+run,base+'/publish.py'])],timeout=600)
 if r.returncode:raise RuntimeError('Endpoint publication failed; inspect rollback receipt')
 remote(cfg['control'],'cp '+base+'/verified.json /var/lib/bkc/edge-monitoring/accepted.json')
else:
 invoke('verify')
 print(remote(cfg['edge'],"python3 -c "+shlex.quote("import urllib.request; print([(p,urllib.request.urlopen('http://127.0.0.1:'+str(p)+u,timeout=10).status) for p,u in [(3000,'/api/health'),(9090,'/-/ready'),(3100,'/ready'),(3200,'/ready')]])")).decode())
 remote(cfg['control'],'rm -f '+base+'/swarm-before.json '+base+'/monitor.py')
 print('Verified monitoring migration; private temporary service snapshot removed, source data retained.')
