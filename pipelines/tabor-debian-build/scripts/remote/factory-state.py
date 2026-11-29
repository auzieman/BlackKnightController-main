# Remote payload (R730, read-only). factory.py prepends PLAN and FACTORY.
import glob, json, re, shutil, socket, subprocess
from pathlib import Path

plan = json.loads(PLAN)['factory']
base = Path(FACTORY)
failures = []
if socket.gethostname() != 'r730-trixie' or not (base / 'work').is_dir():
    raise SystemExit('Wrong build host or factory root; no action taken')


def stanzas(path):
    out = {}
    for block in path.read_text(errors='replace').split('\n\n'):
        m = re.search(r'^Package: (\S+)$', block, re.M)
        v = re.search(r'^Version: (\S+)$', block, re.M)
        if m and v:
            out.setdefault(m.group(1), []).append(v.group(1))
    return out


# 1. Last tetris state per selected tag, plus the audit receipt inputs (recovers the invocation).
tetris = {}
for tag in plan['tetris_tags']:
    d = base / 'work' / f'tetris-{tag}'
    if not (d / 'state.json').is_file():
        failures.append(f'missing tetris state {d}')
        continue
    s = json.loads((d / 'state.json').read_text())
    audits = sorted(base.glob(f'work/tetris-{tag}-r*-audit'))
    receipt = {}
    if audits and (audits[-1] / 'receipt.json').is_file():
        r = json.loads((audits[-1] / 'receipt.json').read_text())
        receipt = {k: r[k] for k in r if k in ('inputs', 'project', 'prepared', 'prepared_sources', 'registry',
                                                 'sources', 'native_audit', 'command', 'argv', 'build_profiles',
                                                 'commands', 'unprepared_patched_sources', 'requested_sources',
                                                 'missing_sources', 'build_mode', 'status')}
        receipt['keys'] = sorted(r)
    journal = subprocess.run(['journalctl', '--no-pager', '-o', 'short-iso', '--since', '-10d',
                              '-g', re.escape(tag)],
                             capture_output=True, text=True, timeout=600).stdout
    started = [l for l in journal.splitlines() if 'tetris.py' in l and '--tag' in l][:3]
    prefix = tag.rsplit('-', 1)[0]
    submissions = sorted(str(x.relative_to(base)) for x in base.glob(f'submissions/*{prefix}*')
                         if (x / 'prepared-sources.json').is_file())
    if not started:
        failures.append(f'no journal invocation for tabor-tetris-{tag}')
    tetris[tag] = {'invocation': started, 'submissions': submissions, 'targets': s['targets'], 'producers': s['producers'], 'done': s['done'],
                   'rounds': len(s['rounds']),
                   'blocked': {k: b['class'] for k, b in s['blocked'].items()},
                   'last_audit': str(audits[-1]) if audits else None, 'audit_receipt': receipt}

# 2. Audit pool vs the pool sbuild actually installs from, for the probe binaries.
pools = {}
for rel in plan['audits']:
    a = base / rel
    try:
        spe = stanzas(a / 'SpePackages')
        artifacts = json.loads((a / 'build-pool-artifacts.json').read_text())
    except OSError as exc:
        failures.append(f'{rel}: {exc}')
        continue
    flat = json.dumps(artifacts)
    probe = {}
    for b in plan['installability_probe']:
        vers = spe.get(b, [])
        probe[b] = {'audit_versions': vers,
                    'in_build_pool': [v for v in vers if f'{b}_{v.split(":")[-1]}_' in flat]}
    pools[rel] = {'build_pool_entries': len(artifacts),
                  'build_pool_sample': artifacts[0] if isinstance(artifacts, list) and artifacts else None,
                  'probe': probe}
    tool = shutil.which('dose-debcheck')
    if not tool:
        failures.append('dose-debcheck missing; run the tools stage first')
        continue
    dose = subprocess.run([tool, '--deb-native-arch=powerpcspe', '--deb-foreign-archs=amd64',
                           '--failures', '--explain',
                           '--checkonly', ','.join(b + ':powerpcspe' for b in plan['installability_probe']),
                           str(a / 'SpePackages'), str(a / 'NativePackages')],
                          capture_output=True, text=True, timeout=900)
    pools[rel].update({'dose_debcheck_rc': dose.returncode,
                       'dose_debcheck': (dose.stdout or dose.stderr)[-6000:]})

# 3. Retained outputs for each producer's key binary (built-not-published check).
retained = {}
for src, binary in plan['producer_binaries'].items():
    hits = sorted(glob.glob(str(base / 'work' / '*' / f'{binary}_*_powerpcspe.deb')) +
                  glob.glob(str(base / 'work' / '*' / f'{binary}_*_all.deb')))
    retained[src] = {'binary': binary, 'count': len(hits), 'latest': hits[-5:]}

print(json.dumps({
    'host': socket.gethostname(), 'mutation': False,
    'contract_ok': not failures, 'contract_failures': failures,
    'summary': {'tetris': {t: {'done': v['done'], 'blocked': v['blocked']} for t, v in tetris.items()},
                'probe': {r: v['probe'] for r, v in pools.items()},
                'retained_producers': {k: v['count'] for k, v in retained.items()}},
    'tetris': tetris, 'pools': pools, 'retained': retained}, indent=1))
