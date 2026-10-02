"""Sanitized, multi-cluster inventory for the resource workbench."""
from datetime import datetime, timezone
import json

KINDS = {'Node':'kubernetes-node','Namespace':'namespace','Pod':'pod','Service':'service','Route':'route','Ingress':'route','PersistentVolume':'volume','PersistentVolumeClaim':'volume-claim','StorageClass':'storage-class','VirtualMachine':'vm','VirtualMachineInstance':'vm-instance','ClusterOperator':'operator','ClusterVersion':'operator'}

def load_inventory():
    from services.integration_store import get_kubernetes_snapshot_path
    path = get_kubernetes_snapshot_path().with_name('kubernetes_inventory.json')
    if not path.exists():
        return {'clusters': []}
    return json.loads(path.read_text())

def add_inventory(graph, add_resource, add_relationship, inventory=None):
    for cluster in (inventory if inventory is not None else load_inventory()).get('clusters', []):
        prefix = 'kube:' + cluster['id'] + ':'
        root = prefix + 'cluster'
        captured = cluster['captured_at']
        stale = (datetime.now(timezone.utc)-datetime.fromisoformat(captured)).total_seconds() > 86400
        add_resource(graph, {'id':root,'kind':'cluster','name':cluster['id'],'state':'stale' if stale else 'observed','sources':['kubernetes inventory'],'facts':{'platform':cluster['platform'],'captured at':captured,'inventory freshness':'older than 24h' if stale else 'recent snapshot'},'summary':f"{cluster['platform']} · {len(cluster['objects'])} discovered resources"})
        indexes = {(o['kind'],o['namespace'],o['name']):prefix+o['uid'] for o in cluster['objects']}
        for obj in cluster['objects']:
            state = obj['facts'].get('phase') or obj['facts'].get('printableStatus') or 'observed'
            conditions = {c['type']:c.get('status') for c in obj.get('conditions',[])}
            if 'Ready' in conditions:state='ready' if conditions['Ready']=='True' else 'not ready'
            if conditions.get('Degraded')=='True':state='degraded'
            add_resource(graph, {'id':prefix+obj['uid'],'kind':KINDS.get(obj['kind'],'workload'),'name':obj['name'],'state':'stale' if stale else state,'sources':['kubernetes inventory'],'summary':f"{cluster['id']} / {obj['namespace'] or 'cluster-scoped'} / {obj['kind']}",'facts':dict(obj['facts'],cluster=cluster['id'],namespace=obj['namespace'],**{'resource kind':obj['kind'],'captured at':captured,'inventory source':cluster['platform'],'parent':obj['namespace'] or cluster['id'],'owner':obj.get('labels',{}).get('app.kubernetes.io/part-of','')}),'sections':{'labels':obj.get('labels',{}),'conditions':{c['type']:c.get('status','') + (' · '+c['reason'] if c.get('reason') else '') for c in obj.get('conditions',[])}},'raw':{'uid':obj['uid']}})
        for obj in cluster['objects']:
            rid=prefix+obj['uid']; ns=obj['namespace'];facts=obj['facts']
            parent=indexes.get(('Namespace','',ns),root)
            add_relationship(graph,parent,'contains',rid)
            for owner in obj.get('owners',[]):add_relationship(graph,prefix+owner['uid'],'owns',rid)
            if facts.get('nodeName'):add_relationship(graph,rid,'runs_on',indexes.get(('Node','',facts['nodeName']),''))
            for claim in facts.get('claims',[]):add_relationship(graph,rid,'mounts',indexes.get(('PersistentVolumeClaim',ns,claim),''))
            if facts.get('volumeName'):add_relationship(graph,rid,'bound_to',indexes.get(('PersistentVolume','',facts['volumeName']),''))
            if facts.get('storageClassName'):add_relationship(graph,rid,'provisioned_by',indexes.get(('StorageClass','',facts['storageClassName']),''))
            if facts.get('backend'):add_relationship(graph,rid,'routes_to',indexes.get(('Service',ns,facts['backend']),''))


def project_workbench(graph, elements):
    """Expose every inventoried object through bounded, inventory-backed expansion."""
    resources = {r['id']: r for r in graph['resources'] if 'kubernetes inventory' in r.get('sources', [])}
    packs = {}
    def data(r):
        kind = r['kind']
        style = {'namespace':'stack', 'kubernetes-node':'host', 'pod':'container', 'workload':'container', 'volume':'service', 'volume-claim':'service', 'storage-class':'service'}.get(kind, kind)
        return dict(r['facts'], id=r['id'], label=r['name'], type=style, kind=kind, status=r['state'], inventory=True, resourceType=r['facts'].get('type', kind))
    def pack(rid, children, relations=None):
        packs[rid] = {'summary':'Collected cluster inventory; expand a resource to inspect its children.', 'nodes':children, 'edges':relations or [[rid,c['id'],'contains'] for c in children], 'layout':{'mode':'ownershipGrid','direction':'right','distance':270,'columns':4,'cellWidth':165,'cellHeight':110,'preserveAncestors':True}}
    for i, root in enumerate(r for r in resources.values() if r['kind']=='cluster'):
        rid=root['id'];cluster=root['name']
        children=[r for r in resources.values() if r.get('facts',{}).get('cluster')==cluster]
        groups={key:[] for key in ['Nodes','Projects','System projects','Storage','Operators']}
        for r in children:
            k=r['kind']
            if k=='kubernetes-node':groups['Nodes'].append(data(r))
            elif k=='namespace':groups['System projects' if r['name'].startswith(('openshift','kube-')) else 'Projects'].append(data(r))
            elif k in ('volume','storage-class'):groups['Storage'].append(data(r))
            elif k=='operator':groups['Operators'].append(data(r))
        summaries=[]
        for name,items in groups.items():
            if not items:continue
            gid=rid+':'+name.lower().replace(' ','-')
            summaries.append({'id':gid,'label':f'{name} ({len(items)})','type':'stack','kind':'inventory-group','inventory':True,'cluster':cluster,'status':root['state']})
            pack(gid,sorted(items,key=lambda r:r['label']))
        pack(rid,summaries)
        initial=data(root);initial['label']='Server2 OKD' if cluster=='okd-server2' else 'Edge Kubernetes'
        elements['nodes']=[n for n in elements['nodes'] if n['data']['id']!=rid]
        elements['nodes'].append({'data':initial,'position':{'x':1210,'y':180+i*350}})
    relations=graph.get('relationships',[])
    for rid,r in resources.items():
        if r['kind']=='cluster':continue
        links=[e for e in relations if e['source_id']==rid and e['target_id'] in resources]
        # Node placement is recorded pod -> node; make it expandable in either direction.
        if r['kind']=='kubernetes-node':links += [e for e in relations if e['target_id']==rid and e['type']=='runs_on' and e['source_id'] in resources]
        ids={e['target_id'] if e['source_id']==rid else e['source_id'] for e in links}
        if ids:pack(rid,[data(resources[c]) for c in sorted(ids)],[[e['source_id'],e['target_id'],e['type']] for e in links])
    elements['inventoryPacks']=packs
    return elements
