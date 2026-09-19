#!/usr/bin/env python3
"""Extend the live proxy, validate before switching, retain original config."""
import json
import subprocess
from pathlib import Path

base = Path(__file__).resolve().parent
cfg = json.loads((base / 'defaults.json').read_text())
def docker(*args, data=None):
    p = subprocess.run(['docker', *args], input=data, capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors='replace'))
    return p.stdout

service = json.loads(docker('service', 'inspect', 'lab-edge_nginx'))[0]
mount = next(c for c in service['Spec']['TaskTemplate']['ContainerSpec']['Configs'] if c['File']['Name'] == '/etc/nginx/nginx.conf')
containers = docker('ps', '--filter', 'label=com.docker.swarm.service.name=lab-edge_nginx', '--format', '{{.ID}}').decode().splitlines()
assert len(containers) == 1
container = containers[0]
original = docker('exec', container, 'cat', '/etc/nginx/nginx.conf').decode()
(base / 'nginx.before.conf').write_text(original)
marker = '# BKC edge-gitea begin'
block = '''        # BKC edge-gitea begin
        location = /gitea { return 301 /gitea/; }
        location /gitea/ {
            client_max_body_size 2g;
            rewrite ^/gitea/(.*) /$1 break;
            proxy_pass http://192.168.1.14:30301;
        }
        # BKC edge-gitea end
'''
anchor = 'server_name lab.auzietek.com swarm1.lab.auzietek.com edge.lab.auzietek.com;'
assert original.count(anchor) == 1
if marker in original:
    assert block in original, 'Existing Gitea proxy differs; review before replacing'
    print('Existing Gitea proxy retained.')
else:
    updated = original.replace(anchor, anchor + '\n\n' + block)
    (base / 'nginx.conf').write_text(updated)
    docker('exec', '-i', container, 'sh', '-c', 'cat > /tmp/gitea-nginx.conf', data=updated.encode())
    docker('exec', container, 'nginx', '-t', '-c', '/tmp/gitea-nginx.conf')
    name = 'lab-edge_gitea_' + base.name
    docker('config', 'create', name, str(base / 'nginx.conf'))
    try:
        docker('service', 'update', '--detach=false', '--config-rm', mount['ConfigName'],
               '--config-add', 'source='+name+',target=/etc/nginx/nginx.conf', 'lab-edge_nginx')
    except Exception:
        current = json.loads(docker('service', 'inspect', 'lab-edge_nginx'))[0]
        if any(c['ConfigName'] == name for c in current['Spec']['TaskTemplate']['ContainerSpec']['Configs']):
            docker('service', 'update', '--detach=false', '--config-rm', name,
                   '--config-add', 'source='+mount['ConfigName']+',target=/etc/nginx/nginx.conf', 'lab-edge_nginx')
        raise
    print('Gitea HTTPS proxy installed; original Swarm config retained: ' + mount['ConfigName'])
