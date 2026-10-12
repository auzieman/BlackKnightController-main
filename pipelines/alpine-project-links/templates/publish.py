"""Publish approved companion links with retained backups and HTTP evidence."""
from pathlib import Path
import hashlib,json,re,shutil,sys,time,urllib.request
run_id=sys.argv[1]
assert re.fullmatch('[a-f0-9-]+',run_id)
addition='<section class="card" id="alpine-project-links"><h2>Source and companion projects</h2><ul><li><a href="https://github.com/auzieman/AlpinEifyd">AlpinEifyd</a> — Alpine-native Enlightenment workstation and installer sources.</li><li><a href="https://github.com/auzieman/E-Jamz">E-Jamz</a> — native EFL music player with rack-style EQ and playlists. <a href="https://github.com/auzieman/E-Jamz/releases/tag/v0.1.0">Working beta download</a>.</li><li><a href="https://github.com/auzieman/BlackKnight-E-Theme">BlackKnight E Theme</a> — theme tools and original wallpapers. <a href="https://github.com/auzieman/BlackKnight-E-Theme/releases/tag/v0.1.0">Wallpaper download</a>.</li></ul><p><a href="https://youtu.be/JF7gO9Wty5I">Watch the AlpinE’ifyd discussion and desktop walkthrough</a>.</p><p>AlpinEifyd is a source preview. See each project’s release notes for validation and licensing.</p></section>\n'
paths=[Path('/srv/auzix/site/index.html'),Path('/srv/auzix/site/alpine/index.html')]
prepared=[]
for path in paths:
 before=path.read_text()
 assert before.count('</main>')==1,str(path)+': marker mismatch'
 assert 'https://youtu.be/JF7gO9Wty5I' in before,str(path)+': existing video missing'
 after=re.sub(r'<section class="card" id="alpine-project-links">.*?</section>\n?',addition,before,flags=re.S) if 'id="alpine-project-links"' in before else before.replace('</main>',addition+'</main>',1)
 prepared.append((path,before,after))
backup=Path('/srv/archive/backups/alpine-project-links-'+run_id)
backup.mkdir(mode=0o700,parents=True,exist_ok=False)
manifest={}
for path,before,after in prepared:
 saved=backup/str(path).lstrip('/')
 saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,saved)
 manifest[str(path)]={'before':hashlib.sha256(before.encode()).hexdigest(),'after':hashlib.sha256(after.encode()).hexdigest()}
(backup/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('BACKUP:',backup,flush=True)
for path,before,after in prepared:
 if before!=after:
  temp=path.with_name(path.name+'.links-tmp');temp.write_text(after);shutil.copymode(path,temp);temp.replace(path)
links=['https://github.com/auzieman/'+p for p in ('AlpinEifyd','E-Jamz','BlackKnight-E-Theme')]+['https://youtu.be/JF7gO9Wty5I']
for url in ('https://auzix.auzietek.com/','https://auzix.auzietek.com/alpine/'):
 with urllib.request.urlopen(url+'?links='+run_id,timeout=30) as response:
  body=response.read().decode();assert response.status==200 and all(link in body for link in links),url
  print('VERIFIED HTTP 200:',url,flush=True)
print('COMPLETE: companion project links; existing video, downloads and feeds retained.',flush=True)
