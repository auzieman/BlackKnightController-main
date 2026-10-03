#!/usr/bin/env python3
"""Consolidated R730 power control. No BMC calls or automatic hard power actions."""
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path

HOST = 'core@10.20.0.241'
K = '/etc/kubernetes/static-pod-resources/kube-apiserver-certs/secrets/node-kubeconfigs/localhost-recovery.kubeconfig'
STATE = Path('/var/lib/bkc/lab-power/resume.json')
URLS = {
    'Edge BKC': 'https://bkc.lab.auzietek.com/',
    'OKD console': 'https://sft-console.lab.auzietek.com/',
    'Native BKC': 'https://bkc-okd.lab.auzietek.com/',
    'Open WebUI': 'https://openwebui.lab.auzietek.com/health',
    'Ollama': 'http://10.20.0.130:11434/api/tags',
}

def run(args, **kw):
    return subprocess.run(args, check=True, text=True, capture_output=True, **kw).stdout

def oc(*args):
    return run(['oc', '--kubeconfig='+K, '--request-timeout=15s', *args], timeout=25)

def get(kind, *args):
    return json.loads(oc('get', kind, *args, '-o', 'json'))

def identity():
    assert Path('/sys/class/dmi/id/product_name').read_text().strip() == 'PowerEdge R730', 'Wrong chassis'
    assert Path('/sys/class/dmi/id/product_serial').read_text().strip() == '4XC6282', 'Wrong R730 service tag'

def control_ready():
    nodes = get('nodes')['items']
    assert len(nodes) == 1 and nodes[0]['metadata']['name'] == 'openshift01', 'Unexpected cluster'
    assert any(c['type'] == 'Ready' and c['status'] == 'True' for c in nodes[0]['status']['conditions']), 'Node not Ready'
    bad=[]
    for item in get('co')['items']:
        c={v['type']:v['status'] for v in item['status']['conditions']}
        if c.get('Available') != 'True' or c.get('Degraded') == 'True':bad.append(item['metadata']['name'])
    assert not bad, 'Operators not ready: '+', '.join(bad)

def mirror_ready():
    text=run(['dmsetup','status','vg_llm-data'],timeout=10).strip()
    assert ' raid raid1 2 AA ' in text and ' idle ' in text, 'Model mirror requires attention: '+text
    return text

def vm_policy(vm):
    spec=vm['spec']
    if 'runStrategy' in spec:return {'runStrategy':spec['runStrategy']}
    if 'running' in spec:return {'running':spec['running']}
    raise RuntimeError('VM has no explicit run policy: '+vm['metadata']['name'])

def set_policy(vm, policy):
    spec=vm['spec'];patch=[{'op':'test','path':'/metadata/resourceVersion','value':vm['metadata']['resourceVersion']}]
    for key in ('running','runStrategy'):
        if key in spec and key not in policy:patch.append({'op':'remove','path':'/spec/'+key})
    for key,value in policy.items():patch.append({'op':'add','path':'/spec/'+key,'value':value})
    oc('patch','vm',vm['metadata']['name'],'-n',vm['metadata']['namespace'],'--type=json','-p',json.dumps(patch))

def save_state(data):
    STATE.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(STATE,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:
        json.dump(data,f,indent=2);f.flush();os.fsync(f.fileno())

def stop():
    identity()
    assert not STATE.exists(), 'A previous stop record exists; run start to restore it before another stop'
    vms=get('vm','-A')['items'];instances=get('vmi','-A')['items']
    owners={v['metadata']['uid'] for v in vms}
    for v in instances:
        assert any(o.get('uid') in owners for o in v['metadata'].get('ownerReferences',[])), 'Unmanaged VMI present; stop it explicitly first'
    records=[{'namespace':v['metadata']['namespace'],'name':v['metadata']['name'],'uid':v['metadata']['uid'],'policy':vm_policy(v)} for v in vms]
    save_state({'host_serial':'4XC6282','vms':records})
    for vm in vms:set_policy(vm,{'runStrategy':'Halted'})
    print('Requested graceful VM shutdown; waiting for all VM instances to exit.',flush=True)
    deadline=time.monotonic()+300
    while get('vmi','-A')['items']:
        if time.monotonic()>=deadline:raise RuntimeError('VM shutdown timed out; host remains ON. Run start to restore saved VM policies.')
        time.sleep(5)
    run(['sync'],timeout=30)
    run(['systemd-run','--unit=bkc-lab-poweroff','--on-active=10s','/usr/bin/systemctl','poweroff'],timeout=15)
    print('R730 OS poweroff scheduled in 10 seconds. Edge/Proxmox/ns1 untouched. Physical power-off is not yet confirmed.',flush=True)

def restore():
    identity();control_ready();mirror_ready()
    if not STATE.exists():
        print('No parked VM policies to restore; existing autostart policies remain in effect.');return
    data=json.loads(STATE.read_text());assert data['host_serial']=='4XC6282'
    # Validate every VM first; never overwrite a concurrently changed policy.
    pairs=[]
    for entry in data['vms']:
        vm=get('vm',entry['name'],'-n',entry['namespace'])
        assert vm['metadata']['uid']==entry['uid'], 'VM identity changed; review saved stop record'
        policy=vm_policy(vm)
        assert policy in ({'runStrategy':'Halted'},entry['policy']), 'VM policy changed; refusing to overwrite it'
        pairs.append((vm,entry))
    for vm,entry in pairs:
        if vm_policy(vm)!=entry['policy']:set_policy(vm,entry['policy'])
    STATE.rename(STATE.with_name('last-resume.json'))
    print('Restored saved VM run policies.')

def remote_status():
    identity()
    print('R730 openshift01 / 4XC6282: OS reachable; '+run(['uptime']).strip())
    healthy=True
    for label,fn in [('OKD control plane',control_ready),('Model mirror',mirror_ready)]:
        try:fn();print(label+': ready')
        except Exception as e:print(label+': NOT READY: '+str(e));healthy=False
    print(oc('get','vm,vmi','-A'))
    if STATE.exists():print('Saved stop state exists; start restores parked VM policies.');healthy=False
    return healthy

def ssh(action):
    args=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','StrictHostKeyChecking='+os.environ.get('LAB_SSH_STRICT','accept-new'),'-o','UserKnownHostsFile='+os.environ.get('LAB_SSH_KNOWN_HOSTS',str(Path.home()/'.ssh/known_hosts'))]
    if os.environ.get('LAB_SSH_IDENTITY'):args+=['-i',os.environ['LAB_SSH_IDENTITY'],'-o','IdentitiesOnly=yes']
    return subprocess.run(args+[HOST,'sudo','python3','-','--remote',action],input=Path(__file__).read_text(),text=True,timeout=390)

def smoke():
    healthy=True
    for label,url in URLS.items():
        try:
            with urllib.request.urlopen(url,timeout=8) as r:
                assert r.status==200
                if label=='Open WebUI':assert json.load(r).get('status') is True
                elif label=='Ollama':assert 'models' in json.load(r)
            print(label+': ready',flush=True)
        except Exception as e:print(label+': NOT READY: '+str(e),flush=True);healthy=False
    return healthy

def main():
    action=sys.argv[1] if len(sys.argv)>1 else 'status'
    if action=='--remote':
        action=sys.argv[2]
        if action=='stop':stop();return 0
        if action=='restore':restore();return 0
        if action=='status':return 0 if remote_status() else 1
        raise ValueError('Unknown remote action')
    if action in ('park','soft-off','softoff','stop'):return ssh('stop').returncode
    if action in ('start','up','on'):
        print('No connected iDRAC: power on the R730 physically if it is off. No R630, network or DHCP changes.',flush=True)
        result=ssh('restore')
        if result.returncode:
            print('Startup not complete. If off, press the R730 power button; if booting, allow recovery then run start again.',flush=True)
            return result.returncode
        return 0 if smoke() else 1
    if action in ('wait','ready'):
        seconds=int(os.environ.get('LAB_WAIT_SECONDS','900'));assert 0<=seconds<=900
        deadline=time.monotonic()+seconds
        while True:
            if ssh('restore').returncode==0 and smoke():return 0
            if time.monotonic()>=deadline:return 1
            time.sleep(min(15,max(0,deadline-time.monotonic())))
    if action in ('status','preflight','doctor','check-autostart','autostart'):
        good=ssh('status').returncode==0
        return 0 if smoke() and good else 1
    print('Usage: lab-power.sh status|start|stop|wait');return 2

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:print('Lab power action stopped: '+str(e),file=sys.stderr);sys.exit(1)
