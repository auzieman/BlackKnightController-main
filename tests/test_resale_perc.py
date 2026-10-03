"""Offline tests; never invoke a real controller utility."""
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'ops/lab-recovery/r630-trixie-7040'
JQ = os.environ.get('BKC_TEST_JQ', 'jq')
BASE = {'Controllers': [{'Command Status': {'Status': 'Success', 'Controller': 0}, 'Response Data': {
 'Basics': {'Model': 'PERC H730P Mini'}, 'Physical Drives': 1,
 'PD LIST': [{'EID:Slt': '32:0', 'Model': 'ST1200MM0088 ', 'Intf': 'SAS', 'Med': 'HDD', 'State': 'UGood'}], 'VD LIST': [{'DG/VD': '0/0'}]}}]}

class PercGuardTests(unittest.TestCase):
 def valid(self, data):
  return subprocess.run([JQ, '-e', '-f', str(SOURCE/'perc-guard.jq')], input=json.dumps(data), text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
 def test_expected(self):
  self.assertTrue(self.valid(BASE))
 def test_fail_closed(self):
  for field, value in [('Physical Drives', 2), ('PD LIST', []), ('Basics', {'Model': 'PERC H740'} )]:
   d=copy.deepcopy(BASE); d['Controllers'][0]['Response Data'][field]=value
   self.assertFalse(self.valid(d))
  for d in [{}, {'Controllers': []}, {'Controllers': BASE['Controllers']*2}]: self.assertFalse(self.valid(d))
  for field,value in [('State','UBad'),('Model','unexpected'),('EID:Slt','32:0;bad'),('Med','SSD')]:
   d=copy.deepcopy(BASE); d['Controllers'][0]['Response Data']['PD LIST'][0][field]=value
   self.assertFalse(self.valid(d))
  d=copy.deepcopy(BASE); d['Controllers'][0]['Command Status']['Status']='Failure'; self.assertFalse(self.valid(d))
 def test_hardware_checks_precede_prep(self):
  s=(SOURCE/'disk-guard.sh').read_text()
  for check in ['Wrong MAC', 'Wrong chassis model', 'Expected the reduced 16 GB R630']:
   self.assertLess(s.index(check),s.index('disks=$(list-devices disk)'))
 def test_standalone_refused(self):
  self.assertNotEqual(subprocess.run(['sh', str(SOURCE/'perc-prepare.sh')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode, 0)
 def test_mock_flow_and_no_mutations_on_bad_inventory(self):
  for bad in [False, True]:
   with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp); fixture=copy.deepcopy(BASE)
    fixture['Controllers'][0]['Response Data']['Physical Drives']=2 if bad else 1
    (p/'inventory.json').write_text(json.dumps(fixture))
    cli=p/'mock-perc'
    cli.write_text('''#!/usr/bin/env python3
import json,sys,pathlib
p=pathlib.Path(__file__).parent
a=sys.argv[1:-1]
with (p/'calls').open('a') as f:f.write(' '.join(a)+'\\n')
r=json.loads((p/'inventory.json').read_text())
if a==['/c0/fall','show']:r['Controllers'][0]['Response Data']={'Total foreign Drive Groups':1}
elif a==['/c0/fall','del']:pass
elif a==['/c0/vall','del','force']:
 r['Controllers'][0]['Response Data']['VD LIST']=[]
 (p/'inventory.json').write_text(json.dumps(r))
elif a==['/c0','set','jbod=on']:pass
elif a==['/c0/e32/s0','set','jbod']:
 r['Controllers'][0]['Response Data']['PD LIST'][0]['State']='JBOD'
 (p/'inventory.json').write_text(json.dumps(r))
elif a==['/c0/e32/s0','show','all']:r['Controllers'][0]['Response Data']={'details':{'SN':'TEST123 '}}
elif a!=['/call','show','all']:sys.exit(10)
print(json.dumps(r))
'''); cli.chmod(0o755)
    script=(SOURCE/'perc-prepare.sh').read_text().replace('/bkc-perc/perccli64',str(cli)).replace('/bkc-perc/jq',JQ).replace('/bkc-perc/perc-guard.jq',str(SOURCE/'perc-guard.jq')).replace('/tmp/bkc-perc',str(p/'receipt')).replace("udevadm settle",'true').replace('sleep 3','true')
    script='fail() { echo "$*" >&2; exit 1; }\nset -eu\n'+script
    result=subprocess.run(['sh','-c',script],capture_output=True,text=True)
    calls=(p/'calls').read_text()
    if bad:
     self.assertNotEqual(result.returncode,0); self.assertEqual(calls,'/call show all\n')
    else:
     self.assertEqual(result.returncode,0,result.stderr)
     self.assertIn('/c0/vall del force',calls); self.assertIn('/c0/fall del',calls); self.assertIn('/c0/e32/s0 set jbod',calls)

if __name__=='__main__':unittest.main()
