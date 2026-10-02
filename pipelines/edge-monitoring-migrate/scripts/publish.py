#!/usr/bin/env python3
"""Keep existing public ports, forwarding to accepted Kubernetes services."""
import json,os,subprocess,sys,time,urllib.request
from pathlib import Path
base=Path(__file__).resolve().parent;cfg=json.loads((base/'defaults.json').read_text());run=os.environ['BKC_RUN_ID']
name='monitoring_kube-forward'
def docker(*args):return subprocess.check_output(['docker',*args],text=True)
ports=[(s['port'],s['port'],'monitoring_'+n) for n,s in cfg['services'].items()]+[(4319,4318,'monitoring_tempo')]
existing=docker('service','ls','--format','{{.Name}}').splitlines()
if name in existing:
 for p,_,_ in ports:
  if p!=4319:urllib.request.urlopen('http://127.0.0.1:'+str(p)+('/api/health' if p==3000 else '/-/ready' if p==9090 else '/ready'),timeout=10)
 print('Existing Kubernetes forwarding service verified.');sys.exit(0)
subprocess.run(['docker','run','--rm','-v',str(base/'forward.conf')+':/etc/nginx/nginx.conf:ro','nginx:1.27-alpine','nginx','-t'],check=True)
removed=[]
try:
 for published,target,service in ports:
  print(docker('service','update','--detach=false','--publish-rm',str(target),service),flush=True)
  removed.append((published,target,service))
 config='monitoring_kube_forward_'+run
 docker('config','create',config,str(base/'forward.conf'))
 args=['service','create','--name',name,'--label','bkc.io/owner=edge-monitoring-migrate','--constraint','node.hostname==swarm1.lab.auzietek.com','--config','source='+config+',target=/etc/nginx/nginx.conf','--replicas','1']
 for published,_,_ in ports:args+=['--publish','published='+str(published)+',target='+str(published)]
 args+=['nginx:1.27-alpine'];print(docker(*args))
 for _ in range(30):
  try:
   for p,path in [(3000,'/api/health'),(9090,'/-/ready'),(3100,'/ready'),(3200,'/ready')]:urllib.request.urlopen('http://127.0.0.1:'+str(p)+path,timeout=5)
   break
  except Exception:time.sleep(2)
 else:raise RuntimeError('Forwarded endpoints unhealthy')
 (base/'published.json').write_text(json.dumps({'service':name,'ports':[p for p,_,_ in ports],'run':run}))
 print('Existing monitoring ports now forward to edge Kubernetes; source data and scaled-down services retained.')
except Exception:
 if name in docker('service','ls','--format','{{.Name}}').splitlines():docker('service','rm',name)
 for published,target,service in removed:docker('service','update','--detach=false','--publish-add','published='+str(published)+',target='+str(target),service)
 docker('service','scale',*['monitoring_'+n+'=1' for n in cfg['services']])
 print('Publication failed: restored original Swarm service ports and replicas.',flush=True)
 raise
