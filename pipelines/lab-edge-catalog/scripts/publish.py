#!/usr/bin/env python3
"""Publish only the edge HTML config; preserve nginx routes, certificates and ports."""
import hashlib,json,os,re,subprocess,sys,urllib.request
from pathlib import Path
base=Path(__file__).resolve().parent;phase=sys.argv[1];run=os.environ['BKC_RUN_ID']
def docker(*args):return subprocess.check_output(['docker',*args],text=True)
def canonical(html):return '\n'.join(line.rstrip() for line in html.strip().splitlines())
def cid():return docker('ps','--filter','label=com.docker.swarm.service.name=lab-edge_nginx','--format','{{.ID}}').strip()
if phase=='prepare':
 old=docker('exec',cid(),'cat','/usr/share/nginx/html/index.html')
 (base/'index-before.html').write_text(old)
 print('Existing edge catalog captured; nginx service and HTML config found.')
elif phase=='apply':
 live=docker('exec',cid(),'cat','/usr/share/nginx/html/index.html');candidate=(base/'index.html').read_text()
 if canonical(candidate)==canonical(live):print('Edge catalog already matches.');sys.exit(0)
 spec=json.loads(docker('service','inspect','lab-edge_nginx'))[0]
 old=next(c['ConfigName'] for c in spec['Spec']['TaskTemplate']['ContainerSpec']['Configs'] if c.get('File',{}).get('Name')=='/usr/share/nginx/html/index.html')
 name='lab-edge_catalog_'+hashlib.sha256(candidate.encode()).hexdigest()[:16]
 if name not in docker('config','ls','--format','{{.Name}}').splitlines():docker('config','create',name,str(base/'index.html'))
 print(docker('service','update','--detach=false','--update-failure-action','rollback','--config-rm',old,'--config-add','source='+name+',target=/usr/share/nginx/html/index.html,mode=0444','lab-edge_nginx'))
else:
 html=urllib.request.urlopen('http://127.0.0.1:8080/',timeout=10).read().decode()
 assert canonical(html)==canonical((base/'index.html').read_text())
 anchors=re.findall(r'<a\b[^>]*>.*?</a>',html,re.S)
 hrefs=re.findall(r'href="([^"]+)"',html)
 assert not any('esxi.lab.' in h or ':8091' in h or ':8443' in h or ':902' in h for h in hrefs)
 for host in ['lab.auzietek.com/gitea/','bkc.lab.auzietek.com','sft-console.lab.auzietek.com','grafana.lab.auzietek.com/d/bkc-kubernetes-lab']:assert any(host in a for a in anchors)
 count=html.count('class="retired"');assert count==7
 (base/'verified.json').write_text(json.dumps({'disabled_retired_cards':count,'live_links':len(anchors),'sha256':hashlib.sha256(html.encode()).hexdigest()}))
 print('Edge catalog verified: 7 retired ESXi cards have no active link; current controller, OKD and monitoring links present.')
