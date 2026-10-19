"""Back up only selected pages/posts/assets and import one workstation article."""
from pathlib import Path
import hashlib,json,re,shutil,sys,tarfile,time,urllib.request,subprocess
run,stage=sys.argv[1:3];assert re.fullmatch('[a-f0-9-]+',run)
content=Path('/svc/micro-blog/content');backup=Path('/srv/archive/backups/alpine-app-content-'+run);backup.mkdir(mode=0o700,parents=True,exist_ok=False)
prepared=[]
with tarfile.open(Path(stage)/'payload.tgz') as archive:
 for member in archive.getmembers():
  if member.name.startswith('content/') and member.isfile():
   relative=Path(member.name).relative_to('content');assert '..' not in relative.parts
   assert relative.parts[0] in ('assets','posts')
   prepared.append((content/relative,archive.extractfile(member).read()))
card='<section class="card" id="alpine-apk-apps"><h2>AlpinE workstation tools</h2><p>E-Jamz music, Enaptic packages, E-control settings and BlackKnight wallpapers now have signed Alpine APKs.</p><p><a href="https://auzietek.com/post/alpine-workstation-tools-enaptic-e-control">Meet the native desktop applications</a> · <a href="/alpine/repo/apps/v3.24/">Packages</a> · <a href="https://github.com/auzieman/AlpinEifyd/blob/main/docs/companion-apks.md">Installation and signing-key instructions</a></p></section>\n'
for path in (Path('/srv/auzix/site/index.html'),Path('/srv/auzix/site/alpine/index.html')):
 before=path.read_text();assert before.count('</main>')==1
 after=re.sub(r'<section class="card" id="alpine-apk-apps">.*?</section>\n?',card,before,flags=re.S) if 'id="alpine-apk-apps"' in before else before.replace('</main>',card+'</main>',1)
 prepared.append((path,after.encode()))
block='<!-- ALPINE_WORKSTATION_BEGIN -->\n## AlpinE workstation tools\n\nE-Jamz, Enaptic and E-control bring native music, package management and workstation settings to AlpinE, alongside BlackKnight wallpapers. [Read the release article](https://auzietek.com/post/alpine-workstation-tools-enaptic-e-control), [browse the signed APKs](https://auzix.auzietek.com/alpine/repo/apps/v3.24/) or [explore the source](https://github.com/auzieman/AlpinEifyd).\n<!-- ALPINE_WORKSTATION_END -->\n'
for name in ('welcome.md','articles.md'):
 path=content/'site/pages'/name;before=path.read_text()
 if '<!-- ALPINE_WORKSTATION_BEGIN -->' in before:after=re.sub(r'<!-- ALPINE_WORKSTATION_BEGIN -->.*?<!-- ALPINE_WORKSTATION_END -->\n?',block,before,flags=re.S)
 else:
  marker=before.find('\n## ');assert marker>0;after=before[:marker]+'\n'+block+before[marker:]
 prepared.append((path,after.encode()))
manifest={}
for path,data in prepared:
 exists=path.is_file();manifest[str(path)]={'before':hashlib.sha256(path.read_bytes()).hexdigest() if exists else None,'after':hashlib.sha256(data).hexdigest()}
 if exists:
  saved=backup/str(path).lstrip('/');saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,saved)
(backup/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('BACKUP:',backup,flush=True)
for path,data in prepared:
 path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_name(path.name+'.apps-tmp');temp.write_bytes(data);temp.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644);temp.replace(path)
admin=next(line.split('=',1)[1].strip().strip('\"\'') for line in Path('/svc/micro-blog/.env').read_text().splitlines() if line.startswith('ADMIN_EMAIL='))
for title in ('AlpinE gets its everyday tools: E-Jamz, Enaptic and E-control',):
 payload={'root_path':'/content','content_subdir':'posts/public-lanes','sync_mode':'update','status':'published','admin_email':admin,'keyword_filter':title}
 req=urllib.request.Request('http://127.0.0.1:18080/admin/bootstrap/filesystem-sync',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=30) as response:result=json.load(response);print('ARTICLE SYNC:',json.dumps(result),flush=True)
# The Flask UI reads filesystem page overrides once, during startup.
subprocess.run(['docker','restart','--time','10','micro-blog-blog-ui-1'],check=True,timeout=45)
checks=[(url,'alpine-workstation-tools-enaptic-e-control') for url in ('https://auzix.auzietek.com/','https://auzix.auzietek.com/alpine/','https://auzietek.com/','https://auzietek.com/articles')]+[('https://auzietek.com/post/alpine-workstation-tools-enaptic-e-control','e-control')]

for url,proof in checks:
 for attempt in range(20):
  try:
   with urllib.request.urlopen(url,timeout=20) as response:
    body=response.read().decode()
    if proof in body and response.status==200:print('VERIFIED HTTP 200:',url,flush=True);break
  except (OSError,urllib.error.URLError):pass
  time.sleep(2)
 else:raise RuntimeError('Public proof missing: '+url)
print('COMPLETE: workstation release article and both websites updated; no runtime rebuild or image changes.',flush=True)
