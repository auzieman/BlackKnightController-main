"""Offline check of a deliver.py pipeline before deploying it.

usage: render-check.py <pipeline-dir> <dictionary.json> [key=value ...]

Renders every step of every stage exactly as deliver.py would (StrictUndefined, executor "vars",
run inputs) and syntax-checks the result: .py with py_compile, .sh with sh -n. Nothing runs and
nothing is delivered. Exit 1 when any step fails to render or check.
"""
import ast, json, subprocess, sys, tempfile
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, StrictUndefined

folder, dictionary = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
inputs = dict(a.split('=', 1) for a in sys.argv[3:])
executor = json.loads((folder / 'executor.json').read_text())
env = Environment(loader=FileSystemLoader(str(folder)), undefined=StrictUndefined, keep_trailing_newline=True)
ctx = {**dictionary, **inputs, 'inputs': inputs, 'run_id': 'RENDER-CHECK', 'stage': 'render-check'}
for key, value in executor.get('vars', {}).items():
    ctx[key] = env.from_string(value).render(**ctx)
out, bad = Path(tempfile.mkdtemp(prefix='render-check.')), 0
for stage in executor['stage_plan']:
    for i, step in enumerate(stage.get('templates', [])):
        src = step['IN_FILE']
        try:
            target = env.from_string(step['OUT_FILE']).render(**ctx)
            args = [env.from_string(a).render(**ctx) for a in step.get('ARGS', [])]
            body = env.get_template(src).render(**ctx) if src.endswith('.j2') else (folder / src).read_text()
        except Exception as exc:
            print(f'FAIL {stage["name"]}[{i}] {src}: {exc}'); bad += 1; continue
        f = out / f'{stage["name"]}-{i:02d}-{Path(target).name}'
        f.write_text(body)
        check = (['python3', '-m', 'py_compile', str(f)] if target.endswith('.py') else
                 ['sh', '-n', str(f)] if target.endswith('.sh') else None)
        r = subprocess.run(check, capture_output=True, text=True) if check else None
        ok = r is None or r.returncode == 0
        if ok and target.endswith('.py'):    # JSON literals rendered into Python are runtime NameErrors (run 1527bb04)
            names = {n.id for n in ast.walk(ast.parse(body)) if isinstance(n, ast.Name)} & {'true', 'false', 'null'}
            if names:
                ok, r = False, subprocess.CompletedProcess([], 1, '', f'JSON literal used as a Python name: {sorted(names)}')
        bad += not ok
        print(f'{"ok  " if ok else "FAIL"} {stage["name"]}[{i}] {target} {args or ""}{"" if ok else " " + r.stderr[:300]}')
print(f'rendered into {out}; {bad} failing')
sys.exit(1 if bad else 0)
