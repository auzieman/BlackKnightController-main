#!/usr/bin/env python3
"""Persist primary resource graph adapter as Swarm configs; retain rollback receipt."""
import hashlib,json,re,subprocess,time
from pathlib import Path
base=Path(__file__).resolve().parent
service='bkc-alt_bkc'
def cmd(args,data=None):
 p=subprocess.run(args,input=data,capture_output=True,timeout=360)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-2000:])
 return p.stdout

def container():
 ids=cmd(['docker','ps','-q','--filter','label=com.docker.swarm.service.name='+service]).decode().split()
 assert len(ids)==1,'Expected one primary web task'
 return ids[0]
old=json.loads(cmd(['docker','service','inspect',service]))[0]
(base/'service-before.json').write_text(json.dumps(old,indent=2))
source=cmd(['docker','exec',container(),'cat','/app/services/resource_graph.py']).decode()
(base/'resource_graph.before.py').write_text(source)
hook='    from services.kubernetes_inventory import add_inventory\n    add_inventory(graph, _add_resource, _add_relationship)\n\n'
if hook not in source:
 assert source.count('    resources_by_kind = defaultdict(list)')==1
 source=source.replace('    resources_by_kind = defaultdict(list)',hook+'    resources_by_kind = defaultdict(list)')
compile(source,'resource_graph.py','exec')
files={'/app/services/resource_graph.py':source.encode(),'/app/services/kubernetes_inventory.py':(base/'kubernetes_inventory.py').read_bytes()}
route=cmd(['docker','exec',container(),'cat','/app/routes/beta_ui.py']).decode()
(base/'beta_ui.before.py').write_text(route)
route_hook='    from services.kubernetes_inventory import project_workbench\n    elements = project_workbench(graph, elements)'
if route_hook not in route:
 needle='    elements = _beta_graph_elements(cytoscape_elements_from_resource_graph(graph), fabric_cards, pipeline_cards)'
 assert route.count(needle)==1
 route=route.replace(needle,needle+'\n'+route_hook)
compile(route,'beta_ui.py','exec')
files['/app/routes/beta_ui.py']=route.encode()
js=cmd(['docker','exec',container(),'cat','/app/static/beta/beta.js']).decode()
(base/'beta.before.js').write_text(js)
js=re.sub(r'    // BKC_KUBE_GRAPH_BEGIN.*?    // BKC_KUBE_GRAPH_END\n', '', js, flags=re.S)
assert js.endswith('})();\n')
js=js[:-6]+(base/'graph-inventory.js').read_text()+'})();\n'
files['/app/static/beta/beta.js']=js.encode()
changes=[];spec=old['Spec']['TaskTemplate']['ContainerSpec'];configs=spec.get('Configs',[])
for target,data in files.items():
 digest=hashlib.sha256(data).hexdigest()[:16];name='bkc-kube-inventory-'+Path(target).stem.replace('_','-')+'-'+digest
 prior=next((c for c in configs if c.get('File',{}).get('Name')==target),None)
 if prior and prior.get('ConfigName')==name:continue
 if prior:changes+=['--config-rm',prior['ConfigName']]
 for mount in spec.get('Mounts',[]):
  if mount['Target']==target:changes+=['--mount-rm',target]
 probe=subprocess.run(['docker','config','inspect',name],capture_output=True)
 if probe.returncode:cmd(['docker','config','create',name,'-'],data)
 changes+=['--config-add','source='+name+',target='+target+',mode=0444']
try:
 if changes:cmd(['docker','service','update','--detach=false',*changes,service])
 check=b"import json; from services.resource_graph import build_resource_graph; g=build_resource_graph(); r=[r for r in g['resources'] if 'kubernetes inventory' in r['sources']]; assert len(r)>10; print(json.dumps({'inventory_resources':len(r),'inventory_clusters':[x['name'] for x in r if x['kind']=='cluster'],'counts':g['counts']}))"
 for attempt in range(12):
  try:result=cmd(['docker','exec','-i',container(),'python','-'],check);break
  except Exception:
   if attempt==11:raise
   time.sleep(3)
 render=b"""from bkc_server import app
from services import bkc_db
from services.resource_graph import build_resource_graph
app.login_manager.session_protection=None
user=bkc_db.fetch_user_by_username('admin')
g=build_resource_graph()
r=next(r for r in g['resources'] if r['kind']=='volume-claim' and r['facts']['cluster']=='okd-server2')
with app.test_client() as c:
 with c.session_transaction() as s:s.update(_user_id=str(user['id']),_fresh=True,tenant_slug='default')
 for path in ['/resources','/inventory?q=okd-server2','/inventory?resource='+r['id'],'/resources/legacy?kind=volume-claim&resource='+r['id']]:
  response=c.get(path,follow_redirects=True)
  assert response.status_code==200, str((path,response.status_code))
print('Four inventory/resource views rendered successfully.')
"""
 cmd(['docker','exec','-i',container(),'python','-'],render)
 (base/'verified.json').write_bytes(result);print(result.decode())
except Exception:
 current=json.loads(cmd(['docker','service','inspect',service]))[0]
 if changes and current['Spec'] != old['Spec']:
  cmd(['docker','service','rollback','--detach=false',service])
 raise
