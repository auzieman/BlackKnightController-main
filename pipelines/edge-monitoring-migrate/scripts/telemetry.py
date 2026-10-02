"""Collector enrollment helpers; executed within the BKC dispatch context."""
# Called with dispatch globals so all remote writes use its bounded, staged transport.
def enroll(root,cfg,base,run,ssh,remote,deliver):
 import json,shlex,subprocess,hashlib
 from jinja2 import Environment,StrictUndefined
 env=Environment(undefined=StrictUndefined)
 def render(template_name,**kw):return env.from_string((root/'templates'/template_name).read_text()).render(**kw)
 stage_plugins(cfg,remote,deliver)
 tc=cfg['telegraf'];binary='/opt/bkc/telegraf/'+tc['version']+'/telegraf'
 for h in tc['hosts']:
  host=h['address']
  assert remote(host,'hostname').decode().strip()==h['hostname'],'Unexpected host identity: '+host
  check=remote(host,'test -f '+binary+' && sha256sum '+binary+' || true').decode()
  if not check.startswith(tc['sha256']+' '):
   assert remote('192.168.1.10','sha256sum /usr/bin/telegraf').decode().startswith(tc['sha256']+' ')
   remote(host,'install -d -m 0755 '+binary.rsplit('/',1)[0])
   print('Stream verified Telegraf '+tc['version']+' to '+h['hostname'],flush=True)
   src=subprocess.Popen(ssh+['root@192.168.1.10','gzip -1 -c /usr/bin/telegraf'],stdout=subprocess.PIPE)
   try:
    dest=subprocess.run(ssh+['root@'+host,'gzip -d > '+binary+'.new && echo '+shlex.quote(tc['sha256']+'  '+binary+'.new')+' | sha256sum -c - && chmod 0755 '+binary+'.new && mv '+binary+'.new '+binary],stdin=src.stdout,timeout=300,capture_output=True)
    src.stdout.close();assert src.wait(timeout=30)==0 and dest.returncode==0,'Binary delivery failed'
   finally:
    if src.poll() is None:src.kill();src.wait()
  deliver(host,'telegraf.conf',render('telegraf.conf.j2',**h),'0644')
  p=deliver(host,'install-telegraf.sh',render('install-telegraf.sh.j2',**h,version=tc['version'],base=base),'0755')
  remote(host,p)
  if remote(host,'systemctl is-active firewalld || true').strip()==b'active':
   zone=remote(host,'firewall-cmd --get-default-zone').decode().strip()
   for source in (['10.20.0.10'] if host.startswith('10.') else cfg['nodes']):
    rule='rule family=ipv4 source address='+source+'/32 port port=9273 protocol=tcp accept'
    for perm in ['', '--permanent ']:remote(host,'firewall-cmd --zone='+shlex.quote(zone)+' '+perm+'--add-rich-rule='+shlex.quote(rule))
  deliver(host,'telegraf-installed.json',json.dumps(dict(h,version=tc['version'],sha256=tc['sha256'],run_id=run)))
  remote(host,'rm -f '+base+'/install-telegraf.sh '+base+'/telegraf.conf')
 for name,port,target in [('rx',19095,'10.20.0.241:30964'),('factory',19096,'10.20.0.130:9273'),('openstack',19097,'10.20.0.240:9273')]:
  unit='bkc-metrics-'+name+'.service'
  p=deliver('192.168.1.10',unit,render('metrics-relay.service.j2',name=name,port=port,target=target),'0644')
  remote('192.168.1.10','install -m 0644 '+p+' /etc/systemd/system/'+unit+' && systemctl daemon-reload && systemctl enable --now '+unit)
  for source in cfg['nodes']:
   rule='rule family=ipv4 source address='+source+'/32 port port='+str(port)+' protocol=tcp accept'
   for perm in ['', '--permanent ']:remote('192.168.1.10','firewall-cmd --zone=FedoraServer '+perm+'--add-rich-rule='+shlex.quote(rule))
 print('Five Telegraf hosts enrolled; scoped private metrics relays active.',flush=True)

def stage_plugins(cfg,remote,deliver):
 import shlex,hashlib
 # Cache trusted plugin archives on the retained PVC; pod startup needs no internet.
 cache='/srv/bkc-pv/grafana/bkc-plugin-cache'
 remote(cfg['control'],'install -d -m 0755 '+cache)
 for name,version in cfg['grafana_plugins'].items():
  dest=cache+'/'+name+'-'+version+'.tar';digest=cfg['grafana_plugin_archives'][name]
  present=remote(cfg['control'],'test -f '+dest+' && sha256sum '+dest+' || true').decode()
  if not present.startswith(digest+' '):
   archive=remote(cfg['edge'],'tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -C /mnt/swarm/shared/monitoring/grafana/plugins -cf - '+shlex.quote(name))
   assert hashlib.sha256(archive).hexdigest()==digest,'Plugin artifact checksum mismatch: '+name
   staged=deliver(cfg['control'],name+'.tar',archive,'0644')
   remote(cfg['control'],'install -m 0644 '+staged+' '+dest+' && rm -f '+staged)
