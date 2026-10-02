"""Run on OKD with PUBLIC_KEY and GUEST_SCRIPT injected by caller. VM stays halted."""
import json,subprocess
from pathlib import Path
K='/etc/kubernetes/static-pod-resources/kube-apiserver-certs/secrets/node-kubeconfigs/localhost-recovery.kubeconfig'
ns='ai-services';out=Path('/var/lib/bkc/ollama-vm-20261002');out.mkdir(parents=True,exist_ok=True)
def oc(*a,input=None):
 r=subprocess.run(['oc','--kubeconfig='+K,*a],input=input,text=True,capture_output=True)
 if r.returncode: raise RuntimeError(r.stderr)
 return r.stdout
def apply(obj):
 data=json.dumps(obj)
 oc('apply','--dry-run=server','-f','-',input=data)
 print(oc('apply','-f','-',input=data),flush=True)
apply({'apiVersion':'v1','kind':'Namespace','metadata':{'name':ns}})
root=Path('/var/hpvolumes/apps/ai-services/ollama-root');root.mkdir(parents=True,exist_ok=True)
subprocess.run(['chcon','-R','-t','container_file_t',str(root)],check=True)
affinity={'required':{'nodeSelectorTerms':[{'matchExpressions':[{'key':'kubernetes.io/hostname','operator':'In','values':['openshift01']}]}]}}
resources=[]
for name,size,mode,path in [('ollama-root','80Gi','Filesystem',str(root)),('ollama-models','500Gi','Block','/dev/vg_llm/data'),('ollama-root-scratch','80Gi','Filesystem','/var/hpvolumes/apps/ai-services/ollama-scratch')]:
 if mode=='Filesystem':
  Path(path).mkdir(parents=True,exist_ok=True)
  subprocess.run(['chcon','-R','-t','container_file_t',path],check=True)
 pv={'apiVersion':'v1','kind':'PersistentVolume','metadata':{'name':'ai-'+name},'spec':{'capacity':{'storage':size},'volumeMode':mode,'accessModes':['ReadWriteOnce'],'persistentVolumeReclaimPolicy':'Retain','storageClassName':'bkc-app-local','local':{'path':path},'nodeAffinity':affinity,'claimRef':{'namespace':ns,'name':name}}}
 resources.append(pv);apply(pv)
 if mode=='Block':
  pvc={'apiVersion':'v1','kind':'PersistentVolumeClaim','metadata':{'name':name,'namespace':ns},'spec':{'volumeName':'ai-'+name,'volumeMode':mode,'accessModes':['ReadWriteOnce'],'storageClassName':'bkc-app-local','resources':{'requests':{'storage':size}}}}
  resources.append(pvc);apply(pvc)
# Cloud image is downloaded only by CDI; it never handles the preserved model PVC.
dv={'apiVersion':'cdi.kubevirt.io/v1beta1','kind':'DataVolume','metadata':{'name':'ollama-root','namespace':ns},'spec':{'source':{'http':{'url':'https://cloud-images.ubuntu.com/releases/noble/release-20260926/ubuntu-24.04-server-cloudimg-amd64.img'}},'pvc':{'volumeName':'ai-ollama-root','storageClassName':'bkc-app-local','accessModes':['ReadWriteOnce'],'resources':{'requests':{'storage':'80Gi'}}}}}
resources.append(dv)
# Validate the pinned image URL before starting any import.
import urllib.request
req=urllib.request.Request(dv['spec']['source']['http']['url'],method='HEAD')
with urllib.request.urlopen(req,timeout=20) as reply:assert reply.status==200
apply(dv)
nad={'apiVersion':'k8s.cni.cncf.io/v1','kind':'NetworkAttachmentDefinition','metadata':{'name':'ollama-lan','namespace':ns},'spec':{'config':json.dumps({'cniVersion':'0.4.0','name':'ollama-lan','type':'ovn-k8s-cni-overlay','topology':'localnet','netAttachDefName':ns+'/ollama-lan','physicalNetworkName':'physnet','ipam':{}})}}
resources.append(nad);apply(nad)
cloud={'hostname':'ollama','manage_etc_hosts':True,'ssh_pwauth':False,'disable_root':True,'users':[{'name':'auzieman','groups':['sudo'],'shell':'/bin/bash','sudo':['ALL=(ALL) NOPASSWD:ALL'],'lock_passwd':True,'ssh_authorized_keys':[PUBLIC_KEY]}],'write_files':[{'path':'/usr/local/sbin/bkc-ai-setup','permissions':'0700','content':GUEST_SCRIPT}],'runcmd':[['bash','-c','/usr/local/sbin/bkc-ai-setup > /var/log/bkc-ai-setup.log 2>&1']]}
net={'version':2,'ethernets':{'lan':{'match':{'macaddress':'02:00:00:00:01:30'},'set-name':'lan0','accept-ra':False,'dhcp6':False,'addresses':['10.20.0.130/24'],'routes':[{'to':'default','via':'10.20.0.9'}],'nameservers':{'addresses':['10.20.0.10']}}}}
seed={'apiVersion':'v1','kind':'Secret','metadata':{'name':'ollama-cloudinit','namespace':ns},'type':'Opaque','stringData':{'userdata':'#cloud-config\n'+json.dumps(cloud)}}
resources.append(seed);apply(seed)
vm={'apiVersion':'kubevirt.io/v1','kind':'VirtualMachine','metadata':{'name':'ollama','namespace':ns},'spec':{'runStrategy':'Halted','template':{'metadata':{'labels':{'app':'ollama'}},'spec':{'nodeSelector':{'kubernetes.io/hostname':'openshift01'},'domain':{'cpu':{'cores':12,'model':'host-passthrough'},'resources':{'requests':{'memory':'32Gi'}},'devices':{'autoattachPodInterface':False,'interfaces':[{'name':'lan','bridge':{},'macAddress':'02:00:00:00:01:30'}],'disks':[{'name':'root','disk':{'bus':'virtio'},'bootOrder':1},{'name':'models','disk':{'bus':'virtio'}},{'name':'cloudinit','disk':{'bus':'virtio'}}],'gpus':[{'name':'rtx3060ti','deviceName':'nvidia.com/RTX3060Ti'}],'hostDevices':[{'name':'gpu-audio','deviceName':'nvidia.com/RTX3060TiAudio'}]}},'networks':[{'name':'lan','multus':{'networkName':ns+'/ollama-lan'}}],'volumes':[{'name':'root','dataVolume':{'name':'ollama-root'}},{'name':'models','persistentVolumeClaim':{'claimName':'ollama-models'}},{'name':'cloudinit','cloudInitNoCloud':{'secretRef':{'name':'ollama-cloudinit'},'networkData':json.dumps(net)}}]}}}}
resources.append(vm);apply(vm)
(out/'vm-resources.json').write_text(json.dumps({'apiVersion':'v1','kind':'List','items':resources},indent=2)+'\n')
print('VM resources staged; runStrategy=Halted. No MachineConfig applied.')
