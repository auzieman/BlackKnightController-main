"""Publish only a new signed companion feed; keep the base feed unchanged."""
from pathlib import Path
import hashlib,json,re,shutil,sys,tarfile,urllib.request,html
run,stage=sys.argv[1:3];assert re.fullmatch('[a-f0-9-]+',run)
base=Path('/srv/auzix/site/alpine/repo/apps');base.mkdir(parents=True,exist_ok=True)
snapshot=base/'releases'/run;snapshot.parent.mkdir(exist_ok=True)
assert not snapshot.exists()
staging=snapshot.with_name(run+'.staging');staging.mkdir(mode=0o755)
with tarfile.open(Path(stage)/'payload.tgz') as archive:
 for member in archive.getmembers():
  if not member.name.startswith('repository/'):continue
  assert member.isfile() or member.isdir()
  relative=Path(member.name).relative_to('repository');assert '..' not in relative.parts
  target=staging/relative
  if member.isdir():target.mkdir(mode=0o755,parents=True,exist_ok=True)
  else:
   target.parent.mkdir(mode=0o755,parents=True,exist_ok=True);target.write_bytes(archive.extractfile(member).read());target.chmod(0o644)
manifest=json.loads((staging/'manifest.json').read_text())
for name,sha in manifest['files'].items():assert hashlib.sha256((staging/name).read_bytes()).hexdigest()==sha,name
assert (staging/'x86_64/APKINDEX.tar.gz').is_file()
assert len(list((staging/'x86_64').glob('*.apk')))==4
key=manifest['signing_key'];assert re.fullmatch(r'[a-zA-Z0-9_.-]+\.rsa.pub',key)
body='<h1>AlpinE companion applications · Alpine 3.24 x86_64</h1><p>Enaptic package manager, E-control workstation settings, E-Jamz player and BlackKnight wallpapers. Add alongside the existing AlpinE and matching Alpine main/community repositories.</p>'
body+='<p><a href="'+key+'">Public signing key</a> · SHA256 <code>'+manifest['files'][key]+'</code></p><ul>'
for package in sorted((staging/'x86_64').glob('*.apk')):body+='<li><a href="x86_64/'+package.name+'">'+package.name+'</a></li>'
body+='</ul><p><a href="https://github.com/auzieman/AlpinEifyd/blob/main/docs/companion-apks.md">Installation, sources and validation notes</a> · <a href="https://auzietek.com/post/alpine-workstation-tools-enaptic-e-control">Release article</a></p>'
(staging/'index.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>AlpinE companion APKs</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{max-width:900px;margin:3rem auto;padding:1rem;background:#101923;color:#e6edf3;font:17px/1.6 system-ui}a{color:#72dce9}code{overflow-wrap:anywhere}</style>'+body+'</html>\n')
(staging/'index.html').chmod(0o644)
current=base/'v3.24';assert not current.exists() or current.is_symlink()
previous=str(current.readlink()) if current.is_symlink() else None
(staging/'promotion.json').write_text(json.dumps({'run':run,'previous':previous,'build_run':manifest['build_run']},indent=2)+'\n')
staging.rename(snapshot)
temporary=base/('.v3.24-'+run);temporary.symlink_to('releases/'+run);temporary.replace(current)
try:
 for name,sha in manifest['files'].items():
  with urllib.request.urlopen('https://auzix.auzietek.com/alpine/repo/apps/v3.24/'+name+'?run='+run,timeout=30) as response:
   assert response.status==200 and hashlib.sha256(response.read()).hexdigest()==sha,name
   print('VERIFIED HTTPS SHA256:',name,flush=True)
except Exception:
 if previous is None:current.unlink()
 else:
  restore=base/('.rollback-'+run);restore.symlink_to(previous);restore.replace(current)
 raise
print('COMPLETE: companion repository '+str(snapshot)+'; preceding snapshot '+str(previous)+'; base feed unchanged.',flush=True)
