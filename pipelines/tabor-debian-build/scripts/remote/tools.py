# Remote payload (R730). Ensure the Debian tools the factory stages call exist; record any change.
import json, shutil, socket, subprocess
if socket.gethostname() != 'r730-trixie':
    raise SystemExit('Wrong build host; no action taken')
wanted = {'dose-debcheck': 'dose-distcheck', 'dose-builddebcheck': 'dose-builddebcheck'}
missing = sorted({pkg for exe, pkg in wanted.items() if not shutil.which(exe)})
installed, failures = [], []
if missing:
    r = subprocess.run(['apt-get', 'install', '-y', '--no-install-recommends', *missing],
                       capture_output=True, text=True, timeout=900, env={'DEBIAN_FRONTEND': 'noninteractive', 'PATH': '/usr/sbin:/usr/bin:/sbin:/bin'})
    if r.returncode:
        failures.append('apt-get install failed: ' + r.stdout[-1500:] + r.stderr[-1500:])
    installed = missing
versions = {}
for pkg in sorted(set(wanted.values())):
    q = subprocess.run(['dpkg-query', '-W', '-f', '${Version}', pkg], capture_output=True, text=True)
    versions[pkg] = q.stdout or None
failures += [f'{exe} still missing' for exe in wanted if not shutil.which(exe)]
print(json.dumps({'contract_ok': not failures, 'contract_failures': failures, 'mutation': bool(installed),
                  'summary': {'installed_now': installed, 'versions': versions}}, indent=1))
