#!/usr/bin/env python3
"""Kubernetes manifests and functional acceptance, staged by BKC."""
import base64,hashlib,json,os,sqlite3,subprocess,sys,time,urllib.request,urllib.parse
from pathlib import Path
from refresh import scrape_config,plugin_init
base=Path(__file__).resolve().parent;cfg=json.loads((base/'defaults.json').read_text())
os.environ['KUBECONFIG']='/etc/kubernetes/admin.conf'
phase=sys.argv[1];run=os.environ['BKC_RUN_ID']
def kubectl(*args,data=None):
 r=subprocess.run(['kubectl',*args],input=data,text=True,capture_output=True)
 if r.returncode:raise RuntimeError(r.stderr[-1800:])
 return r.stdout
def apply(items):
 print(kubectl('apply','-f','-',data=json.dumps({'apiVersion':'v1','kind':'List','items':items})),flush=True)
def obj(kind,name,**extra):
 o={'apiVersion':'apps/v1' if kind in ('Deployment','DaemonSet') else 'v1','kind':kind,'metadata':{'name':name,'namespace':'monitoring','labels':{'app.kubernetes.io/name':name,'app.kubernetes.io/part-of':'lab-monitoring','app.kubernetes.io/managed-by':'bkc','bkc.io/owner':'edge-monitoring-migrate'}}};o.update(extra);return o

def get(url,data=None):
 req=urllib.request.Request(url,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=20) as r:return r.read()

if phase=='prepare':
 nodes=json.loads(kubectl('get','nodes','-o','json'))['items']
 assert len(nodes)==3 and {n['metadata']['name'] for n in nodes}=={'kube1.lab.auzietek.com','kube2.lab.auzietek.com','kube3.lab.auzietek.com'}
 assert all(any(c['type']=='Ready' and c['status']=='True' for c in n['status']['conditions']) for n in nodes)
 for s in cfg['services'].values():
  assert s['image'] and s['memory']
 (base/'prepared.json').write_text(json.dumps({'nodes':[n['metadata']['name'] for n in nodes],'images':{n:s['image'] for n,s in cfg['services'].items()}}))
 print('Edge cluster identity, node readiness and fixed migration images verified.')
elif phase=='deploy':
 parsed=json.loads((base/'parsed-config.json').read_text())
 prom=parsed['prometheus.yml']
 prom['scrape_configs']=[s for s in prom['scrape_configs'] if s['job_name'] not in cfg.get('retired_scrape_jobs',[])]
 prom['scrape_configs']=[s for s in prom['scrape_configs'] if s['job_name']!='edge-kubernetes-nodes']
 prom['scrape_configs'].append({'job_name':'edge-kubernetes-nodes','static_configs':[{'targets':[h+':19101' for h in cfg['nodes']],'labels':{'cluster':'edge-trixie'}}]})
 # Native Kubernetes kubelet/cAdvisor metrics via the authenticated API proxy.
 for kind,path in [('kubelet','metrics'),('cadvisor','metrics/cadvisor')]:
  job='edge-kubernetes-'+kind
  prom['scrape_configs']=[s for s in prom['scrape_configs'] if s['job_name']!=job]
  prom['scrape_configs'].append({'job_name':job,'scheme':'https','tls_config':{'ca_file':'/var/run/secrets/kubernetes.io/serviceaccount/ca.crt'},'bearer_token_file':'/var/run/secrets/kubernetes.io/serviceaccount/token','static_configs':[{'targets':['kubernetes.default.svc:443'],'labels':{'node':'kube'+str(i+1)+'.lab.auzietek.com','cluster':'edge-trixie'}} for i in range(3)],'relabel_configs':[{'source_labels':['node'],'target_label':'__metrics_path__','replacement':'/api/v1/nodes/${1}/proxy/'+path}]})
 datasources=parsed['datasources.yml']
 for ds in datasources['datasources']:
  if ds['type']=='tempo':ds['url']='http://tempo:3200'
 dashboards=json.loads((base/'dashboards.json').read_text())
 provisioning=parsed['dashboards.yml']
 for provider in provisioning.get('providers',[]):provider['options']['path']='/etc/grafana/dashboards'
 loki=parsed['loki.yml'];loki.setdefault('limits_config',{})['retention_period']='168h'
 loki['compactor']={'working_directory':'/loki/compactor','retention_enabled':True,'delete_request_store':'filesystem'}
 tempo=parsed['tempo.yml'];tempo.setdefault('compactor',{}).setdefault('compaction',{})['block_retention']='168h'
 prom=scrape_config(prom,cfg)
 files={'prometheus.yml':json.dumps(prom),'loki.yml':json.dumps(loki),'tempo.yml':json.dumps(tempo),'datasources.yml':json.dumps(datasources),'dashboards.yml':json.dumps(provisioning)}
 items=[obj('ConfigMap','monitoring-config',data=files),obj('ConfigMap','monitoring-dashboards',data=dashboards),obj('ServiceAccount','monitoring-prometheus')]
 role=obj('ClusterRole','bkc-edge-monitoring',rules=[{'apiGroups':[''],'resources':['nodes','nodes/proxy','nodes/metrics'],'verbs':['get','list','watch']}]);role['apiVersion']='rbac.authorization.k8s.io/v1';role['metadata'].pop('namespace');items.append(role)
 binding=obj('ClusterRoleBinding','bkc-edge-monitoring',roleRef={'apiGroup':'rbac.authorization.k8s.io','kind':'ClusterRole','name':'bkc-edge-monitoring'},subjects=[{'kind':'ServiceAccount','name':'monitoring-prometheus','namespace':'monitoring'}]);binding['apiVersion']='rbac.authorization.k8s.io/v1';binding['metadata'].pop('namespace');items.append(binding)
 specs=json.loads((base/'swarm-before.json').read_text())
 grafana=next(s for s in specs if s['Spec']['Name']=='monitoring_grafana')
 env=dict(e.split('=',1) for e in grafana['Spec']['TaskTemplate']['ContainerSpec'].get('Env',[]))
 # Preserve login/database keys privately; no literal secret values in the deployment.
 items.append(obj('Secret','grafana-runtime',type='Opaque',data={k:base64.b64encode(v.encode()).decode() for k,v in env.items()}))
 for n,s in cfg['services'].items():
  mounts=[{'name':'data','mountPath':s['mount']}]
  volumes=[{'name':'data','persistentVolumeClaim':{'claimName':n}},{'name':'config','configMap':{'name':'monitoring-config'}}]
  c={'name':n,'image':s['image'],'ports':[{'name':'http','containerPort':s['port']}],'resources':{'requests':{'cpu':'100m','memory':'128Mi' if n=='grafana' else '256Mi'},'limits':{'cpu':'1','memory':s['memory']}},'volumeMounts':mounts,'securityContext':{'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}}}
  if n=='grafana':
   c['envFrom']=[{'secretRef':{'name':'grafana-runtime'}}]
   mounts.extend([{'name':'config','mountPath':'/etc/grafana/provisioning/datasources/bkc.yml','subPath':'datasources.yml'},{'name':'config','mountPath':'/etc/grafana/provisioning/dashboards/bkc.yml','subPath':'dashboards.yml'},{'name':'dashboards','mountPath':'/etc/grafana/dashboards'}]);volumes.append({'name':'dashboards','configMap':{'name':'monitoring-dashboards'}})
  else:
   mounts.append({'name':'config','mountPath':'/etc/bkc/'+n+'.yml','subPath':n+'.yml'})
   c['args']=['--config.file=/etc/bkc/prometheus.yml','--storage.tsdb.path=/prometheus','--storage.tsdb.retention.time=7d','--storage.tsdb.retention.size=60GB'] if n=='prometheus' else ['-config.file=/etc/bkc/'+n+'.yml']
  if n=='tempo':c['ports'].append({'name':'otlp-http','containerPort':4318})
  ready='/api/health' if n=='grafana' else '/-/ready' if n=='prometheus' else '/ready'
  c['readinessProbe']={'httpGet':{'path':ready,'port':'http'},'initialDelaySeconds':10,'periodSeconds':5}
  pod={'containers':[c],'volumes':volumes,'securityContext':{'runAsUser':s['uid'],'runAsGroup':s['uid'],'fsGroup':s['uid'],'fsGroupChangePolicy':'OnRootMismatch','runAsNonRoot':True,'seccompProfile':{'type':'RuntimeDefault'}},'automountServiceAccountToken':n=='prometheus','tolerations':[{'key':'node-role.kubernetes.io/control-plane','operator':'Exists','effect':'NoSchedule'}]}
  if n=='prometheus':pod['serviceAccountName']='monitoring-prometheus'
  if n=='grafana':pod['initContainers']=[plugin_init(cfg)]
  labels={'app':n,'app.kubernetes.io/part-of':'lab-monitoring','bkc.io/owner':'edge-monitoring-migrate'}
  items.append(obj('Deployment',n,spec={'replicas':1,'strategy':{'type':'Recreate'},'selector':{'matchLabels':{'app':n}},'template':{'metadata':{'labels':labels,'annotations':{'bkc.io/config-sha':hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()}},'spec':pod}}))
  ports=[{'name':'http','port':s['port'],'targetPort':'http','nodePort':s['nodeport']}]
  if n=='tempo':ports.append({'name':'otlp-http','port':4318,'targetPort':'otlp-http','nodePort':30318})
  items.append(obj('Service',n,spec={'type':'NodePort','selector':{'app':n},'ports':ports}))
 # Export only host metrics: read-only host paths, unprivileged UID, no host PID.
 c={'name':'node-exporter','image':'prom/node-exporter:v1.8.2','args':['--web.listen-address=:19101','--path.rootfs=/host','--path.procfs=/host/proc','--path.sysfs=/host/sys'],'resources':{'requests':{'cpu':'30m','memory':'32Mi'},'limits':{'cpu':'200m','memory':'128Mi'}},'securityContext':{'runAsUser':65534,'runAsNonRoot':True,'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}},'volumeMounts':[{'name':'host','mountPath':'/host','readOnly':True,'mountPropagation':'HostToContainer'}]}
 items.append(obj('DaemonSet','edge-node-exporter',spec={'selector':{'matchLabels':{'app':'edge-node-exporter'}},'template':{'metadata':{'labels':{'app':'edge-node-exporter','app.kubernetes.io/part-of':'lab-monitoring'}},'spec':{'hostNetwork':True,'dnsPolicy':'ClusterFirstWithHostNet','automountServiceAccountToken':False,'tolerations':[{'operator':'Exists'}],'containers':[c],'volumes':[{'name':'host','hostPath':{'path':'/','type':'Directory'}}]}}}))
 apply(items)
 for n in cfg['services']:print(kubectl('rollout','status','deployment/'+n,'-n','monitoring','--timeout=600s'),flush=True)
 print(kubectl('rollout','status','daemonset/edge-node-exporter','-n','monitoring','--timeout=300s'))
 # This DB inspection reveals counts only, never users/passwords/session data.
 db=sqlite3.connect('file:/srv/bkc-pv/grafana/grafana.db?mode=ro',uri=True)
 count=db.execute('select count(*) from dashboard where is_folder=0').fetchone()[0]
 assert count>=len(dashboards),'Dashboard migration incomplete'
 (base/'deployed.json').write_text(json.dumps({'dashboards':count,'provisioned_dashboard_files':len(dashboards)}))
elif phase=='dashboards':
 apply([obj('ConfigMap','monitoring-dashboards',data=json.loads((base/'dashboards.json').read_text()))])
elif phase=='collectors':
 credentials=json.loads((base/'okd-metrics.json').read_text())
 print(kubectl('patch','deployment','grafana','-n','monitoring','--type=strategic','-p',json.dumps({'spec':{'template':{'spec':{'initContainers':[plugin_init(cfg)]}}}})))
 print(kubectl('rollout','status','deployment/grafana','-n','monitoring','--timeout=300s'))
 apply([obj('ConfigMap','monitoring-dashboards',data=json.loads((base/'dashboards.json').read_text()))])
 apply([obj('Secret','okd-metrics-reader',type='Opaque',data={k:base64.b64encode(v.encode()).decode() for k,v in credentials.items()})])
 cm=json.loads(kubectl('get','configmap','monitoring-config','-n','monitoring','-o','json'))
 prom=json.loads(cm['data']['prometheus.yml'])
 retired=[s['job_name'] for s in prom['scrape_configs'] if s['job_name'] in cfg.get('retired_scrape_jobs',[])]
 prom['scrape_configs']=[s for s in prom['scrape_configs'] if s['job_name'] not in cfg.get('retired_scrape_jobs',[])]
 (base/'retired-scrape-jobs.json').write_text(json.dumps(retired))
 prom['scrape_configs']=[s for s in prom['scrape_configs'] if s['job_name']!='okd-server2']
 prom['scrape_configs'].append({'job_name':'okd-server2','scrape_interval':'60s','scrape_timeout':'30s','scheme':'https','metrics_path':'/federate','honor_labels':True,'params':{'match[]':['up','kube_node_status_condition','kube_pod_status_phase{namespace=~"bkc-.*"}','node_memory_MemAvailable_bytes','node_memory_MemTotal_bytes']},'static_configs':[{'targets':['192.168.1.10:19094'],'labels':{'cluster':'okd-server2'}}],'tls_config':{'ca_file':'/etc/okd-metrics/ca.crt','server_name':'prometheus-k8s.openshift-monitoring.svc'},'bearer_token_file':'/etc/okd-metrics/token'})
 prom=scrape_config(prom,cfg)
 cm['data']['prometheus.yml']=json.dumps(prom)
 apply([obj('ConfigMap','monitoring-config',data=cm['data'])])
 patch={'spec':{'template':{'metadata':{'annotations':{'bkc.io/collector-config-sha':hashlib.sha256(json.dumps({'prometheus':prom,'credentials':credentials},sort_keys=True).encode()).hexdigest()}},'spec':{'containers':[{'name':'prometheus','volumeMounts':[{'name':'okd-metrics','mountPath':'/etc/okd-metrics','readOnly':True}]}],'volumes':[{'name':'okd-metrics','secret':{'secretName':'okd-metrics-reader'}}]}}}}
 print(kubectl('patch','deployment','prometheus','-n','monitoring','--type=strategic','-p',json.dumps(patch)))
 print(kubectl('rollout','status','deployment/prometheus','-n','monitoring','--timeout=300s'))
elif phase=='verify':
 urls={n:'http://'+cfg['control']+':'+str(s['nodeport']) for n,s in cfg['services'].items()}
 result={}
 for n,url in urls.items():
  path='/api/health' if n=='grafana' else '/-/ready' if n=='prometheus' else '/ready'
  result[n]=get(url+path).decode()[:200]
 for _ in range(30):
  targets=json.loads(get(urls['prometheus']+'/api/v1/targets'))['data']['activeTargets']
  fresh=[t for t in targets if t['labels'].get('job','').startswith('edge-kubernetes-')]
  if len(fresh)==9 and all(t['health']=='up' for t in fresh):break
  time.sleep(5)
 else:raise RuntimeError('New cluster collector targets unhealthy: '+json.dumps([{'labels':t['labels'],'error':t['lastError']} for t in fresh]))
 okd=[t for t in targets if t['scrapePool']=='okd-server2']
 if okd:
  for _ in range(30):
   if all(t['health']=='up' for t in okd):break
   time.sleep(3);targets=json.loads(get(urls['prometheus']+'/api/v1/targets'))['data']['activeTargets'];okd=[t for t in targets if t['scrapePool']=='okd-server2']
  else:raise RuntimeError('OKD federation unhealthy: '+json.dumps([t['lastError'] for t in okd]))
  result['okd_federation']={'up':True,'samples':json.loads(get(urls['prometheus']+'/api/v1/query?'+urllib.parse.urlencode({'query':'count(up{cluster="okd-server2"})'})))['data']['result']}
 result['new_cluster_targets']=[{'job':t['labels']['job'],'instance':t['labels'].get('instance'),'health':t['health']} for t in fresh]
 existing=[t for t in targets if not t['labels'].get('job','').startswith('edge-kubernetes-') and t['scrapePool']!='okd-server2']
 result['existing_targets']={'up':sum(t['health']=='up' for t in existing),'down':sum(t['health']!='up' for t in existing)}
 result['all_targets']={'up':sum(t['health']=='up' for t in targets),'down':sum(t['health']!='up' for t in targets)}
 # Require real host and application telemetry, not merely successful HTTP endpoints.
 for _ in range(40):
  targets=json.loads(get(urls['prometheus']+'/api/v1/targets'))['data']['activeTargets']
  added=[t for t in targets if t['scrapePool'] in ('bkc-telegraf-hosts','rx-demo-okd-otel')]
  if len(added)==6 and all(t['health']=='up' for t in added):break
  time.sleep(3)
 else:raise RuntimeError('Telemetry enrollment unhealthy: '+json.dumps([{'labels':t['labels'],'error':t['lastError']} for t in added]))
 result['enrolled_targets']=[{'labels':t['labels'],'health':t['health']} for t in added]
 # A named synthetic demo transaction exercises API -> queue -> worker -> read model.
 rxid='bkc-metrics-'+run[:8]
 api='https://rx-api-okd.lab.auzietek.com'
 request=urllib.request.Request(api+'/prescriptions/'+rxid+'/approve',data=json.dumps({'approvedBy':'BKC monitoring acceptance','notes':'Synthetic metrics verification'}).encode(),headers={'Content-Type':'application/json'},method='POST')
 with urllib.request.urlopen(request,timeout=30) as response:assert response.status==202
 for _ in range(30):
  prescription=json.loads(get(api+'/prescriptions/'+rxid))
  if str(prescription.get('status','')).lower()=='approved':break
  time.sleep(2)
 else:raise RuntimeError('Rx demo transaction did not reach its read model')
 result['rx_transaction']={'id':rxid,'status':prescription['status']}

 for expr in ['count by(host) (cpu_usage_idle{job="bkc-telegraf-hosts",cpu="cpu-total"})','max by(component) (rx_component_health_percent{cluster="okd-server2"})']:
  samples=json.loads(get(urls['prometheus']+'/api/v1/query?'+urllib.parse.urlencode({'query':expr})))['data']['result']
  assert len(samples)>= (5 if 'cpu_usage' in expr else 4), 'Missing live series: '+expr
 result['all_targets']={'up':sum(t['health']=='up' for t in targets),'down':sum(t['health']!='up' for t in targets)}
 line='BKC edge monitoring acceptance '+run
 get(urls['loki']+'/loki/api/v1/push',{'streams':[{'stream':{'job':'bkc-pipeline','run_id':run},'values':[[str(time.time_ns()),line]]}]})
 query=urllib.parse.urlencode({'query':'{job="bkc-pipeline",run_id="'+run+'"}','limit':10})
 for _ in range(20):
  logs=json.loads(get(urls['loki']+'/loki/api/v1/query_range?'+query))['data']['result']
  if any(v[1]==line for stream in logs for v in stream['values']):break
  time.sleep(2)
 else:raise RuntimeError('Loki write/query failed')
 result['loki_write_query']=True
 trace=os.urandom(16).hex();span=os.urandom(8).hex();now=time.time_ns()
 get('http://'+cfg['control']+':30318/v1/traces',{'resourceSpans':[{'resource':{'attributes':[{'key':'service.name','value':{'stringValue':'bkc-pipeline'}}]},'scopeSpans':[{'scope':{'name':'bkc-acceptance'},'spans':[{'traceId':trace,'spanId':span,'name':'monitoring-migration','kind':1,'startTimeUnixNano':str(now),'endTimeUnixNano':str(now+1000000),'status':{'code':1}}]}]}]})
 for _ in range(30):
  try:
   found=json.loads(get(urls['tempo']+'/api/traces/'+trace))
   if found:break
  except urllib.error.HTTPError as e:
   if e.code!=404:raise
  time.sleep(2)
 else:raise RuntimeError('Tempo trace write/query failed')
 result['tempo_trace']=trace
 # Verify plugin initialization completed and required modules are registered.
 secret=json.loads(kubectl('get','secret','grafana-runtime','-n','monitoring','-o','json'))['data']
 user=base64.b64decode(secret['GF_SECURITY_ADMIN_USER']).decode();password=base64.b64decode(secret['GF_SECURITY_ADMIN_PASSWORD']).decode()
 auth={'Authorization':'Basic '+base64.b64encode((user+':'+password).encode()).decode()}
 req=urllib.request.Request(urls['grafana']+'/api/plugins',headers=auth)
 with urllib.request.urlopen(req,timeout=20) as response:plugins={p['id']:p for p in json.load(response)}
 for name,version in cfg['grafana_plugins'].items():assert plugins.get(name,{}).get('info',{}).get('version')==version,'Grafana plugin missing/version mismatch: '+name
 result['grafana_plugins']=cfg['grafana_plugins']
 scratch='/tmp/bkc-plugin-check-'+run
 cold=plugin_init(cfg)['command'][2].replace('/var/lib/grafana/plugins',scratch)
 print(kubectl('exec','-n','monitoring','deployment/grafana','--','sh','-ec',"set -eu; trap 'rm -rf "+scratch+"' EXIT; test ! -e "+scratch+"; "+cold))
 result['plugin_empty_directory_install']=True
 def fingerprint(d):
  return [(p.get('id'),p.get('type'),p.get('title'),p.get('options',{}).get('content'),[t.get('expr') for t in p.get('targets',[])]) for p in d.get('panels',[])]
 expected=[json.loads(text) for text in json.loads((base/'dashboards.json').read_text()).values()]
 request=urllib.request.Request(urls['grafana']+'/api/search?type=dash-db',headers=auth)
 with urllib.request.urlopen(request,timeout=10) as response:known=json.load(response)
 for dashboard in expected:
  if not dashboard.get('uid'):
   matches=[d['uid'] for d in known if d['title']==dashboard['title']]
   assert len(matches)==1, 'Cannot identify legacy dashboard: '+dashboard['title']
   dashboard['uid']=matches[0]
 for _ in range(90):
  pending=[]
  for dashboard in expected:
   try:
    request=urllib.request.Request(urls['grafana']+'/api/dashboards/uid/'+dashboard['uid'],headers=auth)
    with urllib.request.urlopen(request,timeout=10) as response:actual=json.load(response)['dashboard']
    if fingerprint(actual)!=fingerprint(dashboard):pending.append(dashboard['uid'])
   except urllib.error.HTTPError as error:
    if error.code!=404:raise
    pending.append(dashboard['uid'])
  if not pending:break
  time.sleep(2)
 else:raise RuntimeError('Dashboard provisioning did not converge: '+json.dumps(pending))
 result['dashboards_current']=[d['uid'] for d in expected]

 result['pvc']=[{'name':p['metadata']['name'],'phase':p['status']['phase']} for p in json.loads(kubectl('get','pvc','-n','monitoring','-o','json'))['items']]
 (base/'verified.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
else:raise ValueError(phase)
