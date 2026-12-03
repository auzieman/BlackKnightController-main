"""Fall-through chain: queue the next pass of a chain lane from inside the run that just finished.

Same lane again while the pass built something; when nothing was left to build, the lane's next_lane;
otherwise stop and say why. Same pipeline, ref and commit, so every pass records which version ran.
"""
import json, os, subprocess, sys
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
cfg = values['lanes'].get(lane, {})
say = lambda m: (append_event(run['id'], 'info', 'next', m), print(m))
if not cfg.get('chain'):
    say(f'{lane}: not a chain lane'); sys.exit(0)
art = Path('/app/dictionaries/artifacts') / run['id']
load = lambda st: json.loads((art / st / 'result.json').read_text())['summary'] if (art / st / 'result.json').exists() else {}
bt = load('build-targets')
bp = load('build-producers')
built = sorted(set(bt.get('built_this_pass', []) + bp.get('built_this_pass', [])))
not_built = {**bp.get('not_built', {}), **bt.get('not_built', {})}
complete = load('payload').get('lane_complete', False) or (not not_built and (bool(built) or bool(bt.get('built'))))
if built and not complete:
    nxt, why = lane, f'{len(built)} sources built this pass'
elif complete and cfg.get('next_lane'):
    nxt, why = cfg['next_lane'], f'{lane} complete'
else:
    say(f'{lane}: chain stops ({"lane complete" if complete else "no progress"}); see blocked and triage'); sys.exit(0)
# One pass per lane at a time: a chained pass and a manual trigger of the same lane share its builds dir
# and package view (t-mate-core 6e4549a7 ran beside f277fdea: misleading apt failures). A run counts as
# active only if updated within 3h, so a run that died unmarked cannot block the lane forever.
from datetime import datetime, timedelta, timezone
def _recent(r):
    try:
        return datetime.now(timezone.utc) - datetime.fromisoformat(r.get('updated_at', '')) < timedelta(hours=3)
    except ValueError:
        return False
busy = [r['id'][:8] for r in load_runs() if r['id'] != run['id'] and _recent(r)
        and r.get('status') in ('running', 'queued', 'planned', 'waiting-executor')
        and r.get('extra', {}).get('request_payload', {}).get('inputs', {}).get('lane') == nxt]
if busy:
    say(f'{lane} -> {nxt}: not queued, {nxt} already active ({", ".join(busy)}); {why}'); sys.exit(0)
cmd = ['python3', '/app/bkc_cli.py', 'trigger-pipeline', '--pipeline-id', 'debian-cross-build', '--ref', run['ref'],
       '--commit', run['commit'], '--notes', f'chain: {why} (after {run["id"][:8]})']
for k, v in {**inputs, 'lane': nxt}.items():
    cmd += ['--input', f'{k}={v}']
out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
say(f'{lane} -> {nxt}: {why}; ' + (out.stdout.strip().splitlines() or ['no output'])[0][:200])
sys.exit(out.returncode)
