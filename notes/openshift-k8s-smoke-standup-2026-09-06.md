# OpenShift 147 — root login + single-node k8s smoke

September 6, 2026 07:58 PDT, before mutation. Operator: Trixie wants a
user then sudo; loosen root. Stand up one kube, web UI, kubectl config,
maybe a busybox pod. No extra app services. Not 145.

## Evidence

147 `10.20.0.114`: `auzieman` in sudo. Root hash present (`passwd -S root`
is `P`). sshd `PermitRootLogin without-password` — keys work, password
root does not. July 11 sha512 hashes do **not** match `changeme123`
for root or auzieman. That is why console/sudo fail both ways. No
display manager. `kubectl` 1.32.3 from Trixie.
kubeadm/kubelet not in Debian. 2 CPU, 3.8 Gi, swap off. Swarm
`bkc-smoke` still 1/1 on :18080. OpenStack BKC unreachable. Lab-edge
has leftover `blackknight_redis` only.

## Change

1. `PermitRootLogin yes`, keep password auth, set root to the lab demo
   password so console and SSH password work. `auzieman` sudo stays.
2. kubeadm 1.32 on existing containerd. Flannel. Kubernetes Dashboard
   NodePort 30443. Pod `bkc-busybox`. kubeconfig for root and auzieman.
   No Ingress, no metrics-server, do not eat kube1.

BKC executor is parked. Same hop as last night's 147 host-prep, with a
receipt. Not 145.

Rollback: revert sshd drop-in, `kubeadm reset`, leave host-prep packages.
Kanboard sync pending.

## Next stage commands (bkc-cli, when OpenStack BKC is up)

Laptop from this repo. Do not hop ns1 for the next cut.

```bash
cd /home/auzieman/Projects/BlackKnightController

# 1) Paper-trail the 3-node smoke. Gated validate on kube1.
python3 bkc_cli.py trigger-pipeline \
  --pipeline-id trixie-openshift-host-prepare \
  --notes "3-node OpenShift smoke validate kube1/2/3" \
  --input enable_k8s_validate=true \
  --input expect_workers=true \
  --input smoke_mode=true

# Watch the run
python3 bkc_cli.py run-status --run-id "$RUN_ID"
python3 bkc_cli.py recent-runs

# 2) First real app after that. Already wired. Needs swarm1:5001 and NFS.
# NodePorts publish on kube3 192.168.1.239. Do not apply on 147 alone.
python3 bkc_cli.py trigger-pipeline \
  --pipeline-id rx-demo-k3s-deploy \
  --notes "rx-demo after 3-node smoke; context switch off auzix-k3s later"

# Do not run yet: server2 PXE. 147 still holds 10.20.0.114.
# python3 bkc_cli.py trigger-pipeline --pipeline-id baremetal-openshift-lab-prepare
# That workflow is intentionally unwired so it cannot alias the old ESXi deploy.
```

Dashboard (working): https://kube1.lab.auzietek.com/
Token: `/var/lib/bkc/k8s-dashboard.token` on kube1.
Fallback: https://192.168.1.14:30443/
