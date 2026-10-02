"""Run on edge; offline volume backup before database migration."""
import json,subprocess,time,tarfile,hashlib,os
from pathlib import Path
os.umask(0o077)
base=Path('/var/lib/bkc/portainer/upgrade-20261002');base.mkdir(parents=True,exist_ok=True)
def docker(*a):return subprocess.check_output(['docker',*a],text=True)
name='portainer_portainer'
spec=json.loads(docker('service','inspect',name))[0]
assert spec['Spec']['TaskTemplate']['ContainerSpec']['Image'].startswith('portainer/portainer-ce:2.27.9@')
(base/'service-before.json').write_text(json.dumps(spec,indent=2))
compose=Path('/srv/stacks/portainer/docker-compose.yml');(base/'compose-before.yml').write_bytes(compose.read_bytes())
volume=json.loads(docker('volume','inspect','portainer_portainer_data'))[0]['Mountpoint']
image='portainer/portainer-ce:2.45.1@sha256:4d616db18cfeb5dd41a69c0958bc825c84483ea9cde1106eb82a5d26f3bd8b0e'
print(docker('service','scale',name+'=0'),flush=True)
try:
 for _ in range(60):
  if not docker('ps','-q','--filter','label=com.docker.swarm.service.name='+name).strip():break
  time.sleep(1)
 else:raise RuntimeError('Portainer did not stop')
 backup=base/'data-before.tar.gz'
 assert not backup.exists()
 with tarfile.open(backup,'w:gz') as t:t.add(volume,arcname='data')
 with tarfile.open(backup) as t:assert any(m.name=='data/portainer.db' for m in t.getmembers())
 (base/'backup.sha256').write_text(hashlib.file_digest(backup.open('rb'),'sha256').hexdigest()+'  data-before.tar.gz\n')
 print('Stopped-data backup verified',flush=True)
 print(docker('service','update','--image',image,'--replicas','1','--detach=true',name),flush=True)
 compose.write_text(compose.read_text().replace('portainer/portainer-ce:2.27.9',image))
except Exception:
 # Before migration starts the original service can safely resume.
 if json.loads(docker('service','inspect',name))[0]['Spec']['TaskTemplate']['ContainerSpec']['Image']==spec['Spec']['TaskTemplate']['ContainerSpec']['Image']:
  docker('service','scale',name+'=1')
 raise
print('Upgrade requested. If migration fails, stop service and restore data backup before downgrading.')
