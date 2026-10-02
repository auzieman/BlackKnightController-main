import unittest
from datetime import datetime, timezone
from services import kubernetes_inventory as mod

class InventoryTests(unittest.TestCase):
 def test_cluster_isolation_and_relationships(self):
  objects=[dict(uid='ns',kind='Namespace',name='apps',namespace='',facts={}),dict(uid='pod',kind='Pod',name='web',namespace='apps',facts={'nodeName':'node','claims':['data']},owners=[{'uid':'owner'}]),dict(uid='node',kind='Node',name='node',namespace='',facts={}),dict(uid='pvc',kind='PersistentVolumeClaim',name='data',namespace='apps',facts={'volumeName':'pv'}),dict(uid='pv',kind='PersistentVolume',name='pv',namespace='',facts={}),dict(uid='owner',kind='Deployment',name='web',namespace='apps',facts={})]
  clusters=[dict(id=c,platform='kubernetes',captured_at=datetime.now(timezone.utc).isoformat(),objects=objects) for c in ['a','b']]
  graph={'nodes':{},'edges':[]}
  def add(g,r):self.assertNotIn(r['id'],g['nodes']);g['nodes'][r['id']]=r
  def edge(g,s,t,d):
   if s in g['nodes'] and d in g['nodes']:g['edges'].append((s,t,d))
  mod.add_inventory(graph,add,edge,{'clusters':clusters})
  self.assertEqual(len(graph['nodes']),14)
  self.assertIn(('kube:a:pod','mounts','kube:a:pvc'),graph['edges'])
  self.assertIn(('kube:b:pod','runs_on','kube:b:node'),graph['edges'])
  self.assertIn(('kube:a:owner','owns','kube:a:pod'),graph['edges'])
  self.assertTrue(all(s.split(':')[1]==d.split(':')[1] for s,t,d in graph['edges']))
 def test_old_snapshot_is_stale_including_objects(self):
  nodes=[]
  obj=dict(uid='node',kind='Node',name='node',namespace='',facts={},conditions=[{'type':'Ready','status':'True'}])
  cluster=dict(id='a',platform='kubernetes',captured_at='2020-01-01T00:00:00+00:00',objects=[obj])
  mod.add_inventory({},lambda g,r:nodes.append(r),lambda *a:None,{'clusters':[cluster]})
  self.assertEqual([n['state'] for n in nodes],['stale','stale'])
 def test_workbench_roots_survive_cap_and_expand_all_objects(self):
  objects=[dict(uid='ns',kind='Namespace',name='apps',namespace='',facts={}),dict(uid='pod',kind='Service',name='web',namespace='apps',facts={'type':'ClusterIP'}),dict(uid='node',kind='Node',name='node',namespace='',facts={})]
  cluster=dict(id='okd-server2',platform='openshift',captured_at=datetime.now(timezone.utc).isoformat(),objects=objects)
  graph={'resources':[],'relationships':[]}
  def add(g,r):g['resources'].append(r)
  def edge(g,s,t,d):g['relationships'].append(dict(source_id=s,type=t,target_id=d))
  mod.add_inventory(graph,add,edge,{'clusters':[cluster]})
  payload=mod.project_workbench(graph,{'nodes':[{'data':{'id':str(i)}} for i in range(140)],'edges':[]})
  self.assertIn('kube:okd-server2:cluster',[n['data']['id'] for n in payload['nodes']])
  reached={'kube:okd-server2:cluster'}
  for _ in range(5):
   for rid in list(reached):reached.update(n['id'] for n in payload['inventoryPacks'].get(rid,{}).get('nodes',[]))
  self.assertTrue({r['id'] for r in graph['resources']}.issubset(reached))
 def test_empty_inventory_adds_no_resources(self):
  g={'n':[]};mod.add_inventory(g,lambda g,r:g['n'].append(r),lambda *a:None,{'clusters':[]});self.assertEqual(g['n'],[])
if __name__=='__main__':unittest.main()
