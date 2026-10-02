import json,subprocess,os
from pathlib import Path
R=Path('/var/lib/bkc/r730-recovery');S=Path('/var/hpvolumes/apps/bkc-operations/bkc-data/source')
K='/etc/kubernetes/static-pod-resources/kube-apiserver-certs/secrets/node-kubeconfigs/localhost-recovery.kubeconfig'
def run(*a,**kw):return subprocess.run(a,check=True,**kw)
def out(*a):return subprocess.check_output(a,text=True)
ns=json.loads(out('oc','--kubeconfig='+K,'get','ns','bkc-operations','-o','json'));uid=int(ns['metadata']['annotations']['openshift.io/sa.scc.uid-range'].split('/')[0])
image='192.168.1.15:5001/blackknightcontroller/bkc@sha256:5d90286b1e9fdc5f056c209868e7ea643ecfb0cb835c0f31d2be0e68d39b8df6'
assert (R/'bkc-runtime.tgz').is_file() and (R/'bkc-env.json').is_file()
if not (S/'.bkc-seeded').exists():
 assert not S.exists(),'Unfinished seed requires review'
 S.mkdir();cid=out('podman','create',image).strip()
 try:run('podman','cp',cid+':/app/.',str(S))
 finally:run('podman','rm',cid)
 run('tar','--no-same-owner','-xzf',str(R/'bkc-runtime.tgz'),'-C',str(S))
 for p in [S/'runtime/home',S/'runtime/kube']:p.mkdir(parents=True,exist_ok=True)
 run('chown','-R',str(uid)+':'+str(uid),str(S));run('chcon','-R','-t','container_file_t',str(S))
 (S/'keys').chmod(0o700)
 for p in (S/'keys').iterdir():
  if p.is_file():p.chmod(0o600)
 (S/'.bkc-seeded').touch();os.chown(S/'.bkc-seeded',uid,uid)
(R/'defaults.json').write_text(json.dumps({'cluster_id':'0853f2a8-3d00-4054-a6f0-c2196a442b17'}))
(R/'images.json').write_text(json.dumps({'bkc-operations/bkc':image}))
run('env','BKC_RUN_ID=20261002','python3',str(R/'apps.py'),'bkc')
