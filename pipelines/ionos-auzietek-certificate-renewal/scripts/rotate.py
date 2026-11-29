"""Scoped IONOS nginx renewal; private material is staged separately at runtime."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import subprocess
import sys
import time

stage = Path(sys.argv[1])
mode = sys.argv[2]
assert mode in ('prepare', 'apply')
assert stage.parent == Path('/var/lib/bkc/ionos-auzietek-certificate-renewal')
fingerprint = '921db3ed25773afa9b29dec9cdbc330bd787b6eb22d5d4cf6549be9884d55487'
cert = stage / 'fullchain.pem'
key = stage / 'private.key'
new_cert = Path('/etc/nginx/ssl/auzietek.com_fullchain_20261026.pem')
new_key = Path('/etc/nginx/ssl/auzietek.com_private_key_20261026.key')
replacements = {
    '/etc/nginx/ssl/auzietek.com_fullchain_2026.pem': str(new_cert),
    '/etc/nginx/ssl/auzietek.com_private_key_2026.key': str(new_key),
    '/etc/nginx/ssl/auzietek.com_private_key_2025.cer': str(new_cert),
    '/etc/nginx/ssl/auzietek.com_private_key_2025.key': str(new_key),
}

def run(args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, timeout=45, **kwargs).stdout

def digest(data):
    return hashlib.sha256(data).hexdigest()

def validate():
    der = run(['openssl', 'x509', '-in', str(cert), '-outform', 'DER'])
    assert digest(der) == fingerprint, 'Unexpected certificate'
    cp = run(['openssl', 'x509', '-in', str(cert), '-pubkey', '-noout'])
    kp = run(['openssl', 'pkey', '-in', str(key), '-pubout'])
    assert cp == kp, 'Private key mismatch'
    run(['openssl', 'x509', '-in', str(cert), '-checkend', '2592000', '-noout'])
    run(['openssl', 'verify', '-purpose', 'sslserver', '-verify_hostname', 'auzietek.com',
         '-untrusted', str(stage / 'chain.pem'), str(cert)])

def config_plan():
    raw = run(['nginx', '-T']).decode()
    files = re.findall(r'^# configuration file ([^:]+):$', raw, re.M)
    changes = {}
    names = set()
    for name in files:
        p = Path(name).resolve()
        text = p.read_text()
        active = re.sub(r'#[^\n]*', '', text)
        if not any(old in active for old in replacements):
            continue
        assert str(p).startswith('/etc/nginx/'), 'Unexpected nginx config location'
        found = re.findall(r'\bserver_name\s+([^;]+);', active)
        hosts = {h for entry in found for h in entry.split()}
        assert hosts and all(h == 'auzietek.com' or re.fullmatch(r'[a-zA-Z0-9-]+\.auzietek\.com', h) for h in hosts), hosts
        names.update(hosts)
        updated = text
        for old, new in replacements.items():
            updated = updated.replace(old, new)
        changes[str(p)] = {'sha256': digest(p.read_bytes()), 'text': updated}
    assert changes and names, 'No scoped certificate bindings found'
    return {'changes': changes, 'hostnames': sorted(names), 'fingerprint': fingerprint}

validate()
if mode == 'prepare':
    plan = config_plan()
    (stage / 'plan.json').write_text(json.dumps(plan, indent=2))
    print(json.dumps({'status': 'prepared', 'files': list(plan['changes']), 'hostnames': plan['hostnames'],
                      'certificate': run(['openssl', 'x509', '-in', str(cert), '-noout', '-dates', '-subject']).decode()}, indent=2))
    sys.exit(0)

plan = json.loads((stage / 'plan.json').read_text())
assert plan == config_plan(), 'Configuration changed since preparation'
backup = stage / 'backup'
backup.mkdir(mode=0o700, exist_ok=False)
for name, change in plan['changes'].items():
    p = Path(name)
    assert digest(p.read_bytes()) == change['sha256']
    b = backup / p.relative_to('/')
    b.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, b)

def replace_file(path, data, permissions):
    tmp = path.with_name(path.name + '.bkc-tmp')
    with tmp.open('xb') as f:
        os.chmod(tmp, permissions)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)

for dest, src, permissions in [(new_cert, cert, 0o644), (new_key, key, 0o600)]:
    assert not dest.exists(), 'Dated certificate destination already exists'
    replace_file(dest, src.read_bytes(), permissions)

try:
    for name, change in plan['changes'].items():
        p = Path(name)
        replace_file(p, change['text'].encode(), p.stat().st_mode & 0o777)
    run(['nginx', '-t'])
    run(['systemctl', 'reload', 'nginx'])
    run(['systemctl', 'is-active', 'nginx'])
    context = ssl.create_default_context()
    verified = []
    for host in plan['hostnames']:
        for attempt in range(5):
            try:
                with socket.create_connection(('74.208.45.165', 443), timeout=8) as sock:
                    with context.wrap_socket(sock, server_hostname=host) as tls:
                        assert digest(tls.getpeercert(binary_form=True)) == fingerprint, 'Unexpected live certificate'
                break
            except Exception:
                if attempt == 4:
                    raise
                time.sleep(2)
        verified.append(host)
    receipt = {'status': 'complete', 'fingerprint': fingerprint, 'hostnames_verified': verified,
               'backup': str(backup), 'certificate': str(new_cert), 'run_id': sys.argv[3]}
except Exception:
    for name in plan['changes']:
        p = Path(name)
        b = backup / p.relative_to('/')
        replace_file(p, b.read_bytes(), b.stat().st_mode & 0o777)
    run(['nginx', '-t'])
    run(['systemctl', 'reload', 'nginx'])
    (stage / 'receipt.json').write_text(json.dumps({'status': 'rolled-back', 'backup': str(backup)}))
    raise
(stage / 'receipt.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt, indent=2))
