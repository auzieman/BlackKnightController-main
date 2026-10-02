#!/usr/bin/env python3
"""Collect bounded, read-only operator and failed-pod diagnostics."""
import datetime
import json
import os
from pathlib import Path
import re
import subprocess

root = Path(os.environ.get('BKC_OKD_DIR', '/var/lib/bkc/okd'))
oc = [str(root/'bin/oc'), '--kubeconfig='+str(root/'cluster/auth/kubeconfig'), '--request-timeout=10s']
def read(*args):
    try:
        result = subprocess.run(oc+list(args)+['-o', 'json'], capture_output=True, text=True, timeout=25)
        return json.loads(result.stdout) if result.returncode == 0 else {}
    except (subprocess.TimeoutExpired, ValueError):
        return {}
def safe(message):
    return '[credential-bearing message omitted]' if re.search(r'password|bearer |token=|pull.secret', str(message), re.I) else str(message)[:1000]
report = {'at':datetime.datetime.now(datetime.timezone.utc).isoformat(), 'operators':[], 'static_pods':[], 'failed_pods':[]}
for item in read('get','clusteroperators').get('items',[]):
    conditions = [c for c in item.get('status',{}).get('conditions',[]) if
                  (c['type']=='Available' and c['status']!='True') or
                  (c['type'] in ('Progressing','Degraded') and c['status']=='True')]
    if conditions:
        report['operators'].append({'name':item['metadata']['name'], 'conditions':[
            {'type':c['type'], 'status':c['status'], 'reason':c.get('reason'), 'message':safe(c.get('message',''))} for c in conditions]})
for kind in ['kubeapiserver','kubecontrollermanager','kubescheduler','etcd']:
    status = read('get',kind,'cluster').get('status',{})
    report['static_pods'].append({'operator':kind, 'latestAvailableRevision':status.get('latestAvailableRevision'),
        'nodes':[{key:node.get(key) for key in ['nodeName','currentRevision','targetRevision','lastFailedRevision','lastFailedTime','lastFailedReason']} for node in status.get('nodeStatuses',[])]})
for pod in read('get','pods','-A','--field-selector=status.phase=Failed').get('items',[])[:30]:
    report['failed_pods'].append({'namespace':pod['metadata']['namespace'],'name':pod['metadata']['name'],
        'containers':[{'name':c['name'],'reason':c.get('state',{}).get('terminated',{}).get('reason'),
                       'message':safe(c.get('state',{}).get('terminated',{}).get('message',''))}
                      for c in pod.get('status',{}).get('containerStatuses',[])]})
report['api_readable'] = bool(read('get','nodes').get('items'))
print(json.dumps(report,indent=2))
