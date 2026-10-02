"""Run on edge only after the new VM API and authenticated UI have passed checks."""
import hashlib,json,re,subprocess,urllib.request
from pathlib import Path
def docker(*args):return subprocess.check_output(['docker',*args],text=True)
for url in ['http://10.20.0.130:11434/api/tags','http://10.20.0.130:8080/health']:
 with urllib.request.urlopen(url,timeout=10) as r:assert r.status==200
cid=docker('ps','--filter','label=com.docker.swarm.service.name=lab-edge_nginx','--format','{{.ID}}').strip();assert len(cid.split())==1
live=docker('exec',cid,'cat','/etc/nginx/nginx.conf')
pattern=r'(map \$host \$openwebui_upstream\s*\{\s*default )[^;]+(;)'
candidate,count=re.subn(pattern,r'\g<1>10.20.0.130:8080\2',live)
assert count==1
r=Path('/var/lib/bkc/edge-catalog/ollama-20261002');r.mkdir(parents=True,exist_ok=True)
(r/'nginx.before.conf').write_text(live);p=r/'nginx.conf';p.write_text(candidate)
if candidate!=live:
 docker('cp',str(p),cid+':/tmp/bkc-ollama-nginx.conf')
 docker('exec',cid,'nginx','-t','-c','/tmp/bkc-ollama-nginx.conf')
 spec=json.loads(docker('service','inspect','lab-edge_nginx'))[0]
 old=next(c['ConfigName'] for c in spec['Spec']['TaskTemplate']['ContainerSpec']['Configs'] if c.get('File',{}).get('Name')=='/etc/nginx/nginx.conf')
 name='lab-edge_ollama_'+hashlib.sha256(candidate.encode()).hexdigest()[:16]
 if name not in docker('config','ls','--format','{{.Name}}').splitlines():docker('config','create',name,str(p))
 print(docker('service','update','--detach=false','--update-failure-action','rollback','--config-rm',old,'--config-add','source='+name+',target=/etc/nginx/nginx.conf,mode=0444','lab-edge_nginx'))
print('Open WebUI upstream points to the Ollama VM; TLS and other routes preserved.')
