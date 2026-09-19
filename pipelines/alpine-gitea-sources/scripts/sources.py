#!/usr/bin/env python3
"""Use native Gitea mirrors/forks; source selection belongs to AlpinE's catalog."""
import base64
import json
import os
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

os.environ['KUBECONFIG'] = '/etc/kubernetes/admin.conf'
base = Path(__file__).resolve().parent
cfg = json.loads((base / 'inputs.json').read_text())
def kube(*args, data=None):
    return subprocess.check_output(['kubectl', '-n', 'gitea', *args], input=data)

stored = json.loads(kube('get', 'secret', 'gitea-source-automation', '--ignore-not-found', '-o', 'json') or b'null')
if stored:
    token = base64.b64decode(stored['data']['token']).decode()
else:
    token = kube('exec', 'deployment/gitea', '--', 'gitea', 'admin', 'user', 'generate-access-token',
                 '--username', 'auzieman', '--token-name', 'bkc-alpine-sources', '--raw',
                 '--scopes', 'write:organization,write:repository,write:user').decode().strip()
    secret = {'apiVersion': 'v1', 'kind': 'Secret', 'metadata': {'name': 'gitea-source-automation', 'namespace': 'gitea'},
              'type': 'Opaque', 'stringData': {'token': token}}
    kube('create', '-f', '-', data=json.dumps(secret).encode())

def api(path, method='GET', body=None, optional=False):
    req = urllib.request.Request('http://127.0.0.1:30301/api/v1' + path, method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={'Authorization': 'token ' + token, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=1800) as response:
            data = response.read()
            return json.loads(data) if data else None
    except urllib.error.HTTPError as e:
        if optional and e.code == 404:
            return None
        raise RuntimeError(method+' '+path+' HTTP '+str(e.code)+': '+e.read().decode()[:1000]) from None

def ensure_org(name, description):
    if api('/orgs/'+name, optional=True) is None:
        api('/orgs', 'POST', {'username': name, 'visibility': 'private', 'description': description})

ensure_org('auzietek', 'Auzietek projects and writable development forks')
ensure_org('upstream-e', 'Untouched scheduled mirrors of official Enlightenment Git sources')
if api('/repos/auzietek/AlpinE', optional=True) is None:
    api('/orgs/auzietek/repos', 'POST', {'name': 'AlpinE', 'private': True, 'default_branch': 'main',
                                     'description': 'AlpinE by Auzietek: Alpine-native Enlightenment spin'})
if cfg['public_key']:
    key = cfg['public_key'].strip()
    assert key.startswith(('ssh-ed25519 ', 'ssh-rsa ', 'ecdsa-'))
    keys = api('/user/keys')
    if not any(k['key'].split()[:2] == key.split()[:2] for k in keys):
        api('/user/keys', 'POST', {'title': 'AlpinE operator laptop', 'key': key})
print('READY: auzietek/AlpinE and upstream-e; operator SSH key enrolled when supplied.', flush=True)
if cfg['action'] == 'bootstrap':
    raise SystemExit(0)

# Resolve the requested ref once, then read the manifest at that immutable commit.
ref = urllib.parse.quote(cfg['ref'], safe='')
commit = api('/repos/auzietek/AlpinE/git/commits/'+ref)['sha']
entry = api('/repos/auzietek/AlpinE/contents/catalog/sources.json?ref='+commit)
manifest = json.loads(base64.b64decode(entry['content']))
assert manifest['format'] == 'alpine-gitea-sources-v1'
assert manifest['mirror_owner'] == 'upstream-e' and manifest['development_owner'] == 'auzietek'
branch = manifest['development_branch']
results = {'manifest_commit': commit, 'sources': {}}
for source in manifest['sources']:
    name = source['name']
    assert all(c.isalnum() or c in '-_' for c in name)
    upstream = source['upstream']
    parsed = urllib.parse.urlsplit(upstream)
    assert parsed.scheme == 'https' and parsed.hostname in ('git.enlightenment.org', 'github.com')
    assert not parsed.username and not parsed.password and not parsed.query and not parsed.fragment
    print('MIRROR: '+name+' from '+upstream, flush=True)
    try:
        mirror = api('/repos/upstream-e/'+name, optional=True)
        if mirror is None:
            mirror = api('/repos/migrate', 'POST', {'clone_addr': upstream, 'repo_owner': 'upstream-e',
                'repo_name': name, 'service': 'git', 'mirror': True, 'private': True,
                'mirror_interval': manifest['mirror_interval'], 'lfs': False})
        assert mirror['mirror'] and mirror['original_url'].rstrip('/') == upstream.rstrip('/'), 'Unexpected existing mirror source'
        fork = api('/repos/auzietek/'+name, optional=True)
        if fork is None:
            fork = api('/repos/upstream-e/'+name+'/forks', 'POST', {'organization': 'auzietek', 'name': name})
        assert not fork['mirror'] and fork['fork'], 'Development destination is not a writable fork'
        assert fork['parent']['full_name'] == 'upstream-e/'+name
        if api('/repos/auzietek/'+name+'/branches/'+urllib.parse.quote(branch, safe=''), optional=True) is None:
            api('/repos/auzietek/'+name+'/branches', 'POST', {'new_branch_name': branch, 'old_ref_name': source['upstream_branch']})
        if fork['default_branch'] != branch:
            api('/repos/auzietek/'+name, 'PATCH', {'default_branch': branch})
        proof = api('/repos/upstream-e/'+name+'/branches/'+source['upstream_branch'])
        results['sources'][name] = {'status': 'ready', 'mirror_head': proof['commit']['id'],
                                    'fork': 'auzietek/'+name, 'development_branch': branch}
        print('READY: upstream-e/'+name+' -> auzietek/'+name+' ['+branch+']', flush=True)
    except Exception as e:
        results['sources'][name] = {'status': 'failed', 'error': str(e)}
        print('FAILED: '+name+': '+str(e), flush=True)
    (base / 'receipt.json').write_text(json.dumps(results, indent=2)+'\n')
if any(r['status'] != 'ready' for r in results['sources'].values()):
    raise SystemExit(1)
print('All configured mirrors and development forks ready. No GitHub publication performed.')
