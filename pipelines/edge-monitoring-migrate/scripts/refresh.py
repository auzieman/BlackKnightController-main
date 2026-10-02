"""Repeatable telemetry config and plugin pre-init for both initial deploy and refresh."""
import json,shlex

def scrape_config(prom,cfg):
 jobs={'bkc-telegraf-hosts','rx-demo-okd-otel'}
 prom['scrape_configs']=[s for s in prom['scrape_configs'] if s['job_name'] not in jobs]
 prom['scrape_configs'].extend([
  {'job_name':'bkc-telegraf-hosts','scrape_interval':'15s','static_configs':[{'targets':[h['target']],'labels':{'cluster':h['cluster'],'host':h['hostname']}} for h in cfg['telegraf']['hosts']]},
  {'job_name':'rx-demo-okd-otel','scrape_interval':'15s','static_configs':[{'targets':['192.168.1.10:19095'],'labels':{'cluster':'okd-server2','namespace':'bkc-shared-services'}}]}
 ])
 for s in prom['scrape_configs']:
  if s['job_name']=='okd-server2':
   for metric in ['kube_pod_status_ready{namespace=~"bkc-.*"}','container_cpu_usage_seconds_total{namespace=~"bkc-.*",container!="",container!="POD"}','container_memory_working_set_bytes{namespace=~"bkc-.*",container!="",container!="POD"}','node_cpu_seconds_total','node_filesystem_avail_bytes','node_filesystem_size_bytes']:
    if metric not in s['params']['match[]']:s['params']['match[]'].append(metric)
 return prom

def plugin_init(cfg):
 lines=['set -eu','mkdir -p /var/lib/grafana/plugins']
 for name,version in cfg['grafana_plugins'].items():
  path='/var/lib/grafana/plugins/'+name+'/plugin.json'
  archive='/var/lib/grafana/bkc-plugin-cache/'+name+'-'+version+'.tar'
  lines.extend(['echo '+shlex.quote(cfg['grafana_plugin_archives'][name]+'  '+archive)+' | sha256sum -c -','if [ ! -f '+shlex.quote(path)+' ]; then', '  tar -xf '+shlex.quote(archive)+' -C /var/lib/grafana/plugins','fi',"grep -Eq "+shlex.quote('"version"[[:space:]]*:[[:space:]]*"'+version.replace('.','\\.')+'"')+' '+shlex.quote(path)])
 return {'name':'grafana-plugins','image':cfg['services']['grafana']['image'],'command':['sh','-ec','\n'.join(lines)],'volumeMounts':[{'name':'data','mountPath':'/var/lib/grafana'}],'resources':{'requests':{'cpu':'50m','memory':'64Mi'},'limits':{'cpu':'500m','memory':'256Mi'}},'securityContext':{'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}}}
