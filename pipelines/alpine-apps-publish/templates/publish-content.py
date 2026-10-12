"""Back up only selected pages/posts/assets and import exactly three articles."""
from pathlib import Path
import hashlib,json,re,shutil,sys,tarfile,time,urllib.request
run,stage=sys.argv[1:3];assert re.fullmatch('[a-f0-9-]+',run)
content=Path('/svc/micro-blog/content');backup=Path('/srv/archive/backups/alpine-app-content-'+run);backup.mkdir(mode=0o700,parents=True,exist_ok=False)
prepared=[]
with tarfile.open(Path(stage)/'payload.tgz') as archive:
 for member in archive.getmembers():
  if member.name.startswith('content/') and member.isfile():
   relative=Path(member.name).relative_to('content');assert '..' not in relative.parts
   assert relative.parts[0] in ('assets','posts')
   prepared.append((content/relative,archive.extractfile(member).read()))
 snippet=archive.extractfile('related.md').read().decode()
for name in ('auzietek-imitated-intelligence-smart-macro.md','linux-users-llm-off-mainstream-layouts.md'):
 path=content/'posts/public-lanes'/name;before=path.read_text()
 if '## Native desktop companion releases' not in before:after=before+snippet
 else:after=re.sub(r'\n## Native desktop companion releases\n.*?(?=\n## |\Z)',snippet,before,flags=re.S)
 prepared.append((path,after.encode()))
card='<section class="card" id="alpine-apk-apps"><h2>Native companion APKs</h2><p><a href="/alpine/repo/apps/v3.24/">Signed E-Jamz and BlackKnight wallpaper packages</a> for AlpinE 3.24. This companion feed uses an additional public signing key; follow the <a href="https://github.com/auzieman/AlpinEifyd/blob/main/docs/companion-apks.md">installation and key verification instructions</a>.</p><p><a href="https://beta.auzietek.com/post/alpine-native-companion-apps-e-jamz-blackknight?lane=auzietek">Read the release article</a>.</p></section>\n'
for path in (Path('/srv/auzix/site/index.html'),Path('/srv/auzix/site/alpine/index.html')):
 before=path.read_text();assert before.count('</main>')==1
 after=re.sub(r'<section class="card" id="alpine-apk-apps">.*?</section>\n?',card,before,flags=re.S) if 'id="alpine-apk-apps"' in before else before.replace('</main>',card+'</main>',1)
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
for title in ('AlpinE’s native companion apps — E-Jamz and BlackKnight wallpapers','Imitated Intelligence — LLMs as a giant smart macro','When the map is not FHS — LLMs, common patterns, and the bush problem'):
 payload={'root_path':'/content','content_subdir':'posts/public-lanes','sync_mode':'update','status':'published','admin_email':admin,'keyword_filter':title}
 req=urllib.request.Request('http://127.0.0.1:18080/admin/bootstrap/filesystem-sync',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=30) as response:result=json.load(response);print('ARTICLE SYNC:',json.dumps(result),flush=True)
checks=[('https://auzix.auzietek.com/','/alpine/repo/apps/v3.24/'),('https://auzix.auzietek.com/alpine/','/alpine/repo/apps/v3.24/'),('https://beta.auzietek.com/post/alpine-native-companion-apps-e-jamz-blackknight?lane=auzietek','blackknight-wallpapers'),('https://beta.auzietek.com/post/imitated-intelligence-llms-as-smart-macros?lane=auzietek','alpine-native-companion-apps-e-jamz-blackknight'),('https://linux-users.auzietek.com/post/when-the-map-is-not-fhs-llms-custom-layouts','alpine-native-companion-apps-e-jamz-blackknight')]
for url,proof in checks:
 for attempt in range(20):
  with urllib.request.urlopen(url,timeout=20) as response:
   body=response.read().decode()
   if proof in body and response.status==200:print('VERIFIED HTTP 200:',url,flush=True);break
  time.sleep(2)
 else:raise RuntimeError('Public proof missing: '+url)
print('COMPLETE: companion release article, two related article updates and homepage installation links; no runtime rebuild or image changes.',flush=True)
