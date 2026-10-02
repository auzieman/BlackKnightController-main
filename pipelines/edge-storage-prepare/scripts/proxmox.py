#!/usr/bin/env python3
"""Guard VM identities and slots before allocating only new, serial-tagged disks."""
import json, os, subprocess, sys
from pathlib import Path
base=Path(__file__).resolve().parent
cfg=json.loads((base/'defaults.json').read_text())
phase=sys.argv[1]
def run(*args):
 return subprocess.check_output(args,text=True).strip()
assert run('hostname')=='pve'
configs={}
remaining=0
for node in cfg['nodes']:
 vm=node['vmid']; raw=run('qm','config',str(vm)); conf=dict(line.split(': ',1) for line in raw.splitlines() if ': ' in line)
 assert conf['name']==node['vm_name'] and ('uuid='+node['uuid']) in conf['smbios1'], f'VM identity mismatch: {vm}'
 disk=conf.get(node['slot'])
 if disk:
  assert disk.startswith(cfg['pool']+':') and ('serial='+node['serial']) in disk and ('size='+str(node['size_gib'])+'G') in disk, f'Occupied/mismatched slot: {vm}/{node["slot"]}'
 else:remaining+=node['size_gib']
 configs[str(vm)]=conf
pool=next(p for p in json.loads(run('pvesh','get','/nodes/pve/storage','--output-format','json')) if p['storage']==cfg['pool'])
assert pool['avail']/2**30-remaining>=cfg['minimum_free_gib_after_allocation'], 'Insufficient physical headroom'
(base/(phase+'-before.json')).write_text(json.dumps({'configs':configs,'pool':pool,'remaining_gib':remaining},indent=2))
if phase=='allocate':
 pub=(base/'automation.pub').read_text().strip()
 assert pub.startswith('ssh-rsa ') and '\n' not in pub
 for node in cfg['nodes']:
  if node['slot'] not in configs[str(node['vmid'])]:
   print(run('qm','set',str(node['vmid']),'--'+node['slot'],f'{cfg["pool"]}:{node["size_gib"]},serial={node["serial"]},discard=on,iothread=1'),flush=True)
 # Existing guest agent is the authenticated bootstrap path for these three VMs.
 import shlex
 for node in cfg['nodes']:
  if node['role']!='local':continue
  cmd='test "$(hostname)" = '+shlex.quote(node['hostname'])+' && install -d -m 0700 /root/.ssh && touch /root/.ssh/authorized_keys && chmod 0600 /root/.ssh/authorized_keys && (grep -qxF '+shlex.quote(pub)+' /root/.ssh/authorized_keys || printf "%s\\n" '+shlex.quote(pub)+' >> /root/.ssh/authorized_keys)'
  result=json.loads(run('qm','guest','exec',str(node['vmid']),'--','/bin/sh','-c',cmd))
  assert result.get('exited') and result.get('exitcode')==0, f'Guest enrollment failed: {node["vmid"]}'
print(json.dumps({'phase':phase,'pool_available_gib':round(pool['avail']/2**30,1),'new_allocation_gib':remaining}))
