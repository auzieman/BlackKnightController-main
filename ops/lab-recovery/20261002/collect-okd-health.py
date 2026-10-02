import json,subprocess,datetime
K='/etc/kubernetes/static-pod-resources/kube-apiserver-certs/secrets/node-kubeconfigs/localhost-recovery.kubeconfig'
def oc(*a):return json.loads(subprocess.check_output(['oc','--kubeconfig='+K,*a,'-o','json'],text=True))
n=oc('get','node','openshift01');cos=oc('get','co')['items'];pods=oc('get','pods','-A')['items'];apis=oc('get','apiservices')['items']
issues=[]
for p in pods:
 phase=p.get('status',{}).get('phase');statuses=p.get('status',{}).get('containerStatuses',[])
 if phase=='Succeeded':continue
 if phase!='Running' or not statuses or not all(c['ready'] for c in statuses):issues.append({'namespace':p['metadata']['namespace'],'name':p['metadata']['name'],'phase':phase,'created':p['metadata']['creationTimestamp'],'containers':[{'name':c['name'],'ready':c['ready'],'restarts':c['restartCount'],'state':list(c['state'])} for c in statuses]})
r={'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'node_conditions':n['status']['conditions'],'allocatable':n['status']['allocatable'],'operators':[{'name':c['metadata']['name'],'conditions':c['status']['conditions']} for c in cos],'pod_issues':issues,'unavailable_apis':[a['metadata']['name'] for a in apis if not any(c['type']=='Available' and c['status']=='True' for c in a.get('status',{}).get('conditions',[]))],'kubevirt':[{ 'name':v['metadata']['name'],'status':v.get('status')} for v in oc('get','kubevirt','-A')['items']],'vms':[{'namespace':v['metadata']['namespace'],'name':v['metadata']['name'],'status':v.get('status')} for v in oc('get','vm','-A')['items']]}
print(json.dumps(r,indent=2))
