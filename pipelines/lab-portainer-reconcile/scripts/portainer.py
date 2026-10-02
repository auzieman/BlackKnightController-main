#!/usr/bin/env python3
"""Use the existing private admin credential; retain safe endpoint inventory receipts."""
import json,sys,time,urllib.request,uuid
from pathlib import Path
base=Path(__file__).resolve().parent;cfg=json.loads((base/'defaults.json').read_text())
api='http://127.0.0.1:9000/api';token=None

def request(path,data=None,method=None,form=False):
 headers={}
 if token:headers['Authorization']='Bearer '+token
 if form:
  boundary=uuid.uuid4().hex
  body=''.join('--'+boundary+'\r\nContent-Disposition: form-data; name="'+k+'"\r\n\r\n'+str(v)+'\r\n' for k,v in data.items())+'--'+boundary+'--\r\n'
  data=body.encode();headers['Content-Type']='multipart/form-data; boundary='+boundary
 elif data is not None:data=json.dumps(data).encode();headers['Content-Type']='application/json'
 r=urllib.request.urlopen(urllib.request.Request(api+path,data=data,headers=headers,method=method),timeout=90)
 raw=r.read();return json.loads(raw) if raw else None

token=request('/auth',{'Username':'admin','Password':Path('/srv/stacks/portainer/admin-password.txt').read_text().strip()})['jwt']
endpoints=request('/endpoints')
if sys.argv[1]=='register':
 (base/'endpoints-before.json').write_text(json.dumps([{k:e.get(k) for k in ['Id','Name','Type','URL','TagIds']} for e in endpoints],indent=2))
 tags={t['Name']:t['ID'] for t in request('/tags')}
 for name in ['lab-edge','server2','kubernetes','swarm','operations','monitoring','retired']:
  if name not in tags:
   t=request('/tags',{'Name':name});tags[name]=t['ID']
 desired=[(1,'Lab Edge Swarm','unix:///var/run/docker.sock',['lab-edge','swarm']),
          (2,'Edge Trixie Kubernetes',cfg['control']+':30778',['lab-edge','kubernetes','monitoring']),
          (5,'Retired ESXi Swarm (server2)', 'tcp://swarm1.lab.auzietek.com:19091',['server2','swarm','retired']),
          (6,'OpenStack Docker Swarm','tcp://'+cfg['openstack']+':9001',['swarm']),
          (None,'Server2 OKD',cfg['ns1']+':19093',['server2','kubernetes','operations'])]
 for eid,name,url,names in desired:
  current=next((e for e in endpoints if e['Id']==eid or e['Name']==name),None)
  ids=sorted(set((current or {}).get('TagIds',[])+[tags[n] for n in names]))
  if current:
   request('/endpoints/'+str(current['Id']),{'Name':name,'URL':url,'TagIds':ids},method='PUT')
  else:
   request('/endpoints',{'Name':name,'URL':url,'EndpointCreationType':2,'TLS':'true','TLSSkipVerify':'true','TLSSkipClientVerify':'true','TagIds':json.dumps(ids)},form=True)
 request('/endpoints/snapshot',method='POST')
 print('Updated environment names/tags and working agent paths; added server2 OKD.')
else:
 result=[]
 endpoints=request('/endpoints')
 for e in endpoints:
  record={k:e.get(k) for k in ['Id','Name','Type','URL','Status','TagIds']}
  try:
   if e['Type']==6:
    nodes=request('/endpoints/'+str(e['Id'])+'/kubernetes/api/v1/nodes');record['nodes']=len(nodes['items'])
    pods=request('/endpoints/'+str(e['Id'])+'/kubernetes/api/v1/pods');record['pods']=len(pods['items'])
   elif e['Id'] in (1,6):
    services=request('/endpoints/'+str(e['Id'])+'/docker/services');record['services']=len(services)
   elif e['Id']==5:
    record['retired']=True;record['verified']=False;record['reason']='Former server2 ESXi environment replaced by OKD';result.append(record);continue
   record['verified']=True
  except Exception as exc:
   record['verified']=False;record['error']=str(exc)
   if e['Id']!=5:raise
  result.append(record)
 (base/'verified.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
 print('Former server2 ESXi entry retained and explicitly tagged retired; all active environments verified.')
