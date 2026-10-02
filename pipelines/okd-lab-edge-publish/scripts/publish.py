#!/usr/bin/env python3
"""BKC worker orchestration; payloads are staged before remote execution."""
import base64
import ipaddress
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from jinja2 import Template

ROOT = Path(__file__).resolve().parents[1]
RUN = os.environ['BKC_RUN_ID']
assert re.fullmatch(r'[a-zA-Z0-9-]+', RUN)
REMOTE = '/var/lib/bkc/okd-edge-runs/' + RUN
KEY = os.environ.get('LAB_SSH_IDENTITY', '/app/keys/bkc_id_rsa')
EDGE = os.environ.get('LAB_EDGE', 'root@192.168.1.15')
IPFIRE = os.environ.get('LAB_IPFIRE', 'root@10.20.0.254')
NS1 = os.environ.get('LAB_NS1', 'root@192.168.1.10')
FACTORY = os.environ.get('LAB_OKD_BUILD', 'root@10.20.0.130')
CONSOLE = 'sft-console.lab.auzietek.com'
OAUTH = 'sft-oauth.lab.auzietek.com'
SERVICE = os.environ.get('BKC_OKD_SERVICE_IP', '192.168.2.241')
GATEWAY = os.environ.get('BKC_OKD_SERVICE_GATEWAY', '192.168.2.254')
EDGE_IP = os.environ.get('BKC_EDGE_IP', '192.168.1.15')
PORT = int(os.environ.get('BKC_OKD_PUBLISH_PORT', '10443'))
for value in (SERVICE, GATEWAY, EDGE_IP): ipaddress.IPv4Address(value)
assert 1024 <= PORT <= 65535
SSH = ['ssh', '-i', KEY, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', '-o', 'StrictHostKeyChecking=accept-new', '-o', 'UserKnownHostsFile=/tmp/bkc-okd-edge-known_hosts']

def remote(host, command, data=None, timeout=120):
    result = subprocess.run(SSH + [host, command], input=data, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        # Commands and stdin may contain a TLS key. Never include them in errors.
        raise RuntimeError(f'{host}: exit {result.returncode}: {result.stderr[-1500:]} {result.stdout[-1500:]}')
    return result.stdout

def stage(host, name, data, mode='0755'):
    path = REMOTE + '/' + name
    remote(host, f'install -d -m 0700 {shlex.quote(REMOTE)}; umask 077; cat > {shlex.quote(path)}.new && chmod {mode} {shlex.quote(path)}.new && mv {shlex.quote(path)}.new {shlex.quote(path)}', data)
    return path

def python(host, code):
    path = stage(host, 'step-' + sys.argv[1] + '.py', '#!/usr/bin/env python3\n' + code)
    return remote(host, path, timeout=600)

def oc(args, data=None, timeout=120):
    return remote(FACTORY, 'KUBECONFIG=/var/lib/bkc/okd/cluster/auth/kubeconfig /var/lib/bkc/okd/bin/oc ' + shlex.join(args), data, timeout)

def red_ip():
    data = json.loads(remote(IPFIRE, 'ip -j -4 addr show dev red0'))
    addresses = [a['local'] for i in data for a in i['addr_info'] if a['scope']=='global']
    if len(addresses) != 1: raise RuntimeError('Expected one IPFire RED IPv4 address')
    return str(ipaddress.IPv4Address(addresses[0]))

def nginx_container():
    values = remote(EDGE, "docker ps --filter label=com.docker.swarm.service.name=lab-edge_nginx --format '{{.ID}}'").split()
    if len(values)!=1: raise RuntimeError('Expected one running edge nginx task')
    return values[0]

def route():
    # Check the server's ingress first, before persisting the forwarding rules.
    remote(NS1, f'curl -k -sS --connect-timeout 5 --max-time 15 -o /dev/null https://{SERVICE}:443')
    script = stage(IPFIRE, 'ipfire-forward.sh', (ROOT/'scripts/ipfire-forward.sh').read_text())
    env = '\n'.join(f'{k}={shlex.quote(str(v))}' for k,v in {'SERVICE_IP':SERVICE,'SERVICE_GATEWAY':GATEWAY,'EDGE_IP':EDGE_IP,'PUBLISH_PORT':PORT}.items())+'\n'
    env_path = stage(IPFIRE, 'forward.env', env, '0600')
    print(python(IPFIRE, f'''
from pathlib import Path
import shutil, subprocess
hook=Path('/etc/sysconfig/firewall.local')
text=hook.read_text()
start='        /etc/sysconfig/bkc-okd-forward.sh start # BKC OKD EDGE\\n'
stop='        /etc/sysconfig/bkc-okd-forward.sh stop # BKC OKD EDGE\\n'
if '# BKC OKD EDGE' not in text:
    if text.count('  start)')!=1 or text.count('  stop)')!=1: raise SystemExit('Unexpected firewall.local layout')
    text=text.replace('  start)\\n','  start)\\n'+start).replace('  stop)\\n','  stop)\\n'+stop)
    shutil.copy2(hook, {REMOTE!r}+'/firewall.local.before')
    candidate=Path({REMOTE!r}+'/firewall.local.candidate'); candidate.write_text(text)
    subprocess.run(['sh','-n',str(candidate)],check=True)
    shutil.copy2(candidate,hook); hook.chmod(0o755)
old=Path('/etc/sysconfig/bkc-okd-forward.sh')
if old.exists(): subprocess.run([str(old),'stop'],check=True)
shutil.copy2({script!r},old); old.chmod(0o755)
shutil.copy2({env_path!r},'/etc/sysconfig/bkc-okd-forward.env')
subprocess.run([str(old),'start'],check=True)
print('ipfire_forward=persistent source={EDGE_IP} target={SERVICE}:443')
'''))
    red = red_ip()
    remote(EDGE, f'curl -k -sS --connect-timeout 5 --max-time 15 -o /dev/null https://{red}:{PORT}')
    print(json.dumps({'ipfire_red':red,'publish_port':PORT,'service':SERVICE,'edge_probe':'connected'}))

def dns():
    mapping=json.loads((ROOT/'templates/dns-map.json').read_text())
    path=stage(NS1,'dns-map.json',json.dumps(mapping),'0644')
    helper=stage(NS1,'ionos_dns.py',(ROOT/'scripts/ionos_dns.py').read_text())
    print(remote(NS1, f'IONOS_DNS_HELPER={helper} LAB_DNS_MAP_FILE={path} /opt/bkc-lab-certs/apply-and-validate-lab-map.sh',timeout=180))

def nginx():
    red=red_ip()
    cid=nginx_container()
    live=remote(EDGE,f'docker exec {cid} cat /etc/nginx/nginx.conf')
    block=Template((ROOT/'templates/nginx-okd.conf.j2').read_text()).render(console=CONSOLE,oauth=OAUTH,ipfire_red=red,publish_port=PORT)
    pattern=r'    # BEGIN BKC OKD EDGE\n.*?    # END BKC OKD EDGE'
    if re.search(pattern,live,re.S):
        candidate=re.sub(pattern,lambda _:block,live,flags=re.S)
    else:
        if CONSOLE in live or OAUTH in live: raise RuntimeError('Unmanaged existing OKD nginx block; review before replacing')
        pos=live.rfind('}')
        candidate=live[:pos]+block+'\n'+live[pos:]
    if candidate==live:
        print('nginx=already_current'); return
    stage(EDGE,'nginx.before.conf',live,'0644')
    path=stage(EDGE,'nginx.conf',candidate,'0644')
    remote(EDGE,f'docker cp {path} {cid}:/tmp/bkc-okd-nginx-test.conf && docker exec {cid} nginx -t -c /tmp/bkc-okd-nginx-test.conf')
    info=json.loads(remote(EDGE,'docker service inspect lab-edge_nginx'))[0]
    configs=info['Spec']['TaskTemplate']['ContainerSpec']['Configs']
    old=[c for c in configs if c.get('File',{}).get('Name')=='/etc/nginx/nginx.conf']
    if len(old)!=1: raise RuntimeError('Ambiguous nginx config attachment')
    name='lab-edge_okd_'+RUN
    remote(EDGE,f'docker config create {name} {path}')
    try:
        print(remote(EDGE, f'docker service update --detach=false --update-failure-action rollback --config-rm {old[0]["ConfigName"]} --config-add source={name},target=/etc/nginx/nginx.conf,mode=0444 lab-edge_nginx',timeout=300))
    except Exception:
        print('nginx update failed; retained previous Docker config for rollback',flush=True)
        raise
    status=json.loads(remote(EDGE,'docker service inspect lab-edge_nginx'))[0].get('UpdateStatus',{}).get('State')
    if status!='completed': raise RuntimeError('nginx rollout state='+str(status))
    print('nginx=updated config='+name)

def components():
    cid=nginx_container()
    cert=remote(EDGE,f'docker exec {cid} cat /run/secrets/lab_auzietek_fullchain.pem')
    key=remote(EDGE,f'docker exec {cid} cat /run/secrets/lab_auzietek_privkey.pem')
    secret={'apiVersion':'v1','kind':'Secret','metadata':{'name':'bkc-lab-component-tls','namespace':'openshift-config'},'type':'kubernetes.io/tls','data':{'tls.crt':base64.b64encode(cert.encode()).decode(),'tls.key':base64.b64encode(key.encode()).decode()}}
    # Server-side apply avoids storing another private-key copy in last-applied annotations.
    print(oc(['apply','--server-side','--field-manager=bkc-okd-edge','-f','-'],json.dumps(secret)))
    del key,secret
    ingress=json.loads(oc(['get','ingress.config.openshift.io','cluster','-o','json']))
    routes=ingress.get('spec',{}).get('componentRoutes',[])
    wanted=[('console','openshift-console',CONSOLE),('oauth-openshift','openshift-authentication',OAUTH)]
    routes=[r for r in routes if (r['name'],r['namespace']) not in {(n,ns) for n,ns,_ in wanted}]
    routes += [{'name':n,'namespace':ns,'hostname':host,'servingCertKeyPairSecret':{'name':'bkc-lab-component-tls'}} for n,ns,host in wanted]
    stage(FACTORY,'ingress.before.json',json.dumps(ingress),'0600')
    # stdin protects patch parameters and avoids shell interpretation.
    patch_path=stage(FACTORY,'component-patch.json',json.dumps({'spec':{'componentRoutes':routes}}),'0600')
    print(oc(['patch','ingress.config.openshift.io','cluster','--type=merge','--patch-file='+patch_path]))

def verify():
    deadline=time.monotonic()+900
    while time.monotonic()<deadline:
        try:
            for name,ns,host in [('console','openshift-console',CONSOLE),('oauth-openshift','openshift-authentication',OAUTH)]:
                routes=json.loads(oc(['get','routes','-n',ns,'-o','json']))['items']
                matches=[r for r in routes if r['spec']['host']==host]
                if len(matches)!=1 or not any(c.get('type')=='Admitted' and c.get('status')=='True' for i in matches[0].get('status',{}).get('ingress',[]) for c in i.get('conditions',[])): raise RuntimeError('Custom route not admitted yet')
                probe='/healthz' if name=='oauth-openshift' else '/'
                code=remote(EDGE, f'curl -sS --connect-timeout 5 --max-time 20 -o /dev/null -w "%{{http_code}}" https://{host}{probe}').strip()
                if code not in ('200','302','303'): raise RuntimeError(host+' HTTP '+code)
            operators=json.loads(oc(['get','co','console','authentication','-o','json']))
            for item in operators['items']:
                cond={c['type']:c['status'] for c in item['status']['conditions']}
                if cond.get('Available')!='True' or cond.get('Degraded')!='False' or cond.get('Progressing')!='False': raise RuntimeError(item['metadata']['name']+' reconciling')
            receipt={'run_id':RUN,'console':'https://'+CONSOLE,'oauth':'https://'+OAUTH,'ipfire_red':red_ip(),'upstream':SERVICE+':443','tls_verified':True,'operators_available':True}
            stage(FACTORY,'edge-verified.json',json.dumps(receipt,indent=2),'0644')
            print(json.dumps(receipt,indent=2)); return
        except (RuntimeError,subprocess.TimeoutExpired) as exc:
            print(str(exc)[:250],flush=True); time.sleep(15)
    raise RuntimeError('Edge readiness deadline exceeded')

def debug():
    probes=[('ipfire',IPFIRE,'ip -br addr; ip route; iptables -t nat -S CUSTOMPREROUTING; iptables -t nat -S CUSTOMPOSTROUTING; iptables -S CUSTOMFORWARD'),('edge',EDGE,f'getent ahostsv4 {CONSOLE}; getent ahostsv4 {OAUTH}; curl -sS --connect-timeout 5 --max-time 15 -o /dev/null -w "console_http=%{{http_code}}\\n" https://{CONSOLE}')]
    for label,host,command in probes:
        try: print(label+'\n'+remote(host,command))
        except Exception as exc: print(label+': '+str(exc)[:500])
    try: print(oc(['get','co','console','authentication']))
    except Exception as exc: print(str(exc)[:500])

if __name__=='__main__':
    action=os.environ.get('BKC_INPUT_ACTION','publish')
    if action not in ('publish','verify'): raise SystemExit('action must be publish or verify')
    if action=='verify' and sys.argv[1] not in ('verify','debug'):
        print('skip '+sys.argv[1]+'; verification-only recovery'); sys.exit(0)
    {'route':route,'dns':dns,'nginx':nginx,'components':components,'verify':verify,'debug':debug}[sys.argv[1]]()
