#!/usr/bin/env python3
"""Bounded recovery of the existing server2 node's client certificate."""
import base64
import hashlib
import json
import subprocess
import argparse

parser = argparse.ArgumentParser()
parser.add_argument('--serving', action='store_true')
serving = parser.parse_args().serving

OC = ['/usr/bin/oc', '--kubeconfig=/etc/kubernetes/static-pod-resources/kube-apiserver-certs/secrets/node-kubeconfigs/localhost-recovery.kubeconfig',
      '--request-timeout=15s']
def oc(*args):
    return subprocess.check_output(OC + list(args), text=True)
cluster = json.loads(oc('get', 'clusterversion', 'version', '-o', 'json'))
assert cluster['spec']['clusterID'] == '0853f2a8-3d00-4054-a6f0-c2196a442b17', 'wrong cluster'
requests = json.loads(oc('get', 'csr', '-o', 'json'))['items']
signer = 'kubernetes.io/kubelet-serving' if serving else 'kubernetes.io/kube-apiserver-client-kubelet'
requestor = 'system:node:openshift01' if serving else 'system:serviceaccount:openshift-machine-config-operator:node-bootstrapper'
candidates = [item for item in requests if not item.get('status', {}).get('conditions')
              and item['spec']['signerName'] == signer
              and item['spec']['username'] == requestor]
assert candidates, 'no pending bootstrap client CSR'
item = max(candidates, key=lambda item: item['metadata']['creationTimestamp'])
assert set(item['spec']['usages']) == {'digital signature', 'server auth' if serving else 'client auth'}, 'unexpected usages'
pem = base64.b64decode(item['spec']['request'])
inspection = subprocess.check_output(['openssl', 'req', '-noout', '-verify', '-subject',
                                     '-nameopt', 'RFC2253'], input=pem).decode()
subject, = [line.strip() for line in inspection.splitlines() if line.startswith('subject=')]
assert subject == 'subject=CN=system:node:openshift01,O=system:nodes', subject
if serving:
    details = subprocess.check_output(['openssl', 'req', '-noout', '-text'], input=pem).decode()
    lines = details.splitlines()
    alternatives, = [lines[i+1].strip() for i, line in enumerate(lines)
                     if line.strip() == 'X509v3 Subject Alternative Name:']
    assert alternatives == 'DNS:openshift01, IP Address:10.20.0.241', alternatives
name = item['metadata']['name']
print(json.dumps({'csr': name, 'uid': item['metadata']['uid'], 'subject': subject,
                  'request_sha256': hashlib.sha256(pem).hexdigest()}), flush=True)
print(oc('adm', 'certificate', 'approve', name), flush=True)
print(oc('get', 'csr', name), flush=True)
