#!/usr/bin/env python3
"""Factory-side read-only metrics identity and private federation service."""
import base64,json,os,subprocess,time
os.environ['KUBECONFIG']='/var/lib/bkc/okd/cluster/auth/kubeconfig'
oc='/var/lib/bkc/okd/bin/oc';ns='openshift-monitoring';name='bkc-edge-federate'
def call(*args,data=None):return subprocess.check_output([oc,*args],input=data,text=True)
assert json.loads(call('get','clusterversion','version','-o','json'))['spec']['clusterID']=='0853f2a8-3d00-4054-a6f0-c2196a442b17'
svc=json.loads(call('get','svc','prometheus-k8s','-n',ns,'-o','json'))
def obj(kind,**extra):
 o={'apiVersion':'v1','kind':kind,'metadata':{'name':name,'namespace':ns,'labels':{'bkc.io/owner':'edge-monitoring-migrate'}}};o.update(extra);return o
sa=obj('ServiceAccount');secret=obj('Secret',type='kubernetes.io/service-account-token');secret['metadata']['annotations']={'kubernetes.io/service-account.name':name}
role=obj('ClusterRoleBinding',roleRef={'apiGroup':'rbac.authorization.k8s.io','kind':'ClusterRole','name':'cluster-monitoring-view'},subjects=[{'kind':'ServiceAccount','name':name,'namespace':ns}]);role['apiVersion']='rbac.authorization.k8s.io/v1';role['metadata'].pop('namespace')
service=obj('Service',spec={'type':'NodePort','selector':svc['spec']['selector'],'ports':[{'name':'web','port':9091,'targetPort':'web','nodePort':30991}]})
call('apply','-f','-',data=json.dumps({'apiVersion':'v1','kind':'List','items':[sa,secret,role,service]}))
for _ in range(30):
 data=json.loads(call('get','secret',name,'-n',ns,'-o','json')).get('data',{})
 if 'token' in data:break
 time.sleep(1)
else:raise RuntimeError('Metrics token was not populated')
# Dedicated metrics service leaves the application OTLP service unchanged.
rx={'apiVersion':'v1','kind':'Service','metadata':{'name':'bkc-edge-rx-metrics','namespace':'bkc-shared-services','labels':{'bkc.io/owner':'edge-monitoring-migrate'}},'spec':{'type':'NodePort','selector':{'app.kubernetes.io/name':'otel-collector'},'ports':[{'name':'metrics','port':9464,'targetPort':'prom-metrics','nodePort':30964}]}}
call('apply','-f','-',data=json.dumps(rx))
# Serving CA validates the original Prometheus service certificate through the TCP proxy.
ca=json.loads(call('get','configmap','serving-certs-ca-bundle','-n',ns,'-o','json'))['data']['service-ca.crt']
print(json.dumps({'token':base64.b64decode(data['token']).decode(),'ca.crt':ca}))
