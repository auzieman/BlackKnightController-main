"""Allow the two inventoried GPU functions through the HCO-managed device plugin."""
import subprocess,json
K='/etc/kubernetes/static-pod-resources/kube-apiserver-certs/secrets/node-kubeconfigs/localhost-recovery.kubeconfig'
base=['oc','--kubeconfig='+K]
d=json.loads(subprocess.check_output(base+['get','hyperconverged','-A','-o','json'],text=True))['items']
assert len(d)==1
h=d[0];ns=h['metadata']['namespace'];name=h['metadata']['name']
existing=h['spec'].get('virtualization',{}).get('permittedHostDevices',{}).get('pciHostDevices',[])
for selector,resource in [('10DE:2486','nvidia.com/RTX3060Ti'),('10DE:228B','nvidia.com/RTX3060TiAudio')]:
 matches=[x for x in existing if x['pciDeviceSelector'].upper()==selector or x['resourceName']==resource]
 entry={'pciDeviceSelector':selector,'resourceName':resource,'externalResourceProvider':False}
 if matches:assert matches==[entry], 'Conflicting device configuration'
 else:existing.append(entry)
patch=json.dumps({'spec':{'virtualization':{'permittedHostDevices':{'pciHostDevices':existing}}}})
for extra in [['--dry-run=server'],[]]:subprocess.run(base+['patch','hyperconverged',name,'-n',ns,'--type=merge','-p',patch]+extra,check=True)
