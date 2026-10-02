import json,subprocess,hashlib
from pathlib import Path
def docker(*a):return subprocess.check_output(['docker',*a],text=True)
cid=docker('ps','--filter','label=com.docker.swarm.service.name=lab-edge_nginx','--format','{{.ID}}').strip();assert len(cid.split())==1
live=docker('exec',cid,'cat','/etc/nginx/nginx.conf')
assert live.count('proxy_pass https://192.168.1.80:10443;')==2
candidate=live.replace('proxy_pass https://192.168.1.80:10443;','proxy_pass https://10.20.0.241:443;')
a=candidate.index('server_name bkc.lab.auzietek.com;');b=candidate.index('server_name bkc-tickets-01.lab.auzietek.com;',a)
segment=candidate[a:b];assert segment.count('proxy_pass http://10.20.0.232:5000;')==1
candidate=candidate[:a]+segment.replace('proxy_pass http://10.20.0.232:5000;','proxy_pass http://192.168.1.15:5000;').replace('# 10.20.0.232 is the Neutron floating/service lane for bkc-swarm-mgr-01.','# Edge BKC stays available during native OKD recovery.')+candidate[b:]
r=Path('/var/lib/bkc/edge-catalog/r730-20261002');r.mkdir(parents=True,exist_ok=True);r.chmod(0o700)
(r/'nginx.before.conf').write_text(live);p=r/'nginx.conf';p.write_text(candidate)
docker('cp',str(p),cid+':/tmp/bkc-r730-nginx.conf');docker('exec',cid,'nginx','-t','-c','/tmp/bkc-r730-nginx.conf')
spec=json.loads(docker('service','inspect','lab-edge_nginx'))[0];old=next(c['ConfigName'] for c in spec['Spec']['TaskTemplate']['ContainerSpec']['Configs'] if c.get('File',{}).get('Name')=='/etc/nginx/nginx.conf')
name='lab-edge_r730_'+hashlib.sha256(candidate.encode()).hexdigest()[:16]
docker('config','create',name,str(p))
print(docker('service','update','--detach=false','--update-failure-action','rollback','--config-rm',old,'--config-add','source='+name+',target=/etc/nginx/nginx.conf,mode=0444','lab-edge_nginx'))
(r/'upstreams.json').write_text(json.dumps({'before_config':old,'after_config':name,'okd':'10.20.0.241:443 via ns1','primary_bkc':'192.168.1.15:5000 edge fallback'},indent=2)+'\n')
