import json,base64,subprocess
K='/etc/kubernetes/static-pod-resources/kube-apiserver-certs/secrets/node-kubeconfigs/localhost-recovery.kubeconfig';OC=['oc','--kubeconfig='+K]
def get(*a):return json.loads(subprocess.check_output(OC+list(a)+['-o','json'],text=True))
assert get('get','clusterversion','version')['spec']['clusterID']=='0853f2a8-3d00-4054-a6f0-c2196a442b17'
s=get('get','secret','bkc-lab-component-tls','-n','openshift-config')['data']
r={'apiVersion':'route.openshift.io/v1','kind':'Route','metadata':{'name':'bkc','namespace':'bkc-operations','labels':{'bkc.io/owner':'okd-native-apps'}},'spec':{'host':'bkc-okd.lab.auzietek.com','to':{'kind':'Service','name':'bkc-web'},'port':{'targetPort':5000},'tls':{'termination':'edge','insecureEdgeTerminationPolicy':'Redirect','certificate':base64.b64decode(s['tls.crt']).decode(),'key':base64.b64decode(s['tls.key']).decode()}}}
subprocess.run(OC+['apply','--server-side','--field-manager=bkc-native-apps','-f','-'],input=json.dumps(r),text=True,check=True)
print('Native BKC route configured with existing cluster component TLS certificate.')
