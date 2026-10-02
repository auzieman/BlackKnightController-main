"""Run on edge; verify authenticated management and save a credential-free receipt."""
import json,urllib.request
from pathlib import Path
api='http://127.0.0.1:9000/api';token=None
def req(p,data=None,method=None):
 h={'Content-Type':'application/json'}
 if token:h['Authorization']='Bearer '+token
 with urllib.request.urlopen(urllib.request.Request(api+p,data=None if data is None else json.dumps(data).encode(),headers=h,method=method),timeout=120) as r:
  raw=r.read();return json.loads(raw) if raw else None
token=req('/auth',{'Username':'admin','Password':Path('/srv/stacks/portainer/admin-password.txt').read_text().strip()})['jwt']
req('/endpoints/6',{'Name':'Retired OpenStack Docker Swarm'},'PUT')
req('/endpoints/7',{'Name':'R730 OKD'},'PUT')
req('/endpoints/snapshot',method='POST')
result={'version':req('/system/status')['Version'],'admin_login':True,'environments':[]}
assert result['version']=='2.45.1'
for e in req('/endpoints'):
 out={k:e.get(k) for k in ['Id','Name','Status','Agent']}
 if e['Id'] in (1,2,7):
  path='/docker/services' if e['Id']==1 else '/kubernetes/api/v1/nodes'
  d=req('/endpoints/'+str(e['Id'])+path);out['resources']=len(d if isinstance(d,list) else d['items'])
  assert out['resources']>0
  if e['Id'] in (2,7):assert out['Agent']['Version']=='2.45.1'
 result['environments'].append(out)
with urllib.request.urlopen('https://portainer.lab.auzietek.com/api/system/status',timeout=20) as r:assert json.load(r)['Version']=='2.45.1'
result['https_verified']=True
Path('/var/lib/bkc/portainer/upgrade-20261002/verified.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
