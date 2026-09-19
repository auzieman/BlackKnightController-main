#!/usr/bin/env python3
import os,re,shlex,subprocess,sys
from pathlib import Path
from jinja2 import Environment,StrictUndefined
root=Path(__file__).resolve().parents[1];run=os.environ['BKC_RUN_ID'];assert re.fullmatch('[a-f0-9-]+',run)
phase=sys.argv[1];assert phase in ('prepare','apply','verify')
base='/var/lib/bkc/edge-catalog/runs/'+run
ssh=['ssh','-i',os.environ.get('LAB_SSH_IDENTITY','/app/keys/bkc_id_rsa'),'-o','BatchMode=yes','-o','ConnectTimeout=10','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=/tmp/bkc-edge-storage-known_hosts','root@192.168.1.15']
def remote(cmd,data=None):
 r=subprocess.run(ssh+[cmd],input=data,capture_output=True,timeout=300)
 if r.returncode:raise RuntimeError(r.stderr.decode(errors='replace')[-1600:])
 return r.stdout
for name,data,mode in [('index.html',Environment(undefined=StrictUndefined).from_string((root/'templates/index.html.j2').read_text()).render().encode(),'0644'),('publish.py',(root/'scripts/publish.py').read_bytes(),'0755')]:
 remote('install -d -m 0700 '+base+' && cat > '+base+'/'+name+'.new && chmod '+mode+' '+base+'/'+name+'.new && mv '+base+'/'+name+'.new '+base+'/'+name,data)
print(remote(shlex.join(['env','BKC_RUN_ID='+run,base+'/publish.py',phase])).decode())
if phase=='verify':remote('rm -f '+base+'/publish.py')
