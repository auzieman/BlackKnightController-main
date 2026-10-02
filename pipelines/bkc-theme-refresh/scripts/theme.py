#!/usr/bin/env python3
"""Host-side presentation-only rollout with private backups and acceptance."""
import hashlib,io,json,os,re,subprocess,sys,tarfile,time,urllib.request
from pathlib import Path
base=Path(__file__).resolve().parent;target=json.loads((base/'target.json').read_text());phase=sys.argv[1]
action=os.environ.get('BKC_THEME_ACTION','apply');run=target['run_id'];assert re.fullmatch('[a-f0-9-]+',run)
payload=base/'payload';preview='/tmp/bkc-theme-'+run
if target['platform']=='okd':os.environ['KUBECONFIG']='/var/lib/bkc/okd/cluster/auth/kubeconfig'
def cmd(args,data=None,timeout=180):
 r=subprocess.run(args,input=data,capture_output=True,timeout=timeout)
 if r.returncode:raise RuntimeError('Command failed: '+str(args[:3])+' '+r.stderr.decode(errors='replace')[-1800:])
 return r.stdout

def engine():
 if target['platform']=='okd':return ['/var/lib/bkc/okd/bin/oc','exec','-i','-n',target['namespace'],'deployment/'+target['deployment'],'--']
 ids=cmd(['docker','ps','-q','--filter','label=com.docker.swarm.service.name='+target['service']]).decode().split()
 assert len(ids)==1,'Expected one local web task for '+target['service']
 return ['docker','exec','-i',ids[0]]

def receipt(name,value):(base/name).write_text(json.dumps(value,indent=2))
def manifest():return json.loads((base/'manifest.json').read_text())
def pack():
 b=io.BytesIO()
 with tarfile.open(fileobj=b,mode='w') as archive:
  for n in manifest():archive.add(payload/n,arcname=n)
 return b.getvalue()

def render(use_preview):
 code="""from bkc_server import app
from services import bkc_db
from jinja2 import ChoiceLoader,FileSystemLoader
import json
app.login_manager.session_protection=None
PREVIEW
user=bkc_db.fetch_user_by_username('admin')
assert user, 'Existing admin identity required for isolated rendering'
with app.test_client() as c:
 with c.session_transaction() as s:s.update(_user_id=str(user['id']),_fresh=True,tenant_slug='default')
 result={}
 for path in ['/pipelines','/inventory','/resources','/settings/','/jobs','/integrations','/login']:
  r=c.get(path,follow_redirects=True);assert r.status_code==200, str((path,r.status_code))
  result[path]={'status':r.status_code,'html':r.get_data(as_text=True)}
 print(json.dumps(result))
""".replace('PREVIEW',"app.jinja_loader=ChoiceLoader([FileSystemLoader("+repr(preview+'/html_templates')+"),app.jinja_loader]);app.jinja_env.cache.clear()" if use_preview else '')
 result=json.loads(cmd(engine()+['python','-'],code.encode()))
 receipt('preview.json' if use_preview else 'rendered.json',result)
 return {p:v['status'] for p,v in result.items()}

def verify():
 wanted=manifest()
 archive=cmd(engine()+['tar','-cf','-','-C','/app',*wanted])
 with tarfile.open(fileobj=io.BytesIO(archive)) as t:
  actual={m.name:hashlib.sha256(t.extractfile(m).read()).hexdigest() for m in t if m.isfile()}
 assert actual==wanted,'Live presentation files differ from staged hashes'
 for name in ['static/main.css','static/js/theme-init.js','static/js/theme.js','static/beta/beta.css','static/beta/beta.js']:
  with urllib.request.urlopen(target['url']+'/'+name+'?v='+run,timeout=20) as r:data=r.read()
  assert hashlib.sha256(data).hexdigest()==wanted[name],'HTTP asset mismatch: '+name
 with urllib.request.urlopen(target['url']+'/login',timeout=20) as r:html=r.read().decode()
 assert 'js/theme-init.js' in html,'Live template not refreshed'
 result={'instance':target['name'],'url':target['url'],'files':wanted,'pages':render(False)}
 receipt('verified.json',result);return result

if phase=='prepare':
 payload.mkdir(exist_ok=True)
 with tarfile.open(base/'assets.tar') as t:
  for m in t:
   if not m.isfile():continue
   path=Path(m.name);assert not path.is_absolute() and '..' not in path.parts
   f=payload/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(t.extractfile(m).read())
 # Retain each deployment's graph behavior, changing only its theme hook.
 js=cmd(engine()+['cat','/app/static/beta/beta.js']).decode()
 js=re.sub(r'    // BKC_THEME_GRAPH_BEGIN\n.*?    // BKC_THEME_GRAPH_END\n','',js,flags=re.S)
 assert js.endswith('})();\n') or js.endswith('})();'),'Unsupported graph module wrapper'
 index=js.rindex('})();');js=js[:index]+(payload/'graph-hook.txt').read_text()+js[index:]
 (payload/'static/beta/beta.js').write_text(js)
 files={str(f.relative_to(payload)):hashlib.sha256(f.read_bytes()).hexdigest() for folder in ['static','html_templates'] for f in (payload/folder).rglob('*') if f.is_file()}
 receipt('manifest.json',files)
 backup_code="import io,tarfile,pathlib,sys; b=io.BytesIO(); t=tarfile.open(fileobj=b,mode='w'); [(t.add('/app/'+n,arcname=n)) for n in "+repr(list(files))+" if pathlib.Path('/app/'+n).is_file()]; t.close(); sys.stdout.buffer.write(b.getvalue())"
 (base/'before-files.tar').write_bytes(cmd(engine()+['python','-c',backup_code]))
 cmd(engine()+['sh','-c','mkdir -p '+preview+' && tar -xf - -C '+preview],pack())
 statuses=render(True);receipt('prepared.json',{'instance':target['name'],'files':files,'pages':statuses})
 print('Preview rendered seven routes; '+str(len(files))+' presentation files staged.')
elif phase=='apply':
 assert action=='apply'
 try:
  verify();receipt('applied.json',{'instance':target['name'],'unchanged':True});print('Presentation already matches; no rollout needed.');sys.exit(0)
 except Exception:pass
 if target['platform']=='swarm':
  before=json.loads(cmd(['docker','service','inspect',target['service']]))[0]
  receipt('service-before.json',before)
  spec=before['Spec']['TaskTemplate']['ContainerSpec'];paths={'/app/'+n for n in manifest()}
  update=['docker','service','update','--detach=false']
  for m in spec.get('Mounts',[]):
   if any(p==m['Target'] or p.startswith(m['Target']+'/') for p in paths):update+=['--mount-rm',m['Target']]
  for c in spec.get('Configs',[]):
   if c.get('File',{}).get('Name') in paths:update+=['--config-rm',c['ConfigID']]
  for name,digest in manifest().items():
   config='bkc-ui-'+target['name']+'-'+digest[:12]+'-'+Path(name).name
   exists=subprocess.run(['docker','config','inspect',config],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
   if not exists:cmd(['docker','config','create','--label','bkc.owner=bkc-theme-refresh',config,'-'],(payload/name).read_bytes())
   update+=['--config-add','source='+config+',target=/app/'+name+',mode=0444']
  update.append(target['service'])
  try:
   cmd(update,timeout=600)
   for _ in range(40):
    try:verify();break
    except Exception:time.sleep(2)
   else:verify()
  except Exception:
   cmd(['docker','service','rollback','--detach=false',target['service']],timeout=600);raise
 else:
  # Atomic file replacement on the existing retained code PVC. Workers are untouched.
  code="""import json,pathlib,shutil,os
root=pathlib.Path('/app');src=pathlib.Path(PREVIEW);backup=src/'before';backup.mkdir(exist_ok=True)
files=json.loads((src/'manifest.json').read_text());old={}
try:
 for name in files:
  dest=root/name;old[name]=dest.exists()
  if dest.exists():
   b=backup/name;b.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(dest,b)
 for name in files:
  dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True);pending=dest.with_name(dest.name+'.bkc-theme-new')
  shutil.copyfile(src/name,pending);pending.chmod(0o644);os.replace(pending,dest)
except Exception:
 for name,existed in old.items():
  if existed:shutil.copyfile(backup/name,root/name)
  elif (root/name).exists():(root/name).unlink()
 raise
""".replace('PREVIEW',repr(preview))
  cmd(engine()+['sh','-c','cat > '+preview+'/manifest.json'],json.dumps(manifest()).encode())
  cmd(engine()+['python','-'],code.encode());verify()
 receipt('applied.json',{'instance':target['name'],'run_id':run});print('Presentation files applied and HTTP hashes verified.')
elif phase=='verify':
 result=verify()
 # Keep private preview/receipts on the management host; remove container staging.
 cmd(engine()+['rm','-rf',preview]);print(json.dumps({'instance':result['instance'],'url':result['url'],'files_verified':len(result['files']),'routes':result['pages']}))
else:raise ValueError(phase)
