import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('lab_power',Path(__file__).parents[1]/'ops/lab-power.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)

def vm(policy=None):
 return {'metadata':{'name':'ollama','namespace':'ai-services','uid':'u1','resourceVersion':'7'},'spec':policy or {'runStrategy':'Always'}}

class PowerTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.state=Path(self.tmp.name)/'resume.json'
  self.patch=patch.object(p,'STATE',self.state);self.patch.start();self.addCleanup(self.patch.stop)
 def test_wrong_chassis_never_mutates(self):
  with patch.object(p,'identity',side_effect=AssertionError('wrong chassis')),patch.object(p,'oc') as oc:
   with self.assertRaises(AssertionError):p.stop()
   oc.assert_not_called();self.assertFalse(self.state.exists())
 def test_unmanaged_vmi_refuses_shutdown(self):
  with patch.object(p,'identity'),patch.object(p,'get',side_effect=[{'items':[vm()]},{'items':[{'metadata':{}}]}]),patch.object(p,'run') as run:
   with self.assertRaises(AssertionError):p.stop()
   run.assert_not_called();self.assertFalse(self.state.exists())
 def test_timeout_never_powers_host_off(self):
  inst={'metadata':{'ownerReferences':[{'uid':'u1'}]}}
  with patch.object(p,'identity'),patch.object(p,'get',side_effect=[{'items':[vm()]},{'items':[inst]},{'items':[inst]}]),patch.object(p,'set_policy'),patch.object(p.time,'monotonic',side_effect=[0,301]),patch.object(p,'run') as run:
   with self.assertRaises(RuntimeError):p.stop()
   run.assert_not_called();self.assertTrue(self.state.exists())
 def test_stop_saves_before_halting_and_powers_off_after_exit(self):
  def halt(v,policy):
   self.assertTrue(self.state.exists());self.assertEqual(policy,{'runStrategy':'Halted'})
  with patch.object(p,'identity'),patch.object(p,'get',side_effect=[{'items':[vm()]},{'items':[]},{'items':[]}]),patch.object(p,'set_policy',side_effect=halt),patch.object(p,'run') as run:
   p.stop();self.assertEqual(run.call_args_list[-1].args[0][-1],'poweroff')
  self.assertEqual(json.loads(self.state.read_text())['vms'][0]['policy'],{'runStrategy':'Always'})
 def test_restore_preserves_original_policy(self):
  p.save_state({'host_serial':'4XC6282','vms':[{'namespace':'ai-services','name':'ollama','uid':'u1','policy':{'running':True}}]})
  with patch.object(p,'identity'),patch.object(p,'control_ready'),patch.object(p,'mirror_ready'),patch.object(p,'get',return_value=vm({'runStrategy':'Halted'})),patch.object(p,'set_policy') as apply:
   p.restore();self.assertEqual(apply.call_args.args[1],{'running':True});self.assertFalse(self.state.exists())
 def test_restore_refuses_concurrent_policy_change(self):
  p.save_state({'host_serial':'4XC6282','vms':[{'namespace':'ai-services','name':'ollama','uid':'u1','policy':{'runStrategy':'Always'}}]})
  with patch.object(p,'identity'),patch.object(p,'control_ready'),patch.object(p,'mirror_ready'),patch.object(p,'get',return_value=vm({'runStrategy':'Manual'})),patch.object(p,'set_policy') as apply:
   with self.assertRaises(AssertionError):p.restore()
   apply.assert_not_called();self.assertTrue(self.state.exists())
 def test_status_reports_service_failure(self):
  with patch.object(p.sys,'argv',['lab-power.py','status']),patch.object(p,'ssh') as ssh,patch.object(p,'smoke',return_value=False):
   ssh.return_value.returncode=0;self.assertEqual(p.main(),1)
 def test_failed_start_does_not_claim_success(self):
  with patch.object(p.sys,'argv',['lab-power.py','start']),patch.object(p,'ssh') as ssh,patch.object(p,'smoke') as smoke:
   ssh.return_value.returncode=255;self.assertEqual(p.main(),255);smoke.assert_not_called()
if __name__=='__main__':unittest.main()
