"""Run inside edge worker; privately transfer user-approved BKC runtime to OKD."""
import os,sqlite3,tarfile,tempfile,subprocess,json
from pathlib import Path
ssh=['ssh','-i','/app/keys/bkc_id_rsa','-o','BatchMode=yes','core@10.20.0.241']
with tempfile.TemporaryDirectory(prefix='bkc-okd-seed-') as td:
 p=Path(td);db=sqlite3.connect('file:/app/dictionaries/bkc.db?mode=ro',uri=True);dst=sqlite3.connect(p/'bkc.db');db.backup(dst);dst.close();db.close()
 with tarfile.open(p/'runtime.tgz','w:gz') as t:
  for n in ['dictionaries','file_templates','keys','runtime/pipelines']:
   def filt(i):
    if i.name in ['dictionaries/bkc.db','dictionaries/bkc.db-wal','dictionaries/bkc.db-shm'] or '__pycache__' in i.name.split('/'):return None
    return i
   if Path('/app',n).exists():t.add('/app/'+n,arcname=n,filter=filt)
  t.add(p/'bkc.db',arcname='dictionaries/bkc.db')
 subprocess.run(ssh+['sudo install -d -m 0700 /var/lib/bkc/r730-recovery'],check=True)
 with (p/'runtime.tgz').open('rb') as f:subprocess.run(ssh+['sudo sh -c "umask 077; cat > /var/lib/bkc/r730-recovery/bkc-runtime.tgz"'],stdin=f,check=True)
 env={k:os.environ[k] for k in ['BKC_SECRET_KEY','BKC_MASTER_SECRET'] if os.environ.get(k)}
 assert env,'No configured runtime secrets'
 subprocess.run(ssh+['sudo sh -c "umask 077; cat > /var/lib/bkc/r730-recovery/bkc-env.json"'],input=json.dumps(env).encode(),check=True)
print('Private runtime transferred directly to OKD; SQLite online backup included.')
