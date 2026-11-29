# Remote payload (R730). factory.py prepends PLAN, FACTORY, INPUTS, RUN_ID, OVERLAY_MANIFEST, OVERLAY_TAR.
# Clone the reviewed submission, apply the sha-pinned toolchain overlay, merge prepared maps. No build.
import base64, hashlib, io, json, shutil, socket, subprocess, tarfile
from pathlib import Path

plan = json.loads(PLAN)['factory']['submit']
inputs = json.loads(INPUTS)
manifest = json.loads(OVERLAY_MANIFEST)
base = Path(FACTORY)
failures = []
if socket.gethostname() != 'r730-trixie':
    raise SystemExit('Wrong build host; no action taken')
tag = inputs.get('tag') or plan['tag']
dest = base / 'submissions' / tag
if dest.exists():
    raise SystemExit(f'{dest} already exists; submissions are immutable, choose a new tag')
src = base / plan['clone_from']
for p in [src / 'project', *[base / m for m in plan['merge_prepared']]]:
    if not p.exists():
        raise SystemExit(f'missing input {p}')

# Merge prepared-source maps; the same source must point at the same receipt everywhere.
prepared = {}
for m in plan['merge_prepared']:
    for name, entry in json.loads((base / m).read_text()).items():
        chosen = plan.get('prepared_precedence', {}).get(name)
        if chosen:
            if m == chosen:
                prepared[name] = entry
            continue
        if name in prepared and prepared[name] != entry:
            failures.append(f'prepared map conflict for {name}')
        prepared.setdefault(name, entry)
for name, m in plan.get('prepared_precedence', {}).items():
    if name not in prepared:
        failures.append(f'precedence source {m} has no {name}')
for name, entry in prepared.items():
    r = base / entry['receipt']
    if not r.is_file() or hashlib.sha256(r.read_bytes()).hexdigest() != entry['receipt_sha256']:
        failures.append(f'prepared receipt changed or missing for {name}')
if failures:
    print(json.dumps({'contract_ok': False, 'contract_failures': failures, 'mutation': False}))
    raise SystemExit(0)

dest.mkdir(parents=True)
subprocess.run(['cp', '-a', '--reflink=auto', str(src / 'project'), str(dest / 'project')], check=True)
with tarfile.open(fileobj=io.BytesIO(base64.b64decode(OVERLAY_TAR))) as tar:
    tar.extractall(dest / 'project', filter='data')
for rel, digest in manifest['files'].items():
    if hashlib.sha256((dest / 'project' / rel).read_bytes()).hexdigest() != digest:
        failures.append(f'overlay {rel} hash mismatch after extract')
(dest / 'prepared-sources.json').write_text(json.dumps(prepared, indent=2) + '\n')
receipt = {'status': 'submission-prepared-not-built', 'bkc_run': RUN_ID, 'cloned_from': plan['clone_from'],
           'overlay': {k: manifest[k] for k in ('repo', 'branch', 'commit', 'base_commit')},
           'overlay_files': manifest['files'], 'prepared_merged_from': plan['merge_prepared'],
           'prepared_sources': len(prepared)}
(dest / 'bkc-submission.json').write_text(json.dumps(receipt, indent=2) + '\n')
subprocess.run(['chown', '-R', '--reference', str(src), str(dest)], check=False)
driver = src / 'driver-reviewed.py'
native_lines = [l.strip() for l in driver.read_text().splitlines() if 'native' in l][:6] if driver.is_file() else []
print(json.dumps({'contract_ok': not failures, 'contract_failures': failures, 'mutation': True,
                  'summary': {'submission': str(dest.relative_to(base)), **{k: receipt[k] for k in
                              ('cloned_from', 'overlay', 'prepared_sources')},
                              'mate_driver_native_lines': native_lines}}, indent=1))
