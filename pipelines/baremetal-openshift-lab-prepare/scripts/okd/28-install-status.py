#!/usr/bin/env python3
"""Read installed API or the Agent watcher API without emitting credentials."""
import json
import os
from pathlib import Path
import subprocess
import urllib.request

root = Path(os.environ.get('BKC_OKD_DIR', '/var/lib/bkc/okd'))
cluster = root / 'cluster'
address = os.environ.get('BKC_OKD_RENDEZVOUS_IP', '10.20.0.241')
result = subprocess.run(
    [str(root / 'bin/oc'), '--kubeconfig=' + str(cluster / 'auth/kubeconfig'),
     '--request-timeout=5s', 'get', 'clusterversion,nodes,clusteroperators'],
    capture_output=True, text=True, timeout=30,
)
if result.returncode == 0:
    print(result.stdout)
else:
    try:
        state = json.loads((cluster / '.openshift_install_state.json').read_text())
        request = urllib.request.Request(
            f'http://{address}:8090/api/assisted-install/v2/clusters',
            headers={'Watcher-Authorization': state['*gencrypto.AuthConfig']['WatcherAuthToken']},
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            clusters = json.load(response)
        for item in clusters:
            print(json.dumps({key: item.get(key) for key in ('name', 'status', 'status_info', 'progress')}))
    except (OSError, KeyError, ValueError):
        print('Kubernetes and Agent APIs unavailable; inspect recent installer events for reboot or failure evidence.')
    log = cluster / '.openshift_install.log'
    if log.exists():
        for line in log.read_text().splitlines()[-10:]:
            if any(word in line.lower() for word in ('password', 'token', 'pullsecret', 'pull-secret')):
                print('[credential-bearing line omitted]')
            else:
                print(line)
