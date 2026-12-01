"""Fall-through chain: queue the next passes from inside the run that just finished.

1. This lane: again while the pass built something; when nothing was left to build, its next_lane; else stop.
2. Dependent lanes: a lane may declare `wait_for` (sources). When every one of them is published in the lane
   repo, that lane is triggered once for that set of versions (state in artifacts/lane-triggers.json), and only
   if it has no run queued or running. Wait lists come from the live dictionary, so a running pass sees new ones.
Same pipeline, ref and commit, so every pass records which version ran.
"""
import fcntl, hashlib, json, os, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, '/app')
from services.automation_runs import append_event, get_run, load_runs
from services.pipeline_catalog import pipeline_by_id, resolve_pipeline_dictionary

run = get_run(os.environ['BKC_RUN_ID'])
inputs = dict(run['extra'].get('request_payload', {}).get('inputs', {}))
lane = inputs.get('lane', '')
snap = Path('/app/dictionaries/artifacts') / run['id'] / 'pipeline-snapshot' / 'values.json'   # the run's own version
values = json.loads(snap.read_text())['values'] if snap.exists() else \
    resolve_pipeline_dictionary(pipeline_by_id('debian-cross-build'), run_inputs=inputs)['values']
live = resolve_pipeline_dictionary(pipeline_by_id('debian-cross-build'), run_inputs=inputs)['values']
cfg = values['lanes'].get(lane, {})
say = lambda m: (append_event(run['id'], 'info', 'next', m), print(m))


def trigger(target_lane, why):
    cmd = ['python3', '/app/bkc_cli.py', 'trigger-pipeline', '--pipeline-id', 'debian-cross-build', '--ref', run['ref'],
           '--commit', run['commit'], '--notes', f'chain: {why} (after {run["id"][:8]})']
    for k, v in {**inputs, 'lane': target_lane}.items():
        cmd += ['--input', f'{k}={v}']
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    say(f'{lane} -> {target_lane}: {why}; ' + (out.stdout.strip().splitlines() or ['no output'])[0][:200])
    return out.returncode


def lane_active(target_lane):
    return any(r.get('workflow') == 'debian-cross-build' and r.get('status') in ('queued', 'running')
               and r.get('id') != run['id']
               and r.get('extra', {}).get('request_payload', {}).get('inputs', {}).get('lane') == target_lane
               for r in load_runs())


def published_sources():
    t = live['target']
    ssh = ['ssh', '-i', t['key'], '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
           '-o', 'UserKnownHostsFile=' + t['known_hosts'], '-o', 'ConnectTimeout=10', t['ssh']]
    pk = f"{live['lane_root']}/repo/dists/tabor-lane/main/binary-{live['debian']['host_arch']}/Packages"
    text = subprocess.run(ssh + [f'cat {pk}'], capture_output=True, text=True, timeout=60).stdout
    srcs = {}
    for block in text.split('\n\n'):
        f = dict(re.findall(r'^([A-Za-z-]+): (.*)$', block, re.M))
        if 'Package' in f:
            srcs[(f.get('Source') or f['Package']).split()[0]] = f['Version']
    return srcs


rc = 0
# 1. this lane
if cfg.get('chain'):
    art = Path('/app/dictionaries/artifacts') / run['id']
    load = lambda st: json.loads((art / st / 'result.json').read_text())['summary'] if (art / st / 'result.json').exists() else {}
    built = load('build-targets').get('built', []) + load('build-producers').get('built', [])
    complete = load('payload').get('lane_complete', False)
    if built:
        rc = trigger(lane, f'{len(set(built))} sources built this pass')
    elif complete and cfg.get('next_lane'):
        rc = trigger(cfg['next_lane'], f'{lane} complete')
    else:
        say(f'{lane}: chain stops ({"lane complete" if complete else "no progress"}); see blocked and triage')
else:
    say(f'{lane}: not a chain lane')

# 2. dependent lanes whose wait_for is now published
waiting = {n: c['wait_for'] for n, c in live['lanes'].items() if c.get('wait_for')}
if waiting:
    pub = published_sources()
    state_path = Path('/app/dictionaries/artifacts/lane-triggers.json')
    with open(str(state_path) + '.lock', 'a+') as lk:
        fcntl.flock(lk.fileno(), fcntl.LOCK_EX)
        state = json.loads(state_path.read_text()) if state_path.exists() else {}
        for target_lane, need in sorted(waiting.items()):
            missing = [s for s in need if s not in pub]
            if missing:
                say(f'{target_lane} waits for: {", ".join(missing)}')
                continue
            key = hashlib.sha1(json.dumps({s: pub[s] for s in sorted(need)}).encode()).hexdigest()[:16]
            if state.get(target_lane) == key:
                continue                                    # already fired for these versions
            if lane_active(target_lane):
                say(f'{target_lane}: ready ({", ".join(need)}) but a run is active; it will see them')
                continue
            rc = trigger(target_lane, 'published ' + ', '.join(f'{s} {pub[s]}' for s in need)) or rc
            state[target_lane] = key
        state_path.write_text(json.dumps(state, indent=1) + '\n')
sys.exit(rc)
