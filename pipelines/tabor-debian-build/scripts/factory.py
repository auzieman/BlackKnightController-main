"""BKC stage adapter for the R730 factory: ship a remote probe over ssh, keep its report on the run.

Usage: factory.py <stage>. Each stage's remote payload lives in remote/<stage>.py and prints one JSON
document. The stage fails when the payload fails or reports contract_ok false.
"""
import json, os, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
run = os.environ['BKC_RUN_ID']
stage = sys.argv[1]
sys.path.insert(0, '/app')
from services.pipeline_catalog import pipeline_by_id, resolve_pipeline_dictionary
resolved = resolve_pipeline_dictionary(pipeline_by_id('tabor-debian-build'))
if resolved['missing']:
    raise SystemExit(f'dictionary values missing: {resolved["missing"]}')
cfg = resolved['values']
payload = (root / 'scripts' / 'remote' / f'{stage}.py').read_text()
plan = json.loads((root / 'build-plan.json').read_text())
inputs = {k[len('BKC_INPUT_'):].lower(): v for k, v in os.environ.items() if k.startswith('BKC_INPUT_')}
header = ('PLAN = ' + repr(json.dumps(plan)) + '\nFACTORY = ' + repr(cfg['factory_root']) +
          '\nINPUTS = ' + repr(json.dumps(inputs)) + '\nRUN_ID = ' + repr(run) + '\n')
if stage == 'submit':
    import base64, hashlib, io, tarfile
    manifest = json.loads((root / 'overlay.json').read_text())
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w') as tar:
        for rel, digest in manifest['files'].items():
            f = root / 'overlay' / rel
            if hashlib.sha256(f.read_bytes()).hexdigest() != digest:
                raise SystemExit(f'overlay file {rel} does not match overlay.json')
            tar.add(f, arcname=rel)
    header += ('OVERLAY_MANIFEST = ' + repr(json.dumps(manifest)) +
               '\nOVERLAY_TAR = ' + repr(base64.b64encode(buf.getvalue()).decode()) + '\n')
ssh = ['ssh', '-i', '/app/keys/bkc_id_rsa', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
       '-o', 'UserKnownHostsFile=' + cfg['known_hosts'], '-o', 'ConnectTimeout=10', cfg['build_host'], 'python3 -']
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

from services.automation_runs import update_run


def attach(r):
    r.setdefault('artifacts', {})[stage] = str(path)
    return r


update_run(run, attach)
print(json.dumps(report.get('summary', report), indent=2)[-5500:])
if not report.get('contract_ok'):
    raise SystemExit(f'{stage}: contract failed: ' + '; '.join(report.get('contract_failures', [])))
