#!/usr/bin/env python3
"""Render, stage and execute the project API payload through the factory."""
import json, os, re, shlex, subprocess, sys
from pathlib import Path
from jinja2 import Environment, StrictUndefined

root=Path(__file__).resolve().parents[1]
run=os.environ['BKC_RUN_ID']
assert re.fullmatch(r'[a-f0-9-]+',run)
phase=sys.argv[1]
assert phase in ('prepare','apply','verify')
action=os.environ.get('BKC_INPUT_ACTION','apply')
assert action in ('apply','verify')
if action=='verify' and phase=='apply':
 print('skip apply; verification-only run');sys.exit(0)
base='/var/lib/bkc/okd/project-zones/runs/'+run
ssh=['ssh','-i',os.environ.get('LAB_SSH_IDENTITY','/app/keys/bkc_id_rsa'),'-o','BatchMode=yes','-o','ConnectTimeout=10','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=/tmp/bkc-okd-edge-known_hosts','root@10.20.0.130']
def remote(command,data=None):
 subprocess.run(ssh+[command],input=data,text=True,check=True,timeout=240)
remote('install -d -m 0700 '+base)
def deliver(name,data,mode):
 path=base+'/'+name
 remote('sh -c '+shlex.quote(f'umask 077; cat > {path}.new && chmod {mode} {path}.new && mv {path}.new {path}'),data)
 return path
template=Environment(undefined=StrictUndefined).from_string((root/'templates/project.json.j2').read_text())
zones=json.loads((root/'zones.json').read_text())
items=[]
for zone in zones:items.extend(json.loads(template.render(zone=zone))['items'])
manifest=deliver('projects.json',json.dumps({'apiVersion':'v1','kind':'List','items':items}), '0600')
payload=deliver('project-zones.py',(root/'scripts/project-zones.py').read_text(),'0755')
remote('env '+shlex.join(['BKC_RUN_ID='+run,'BKC_ZONE_MANIFEST='+manifest])+ ' '+payload+' '+phase)
