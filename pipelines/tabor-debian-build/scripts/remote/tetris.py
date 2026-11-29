# Remote payload (R730). factory.py prepends PLAN, FACTORY, INPUTS, RUN_ID.
# Launch the forge tetris driver for the selected targets under systemd-run; do not wait for it.
import json, socket, subprocess, time
from pathlib import Path

plan = json.loads(PLAN)['factory']['tetris']
inputs = json.loads(INPUTS)
base = Path(FACTORY)
if socket.gethostname() != 'r730-trixie':
    raise SystemExit('Wrong build host; no action taken')
tag = inputs.get('tag') or plan['tag']
sub = base / 'submissions' / tag
receipt = sub / 'bkc-submission.json'
if not receipt.is_file():
    raise SystemExit(f'{receipt} missing; run the submit stage for {tag} first')
unit = f'tabor-tetris-{tag}'
if subprocess.run(['systemctl', 'is-active', '--quiet', unit]).returncode == 0:
    raise SystemExit(f'{unit} already active; not starting a second driver')
if (base / 'work' / f'tetris-{tag}' / 'state.json').exists():
    raise SystemExit(f'tetris state for {tag} exists; use a new tag rather than resuming silently')
native_audit = inputs.get('native_audit') or plan['native_audit']
if not (base / native_audit / 'receipt.json').is_file():
    raise SystemExit(f'native audit {native_audit} missing')
args = ['python3', str(sub / 'project/tools/tetris.py'), '--tag', tag, '--project', str(sub / 'project'),
        '--prepared', str((sub / 'prepared-sources.json').relative_to(base)), '--native-audit', native_audit,
        '--max-intake', str(inputs.get('max_intake', plan['max_intake'])),
        '--max-rounds', str(inputs.get('max_rounds', plan['max_rounds'])),
        '--jobs', str(plan['jobs']), '--concurrency', str(plan['concurrency']),
        '--targets', *plan['targets']]
subprocess.run(['systemd-run', f'--unit={unit}', '--property=WorkingDirectory=' + str(base),
                f'--description=BKC {RUN_ID} tetris {tag}', *args], check=True, capture_output=True, text=True)
time.sleep(20)
state = subprocess.run(['systemctl', 'show', unit, '-p', 'ActiveState', '-p', 'Result', '-p', 'ExecMainStatus'],
                       capture_output=True, text=True).stdout.split()
alive = 'ActiveState=active' in state
log = subprocess.run(['journalctl', '--no-pager', '-o', 'cat', '-u', unit, '-n', '40'],
                     capture_output=True, text=True).stdout
print(json.dumps({'contract_ok': alive, 'contract_failures': [] if alive else [f'{unit} not active 20s after start'],
                  'mutation': True,
                  'summary': {'unit': unit, 'state': state, 'argv': args, 'journal_tail': log[-2500:]}}, indent=1))
