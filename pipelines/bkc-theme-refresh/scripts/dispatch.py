#!/usr/bin/env python3
import io,json,os,re,shlex,subprocess,sys,tarfile
from pathlib import Path
root=Path(__file__).resolve().parents[1];cfg=json.loads((root/'defaults.json').read_text())
run=os.environ['BKC_RUN_ID'];assert re.fullmatch('[a-f0-9-]+',run)
phase=sys.argv[1];assert phase in ('prepare','apply','verify')
action=os.environ.get('BKC_INPUT_ACTION','apply');assert action in ('preview','apply','verify')
selected=os.environ.get('BKC_INPUT_TARGET','all');assert selected=='all' or selected in cfg['targets']
if (action=='preview' and phase!='prepare') or (action=='verify' and phase=='apply'):print('Skip '+phase);sys.exit(0)
base='/var/tmp/bkc-theme/'+run
key=os.environ.get('LAB_SSH_IDENTITY','/app/keys/bkc_id_rsa')
common=['ssh','-i',key,'-o','BatchMode=yes','-o','ConnectTimeout=10','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=/tmp/bkc-theme-known_hosts','-o','ControlMaster=auto','-o','ControlPersist=60','-o','ControlPath=/tmp/bkc-theme-%C']
for name,target in cfg['targets'].items():
 if selected!='all' and name!=selected:continue
 ssh=common[:]
 if name=='primary':ssh+=['-o','ProxyCommand='+shlex.join(common[:13]+['-W','%h:%p','root@192.168.1.10'])]
 ssh+=[target['user']+'@'+target['host']]
 def remote(cmd,data=None):
  r=subprocess.run(ssh+[cmd],input=data,capture_output=True,timeout=900)
  if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-2500:]+'\n'+r.stdout.decode(errors='replace')[-1200:])
  return r.stdout
 def deliver(filename,data,mode='0600'):
  remote('install -d -m 0700 '+base+' && cat > '+base+'/'+filename+'.new && chmod '+mode+' '+base+'/'+filename+'.new && mv '+base+'/'+filename+'.new '+base+'/'+filename,data)
 deliver('theme.py',(root/'scripts/theme.py').read_bytes(),'0755')
 deliver('target.json',json.dumps(dict(target,name=name,run_id=run)).encode())
 if phase=='prepare':
  buf=io.BytesIO()
  with tarfile.open(fileobj=buf,mode='w') as archive:
   for p in (root/'assets').rglob('*'):
    if p.is_file():archive.add(p,arcname=str(p.relative_to(root/'assets')))
  deliver('assets.tar',buf.getvalue())
 print(name+': '+remote(shlex.join(['env','BKC_THEME_ACTION='+action,base+'/theme.py',phase])).decode(),flush=True)
