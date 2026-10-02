#!/usr/bin/env python3
"""Provision local SNO VM storage and prove persistence across two pods."""
import json
import os
from pathlib import Path
import re
import subprocess

root = Path(os.environ.get('BKC_OKD_DIR', '/var/lib/bkc/okd'))
run = os.environ['BKC_RUN_ID']
name = os.environ.get('BKC_OKD_STORAGE_CLASS', 'bkc-local')
node = os.environ.get('BKC_OKD_NODE', 'openshift01')
path = os.environ.get('BKC_OKD_STORAGE_PATH', '/var/hpvolumes')
assert re.fullmatch(r'[a-z0-9][a-z0-9-]*', name)
assert re.fullmatch(r'[a-z0-9][a-z0-9.-]*', node)
assert re.fullmatch(r'[a-f0-9-]+', run)
assert path.startswith('/var/') and '..' not in Path(path).parts
oc = [str(root/'bin/oc'), '--kubeconfig='+str(root/'cluster/auth/kubeconfig'), '--request-timeout=30s']
def call(*args, payload=None, capture=False):
    result = subprocess.run(oc+list(args), input=json.dumps(payload) if payload is not None else None,
                            text=True, stdout=subprocess.PIPE if capture else None, check=True)
    return result.stdout if capture else None
def read(*args):
    return json.loads(call(*args, '-o','json', capture=True))
def apply(document):
    call('apply','-f','-',payload=document)

classes = read('get','storageclasses')['items']
for existing in classes:
    if existing['metadata']['name'] == name:
        assert existing['provisioner']=='kubevirt.io.hostpath-provisioner' and existing.get('parameters',{}).get('storagePool')=='local', 'Existing StorageClass has a different provider or pool'
other_default = any(c['metadata']['name']!=name and c['metadata'].get('annotations',{}).get('storageclass.kubernetes.io/is-default-class')=='true' for c in classes)
other_virt_default = any(c['metadata']['name']!=name and c['metadata'].get('annotations',{}).get('storageclass.kubevirt.io/is-default-virt-class')=='true' for c in classes)
existing_hpp = read('get','hostpathprovisioners')['items']
for existing in existing_hpp:
    assert existing['metadata']['name']==name and existing['spec'].get('storagePools')==[{'name':'local','path':path}], 'Review existing hostpath storage before modifying it'
apply({'apiVersion':'hostpathprovisioner.kubevirt.io/v1beta1','kind':'HostPathProvisioner','metadata':{'name':name},
       'spec':{'imagePullPolicy':'IfNotPresent','storagePools':[{'name':'local','path':path}],
               'workload':{'nodeSelector':{'kubernetes.io/hostname':node}}}})
apply({'apiVersion':'storage.k8s.io/v1','kind':'StorageClass','metadata':{'name':name,'annotations':{
       'storageclass.kubernetes.io/is-default-class':str(not other_default).lower(),
       'storageclass.kubevirt.io/is-default-virt-class':str(not other_virt_default).lower()}},
       'provisioner':'kubevirt.io.hostpath-provisioner','reclaimPolicy':'Delete',
       'volumeBindingMode':'WaitForFirstConsumer','parameters':{'storagePool':'local'}})
apply({'apiVersion':'cdi.kubevirt.io/v1beta1','kind':'StorageProfile','metadata':{'name':name},
       'spec':{'claimPropertySets':[{'accessModes':['ReadWriteOnce'],'volumeMode':'Filesystem'}]}})
release = read('get','clusterversion','version')['status']['desired']['image']
image = call('adm','release','info',release,'--image-for=cli',capture=True).strip()
assert '@sha256:' in image
namespace = 'bkc-storage-proof-'+run.split('-')[0]
apply({'apiVersion':'v1','kind':'Namespace','metadata':{'name':namespace,'labels':{'bkc.run-id':run}}})
apply({'apiVersion':'v1','kind':'PersistentVolumeClaim','metadata':{'name':'proof','namespace':namespace},
       'spec':{'storageClassName':name,'accessModes':['ReadWriteOnce'],'volumeMode':'Filesystem','resources':{'requests':{'storage':'1Gi'}}}})
for role, command in [('writer','printf "%s" "$BKC_STORAGE_PROOF" > /proof/receipt; sync'),
                      ('reader','test "$(cat /proof/receipt)" = "$BKC_STORAGE_PROOF"')]:
    pod='proof-'+role
    apply({'apiVersion':'v1','kind':'Pod','metadata':{'name':pod,'namespace':namespace},'spec':{
        'restartPolicy':'Never','nodeSelector':{'kubernetes.io/hostname':node},
        'securityContext':{'runAsNonRoot':True,'seccompProfile':{'type':'RuntimeDefault'}},
        'containers':[{'name':role,'image':image,'command':['/bin/sh','-ec',command],
            'env':[{'name':'BKC_STORAGE_PROOF','value':run}],
            'securityContext':{'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}},
            'resources':{'requests':{'cpu':'10m','memory':'32Mi'},'limits':{'memory':'128Mi'}},
            'volumeMounts':[{'name':'proof','mountPath':'/proof'}]}],
        'volumes':[{'name':'proof','persistentVolumeClaim':{'claimName':'proof'}}]}})
    call('wait','-n',namespace,'--for=jsonpath={.status.phase}=Succeeded','pod/'+pod,'--timeout=600s')
    if role=='writer': call('delete','pod',pod,'-n',namespace,'--wait=true')
pvc = read('get','pvc','proof','-n',namespace)
receipt = {'storage_class':name,'node':node,'pool_path':path,'pvc_phase':pvc['status']['phase'],
           'volume':pvc['spec']['volumeName'],'persistence_across_pods':True,'run_id':run}
assert receipt['pvc_phase']=='Bound'
(root/'storage-verified.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
call('delete','namespace',namespace,'--wait=false')
