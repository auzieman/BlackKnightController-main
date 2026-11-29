"""BKC adapter to the maintained Forge Docker replay; no replacement solver."""
import hashlib,json,os,re,shlex,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
# Inventory is the safe default and is recorded as a normal BKC run.
if os.environ.get('BKC_INPUT_MODE','inventory')=='inventory':
 stage=sys.argv[1]
 if stage=='preflight':
  cfg=json.loads((root/'inventory-config.json').read_text())
  ssh=['ssh','-i','/app/keys/bkc_id_rsa','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
       '-o','UserKnownHostsFile='+str(root/'known_hosts'),'-o','ConnectTimeout=10',cfg['host'],'python3 -']
  result=subprocess.run(ssh,input=(root/'scripts/inventory.py').read_text(),text=True,capture_output=True,timeout=180)
  if result.returncode: raise RuntimeError(result.stderr)
  report=json.loads(result.stdout)
  dest=root/'artifacts'/os.environ['BKC_RUN_ID'];dest.mkdir(parents=True,exist_ok=True)
  (dest/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')
  print(json.dumps({'host':report['host'],'successful_receipts':report['successful_receipts'],
   'retained_candidates':{k:len(v) for k,v in report['retained_candidates'].items()},
   'active_archive_links':report['active_archive_links'],'build_dispatch':report['build_dispatch'],
   'report':str(dest/'inventory.json')},indent=2))
 else: print('Inventory mode: '+stage+' skipped; no build or promotion requested')
 raise SystemExit(0)
raise SystemExit('Build dispatch disabled until shared active repository, source outputs and closure gate are wired')
