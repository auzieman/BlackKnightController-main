# Server2 OKD recovery — September 13, before mutation

User reports server2 unresponsive and authorizes repair. API at 10.20.0.241:6443
is reachable, /readyz returns ok, router 443 refuses connections. Node Ready
conditions have September 8 heartbeats. Kubelet log access fails TLS. Pending
client-kubelet CSRs are requested by the machine-config node-bootstrapper;
newest inspected csr-tscbx has verified signature and subject
O=system:nodes,CN=system:node:openshift01. Factory clock is current.

Recovery: through BKC remote_ops on factory 10.20.0.130, render/deliver a retained
Python recovery script, validate cluster UUID and newest pending client CSR's
signer, requestor, usages and subject, then approve that one request. Record run,
script hash, selected CSR and command output. Inspect serving CSRs separately
if required; no blanket approvals, reimage, node reboot or workload changes.
Acceptance: fresh node heartbeat, kubelet logs accessible, router HTTPS and
console response. Approval cannot be undone by removing the condition; if wrong
identity is detected stop before approval. Retain evidence and temporary script.
Reference: docs.okd.io/latest/backup_and_restore/control_plane_backup_and_restore/
disaster_recovery/scenario-3-expired-certs.html.

BKC run 4eba5005-0e48-4f39-aad6-56971d9d76f6 delivered the script, then
stopped before approval because this OpenSSL emits its verification message on
stdout alongside the subject. Correct subject parsing to select the one subject
line while preserving OpenSSL's checked exit status and exact identity match.
Resume the same recorded recovery run; no CSR has yet been approved.

Client csr-tscbx subsequently Approved,Issued. Node then requested serving CSR
csr-54z4j, UID 498fd48a-d4f4-43a5-8762-03eb3746152a, signer kubelet-serving,
requestor system:node:openshift01, usages digital signature/server auth. Verified
signature, subject system:nodes/system:node:openshift01, SAN exactly DNS
openshift01 and IP 10.20.0.241. Extend the same bounded script with serving mode
and strict SAN validation, then approve the verified serving request through
the same BKC recovery run. No blanket CSR approval.
