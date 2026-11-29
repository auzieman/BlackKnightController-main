"""BKC stage adapter for the R730 factory: ship a remote probe over ssh, keep its report on the run.

Usage: factory.py <stage>. Each stage's remote payload lives in remote/<stage>.py and prints one JSON
document. The stage fails when the payload fails or reports contract_ok false.
"""
import json, os, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
run = os.environ['BKC_RUN_ID']
stage = sys.argv[1]
cfg = json.loads((root / 'inventory-config.json').read_text())
payload = (root / 'scripts' / 'remote' / f'{stage}.py').read_text()
plan = json.loads((root / 'build-plan.json').read_text())
header = 'PLAN = ' + repr(json.dumps(plan)) + '\nFACTORY = ' + repr(cfg['factory']) + '\n'
ssh = ['ssh', '-i', '/app/keys/bkc_id_rsa', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
       '-o', 'UserKnownHostsFile=' + str(root / 'known_hosts'), '-o', 'ConnectTimeout=10', cfg['host'], 'python3 -']
result = subprocess.run(ssh, input=header + payload, text=True, capture_output=True,
                        timeout=int(os.environ.get('BKC_STAGE_TIMEOUT', '3400')))
dest = Path('/app/dictionaries/artifacts') / run
dest.mkdir(parents=True, exist_ok=True)
(dest / f'{stage}.stderr').write_text(result.stderr)
if result.returncode:
    print(result.stderr[-3000:])
    raise SystemExit(f'{stage}: remote payload failed with exit {result.returncode}')
report = json.loads(result.stdout)
path = dest / f'{stage}.json'
path.write_text(json.dumps(report, indent=2) + '\n')

sys.path.insert(0, '/app')
from services.automation_runs import update_run


def attach(r):
    r.setdefault('artifacts', {})[stage] = str(path)
    return r


update_run(run, attach)
print(json.dumps(report.get('summary', report), indent=2)[-5500:])
if not report.get('contract_ok'):
    raise SystemExit(f'{stage}: contract failed: ' + '; '.join(report.get('contract_failures', [])))
