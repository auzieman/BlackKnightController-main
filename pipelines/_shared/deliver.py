"""Generic BKC step deliverer (container_tamer pattern).

usage: deliver.py <pipeline-id> <stage>

Reads the stage's "templates" step list from the pipeline's executor.json. For each step it
renders IN_FILE (Jinja when it ends in .j2, otherwise copied as is), delivers it to OUT_FILE on the
dictionary's target, sets exec (RUN_SCRIPT) or static permissions, runs it with SHELL in RUN_DIR
with ARGS, and keeps the output as a run artifact. A step with CAPTURE "json" must report
contract_ok. Values come from the resolved pipeline dictionary, executor "vars" and run inputs.

The deliverer owns the lifetime of what it starts. Each step runs on the target as its own process
group (setsid, pidfile under /tmp/bkc-<run>/) with BKC_RUN_ID exported; containers a step starts
carry --label bkc.run=$BKC_RUN_ID. On the stage deadline (stage timeout minus a margin, so it fires
before the executor's kill), on failure or on SIGTERM, the group and the labelled containers are reaped.
"""
import json, os, shlex, shutil, signal, subprocess, sys, time
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, StrictUndefined

sys.path.insert(0, '/app')
from services.automation_runs import append_event, update_run
from services.pipeline_catalog import pipeline_by_id, resolve_pipeline_dictionary

pipeline_id, stage_name = sys.argv[1], sys.argv[2]
run = os.environ['BKC_RUN_ID']
inputs = {k[len('BKC_INPUT_'):].lower(): v for k, v in os.environ.items() if k.startswith('BKC_INPUT_')}
# A run renders every stage from the pipeline folder and dictionary values as they were at its first stage:
# deploys never change a run in flight (worker pool), and the run's recorded commit stays true.
snapshot = Path('/app/dictionaries/artifacts') / run / 'pipeline-snapshot'
if not (snapshot / 'values.json').exists():
    resolved = resolve_pipeline_dictionary(pipeline_by_id(pipeline_id), run_inputs=inputs)
    if resolved['missing']:
        raise SystemExit(f'missing required inputs: {resolved["missing"]}')
    shutil.copytree(Path('/app/runtime/pipelines') / pipeline_id, snapshot / 'pipeline', dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('__pycache__', 'memory'))
    (snapshot / 'values.json').write_text(json.dumps({'values': resolved['values'], 'layers': resolved['layers']}, indent=1))
    append_event(run, 'info', stage_name, f'pipeline snapshot taken for this run ({snapshot})')
resolved = json.loads((snapshot / 'values.json').read_text())
folder = snapshot / 'pipeline'
executor = json.loads((folder / 'executor.json').read_text())
stage = next(s for s in executor['stage_plan'] if s['name'] == stage_name)

env = Environment(loader=FileSystemLoader(str(folder)), undefined=StrictUndefined, keep_trailing_newline=True)
ctx = {**resolved['values'], 'inputs': inputs, 'run_id': run, 'stage': stage_name}
for key, value in executor.get('vars', {}).items():
    ctx[key] = env.from_string(value).render(**ctx)
render = lambda v: env.from_string(v).render(**ctx) if isinstance(v, str) else v

t = ctx['target']
ssh = ['ssh', '-i', t['key'], '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
       '-o', 'UserKnownHostsFile=' + t['known_hosts'], '-o', 'ConnectTimeout=10', t['ssh']]
artifacts = Path('/app/dictionaries/artifacts') / run / stage_name
artifacts.mkdir(parents=True, exist_ok=True)
(artifacts / 'context-keys.json').write_text(json.dumps({'layers': resolved['layers'], 'vars': list(executor.get('vars', {}))}, indent=1))

deadline = time.monotonic() + max(60, int(stage.get('timeout', 1800)) - 90)
pidfile = f'/tmp/bkc-{run}/{stage_name}.pid'
REAP = (f'pg=$(cat {pidfile} 2>/dev/null); if [ -n "$pg" ]; then kill -TERM -- -$pg 2>/dev/null; sleep 5; '
        f'kill -KILL -- -$pg 2>/dev/null; fi; rm -f {pidfile}; '
        f'ids=$(docker ps -q --filter label=bkc.run={run} 2>/dev/null); [ -z "$ids" ] || docker rm -f $ids; true')
def reap(why):
    r = subprocess.run(ssh + [REAP], capture_output=True, text=True, timeout=120)
    append_event(run, 'error', stage_name, f'reaped remote work ({why}): {r.stdout.strip() or "process group stopped"}'[:500])
def on_term(signum, frame):
    reap(f'signal {signum}'); raise SystemExit(f'stage {stage_name} terminated by signal {signum}')
signal.signal(signal.SIGTERM, on_term)

result = None
for i, step in enumerate(stage['templates']):
    src, out = step['IN_FILE'], render(step['OUT_FILE'])
    content = env.get_template(src).render(**ctx).encode() if src.endswith('.j2') else (folder / src).read_bytes()
    (artifacts / f'{i:02d}-{Path(out).name}').write_bytes(content)
    mode = '0755' if step.get('RUN_SCRIPT') else '0644'
    q = shlex.quote(out)
    subprocess.run(ssh + [f'mkdir -p $(dirname {q}) && cat > {q} && chmod {mode} {q}'],
                   input=content, check=True, timeout=120)
    if not step.get('RUN_SCRIPT'):
        append_event(run, 'info', stage_name, f'step {i}: delivered {out} ({mode})')
        continue
    args = ' '.join(shlex.quote(render(a)) for a in step.get('ARGS', []))
    redirect = f' > {shlex.quote(render(step["STDOUT"]))}' if step.get('STDOUT') else ''
    inner = f'cd {shlex.quote(render(step.get("RUN_DIR", "/")))} && exec {step.get("SHELL", "/bin/sh")} {q} {args}{redirect}'
    # setsid: the step leads its own process group, recorded so the reaper can end all of it
    command = (f'mkdir -p /tmp/bkc-{run} && export BKC_RUN_ID={run} && '
               f'exec setsid -w sh -c {shlex.quote("echo $$ > " + pidfile + "; (" + inner + "); rc=$?; rm -f " + pidfile + "; exit $rc")}')
    # the step removes its own pidfile when it ends: a stale process-group id can be reused by another
    # process, and the reaper must never signal it (run 29197406 left five finished stages' pidfiles)
    append_event(run, 'info', stage_name, f'step {i}: running {Path(out).name} {args}'.strip())
    log = (artifacts / f'{i:02d}-{Path(out).name}.log').open('w')
    proc = subprocess.Popen(ssh + [command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    def watchdog(signum, frame):
        reap('stage deadline'); proc.kill()
        raise SystemExit(f'step {i} ({src}) passed the stage deadline ({stage.get("timeout")}s - 90s); remote work reaped')
    signal.signal(signal.SIGALRM, watchdog)
    signal.alarm(max(1, int(deadline - time.monotonic())))
    lines, batch = [], []
    for line in proc.stdout:
        log.write(line); lines.append(line); batch.append(line)
        if len(batch) >= 20 or line.startswith(('BKC:', 'E:', 'ERROR')):
            append_event(run, 'info', stage_name, ''.join(batch)[-3000:]); batch = []
    proc.wait(); signal.alarm(0); log.close()
    if batch:
        append_event(run, 'info', stage_name, ''.join(batch)[-3000:])
    proc.stdout = ''.join(lines)
    append_event(run, 'info' if proc.returncode == 0 else 'error', stage_name, f'step {i}: {Path(out).name} exit {proc.returncode}')
    if proc.returncode:
        reap(f'step {i} exit {proc.returncode}')
        raise SystemExit(f'step {i} ({src}) failed with exit {proc.returncode}')
    if step.get('CAPTURE') == 'json':
        result = json.loads(proc.stdout[proc.stdout.index('{'):])
        (artifacts / 'result.json').write_text(json.dumps(result, indent=1) + '\n')

update_run(run, lambda r: r.setdefault('artifacts', {}).update({stage_name: str(artifacts)}))
if result is not None and not result.get('contract_ok'):
    append_event(run, 'error', stage_name, 'contract failed: ' + '; '.join(result.get('contract_failures', [])))
    raise SystemExit('contract failed: ' + '; '.join(result.get('contract_failures', [])))
