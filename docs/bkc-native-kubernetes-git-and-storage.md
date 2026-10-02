# BKC native Kubernetes: local Git, PVCs and NFS

Design recorded from the user on 2026-09-07. Native BKC and rx-demo are now
deployed on server2; Git synchronization and NFS mapper integration remain planned.

## Selected Git and package service

The user selected Gitea for Git hosting plus a package/container registry.
Place Gitea and monitoring (Grafana, Prometheus, Loki and Tempo) on the existing
edge Trixie Kubernetes cluster. BKC itself belongs on server2's native OKD
cluster, alongside the deployed rx-demo and planned workstation PoC.
The edge cluster is kubeadm-based despite the historical OpenShift pipeline
names. This placement supersedes the briefly proposed BKC-on-edge arrangement.

Gitea's registry supports OCI containers, Helm, Debian, RPM, PyPI, npm and
generic versioned files, among other formats. Use these for BKC images, Python
packages and lab build artifacts. Do not assume Artifactory-style upstream
proxy/cache or virtual repository behavior from package hosting support alone.
Reference: https://docs.gitea.com/usage/packages/overview/

Implement the service through a BKC pipeline: discover cluster/storage, render
manifests and executable scripts, deliver, apply, verify Git push/clone and
package upload/download, then retain receipts and remove temporary payloads.
Add signed webhook integration using the apply flow below. Verify an OCI
push/pull from both target clusters before moving image consumers. Keep Git,
database and package storage covered by a consistent backup/restore procedure.

Edge has three approximately 4GiB nodes. The `edge-storage-prepare` pipeline
has now provisioned 128GiB per node, a 256GiB ns1 NFS filesystem, and nine
Retain PVCs across monitoring, gitea and shared-storage. Replacement-pod
write/read and cross-node NFS checks passed. PVC sizes are reservations, not
hard per-directory quotas. Application resource budgets still precede deployment. Existing
Swarm registry content and endpoints remain in service until migration is
verified. Taking over bkc.lab's role is a future cutover, not a completed move.
Gitea is selected but not installed yet. Grafana, Prometheus, Loki and Tempo
now run on the prepared edge PVCs, with seven-day telemetry retention and
server2 metrics federation. Existing monitoring endpoints forward to Kubernetes.

Run BKC natively on Kubernetes with a local Git mirror, persistent local working
copies and commit-triggered application pipelines. Avoid making every runtime
file access depend on an NFS-mounted source tree. NFS remains useful for shared
artifacts, backups and workloads that need cross-node shared access.

## Apply flow

1. Fetch upstream changes into the local Git service/mirror. Distinguish mirror
   synchronization from accepting local commits; a read-only mirror alone does
   not define the development workflow or upstream push policy.
2. A verified hook requests a BKC pipeline run carrying repository/ref/commit
   identity. Deduplicate deliveries and serialize applies to a target.
3. Fetch the requested commit and prepare a separate checkout on persistent
   storage. Validate it before selecting it as the active revision.
4. Apply with the mechanism appropriate to BKC's implementation. Inspect its
   existing reload paths first: Python application code can support hot reload,
   and Flask provides a reloader. Use supported code/content reload mechanisms
   where appropriate; restart or rebuild/redeploy only changes that require it.
   A Git pull alone does not guarantee every worker or replica has adopted a
   revision. Coordinate reloads and verify the running revision explicitly.
5. Record commit and image digests, verification and rollback receipts. Retain
   the previous accepted revision for rollback.

Image releases can be built from the accepted commit, pushed to the local
registry and deployed by digest. This is an available release path, not a
requirement for every Python edit. A PVC-backed Git checkout can supply editable
code and pipeline content where BKC supports coordinated reload, with explicit
ownership and revision verification. Keep runtime data and credentials outside Git.

## Storage and placement

- Give Git repositories, BKC state, artifacts and the registry deliberate PVC
  ownership, capacity, backup and recovery policies.
- Multiple pods must not concurrently mutate one working checkout. Use one
  apply writer, per-run checkouts, and explicit rollout/reload coordination.
- The current bkc-local class is local hostpath storage on server2's dedicated
  2 TiB LV. It is RWO, node-local and unreplicated; persistence does not imply
  availability after loss of that host. NFS/RWX is a separate service to build.
- Keep an external recovery copy and bootstrap instructions so a cluster-hosted
  Git service is not the only source needed to rebuild its own cluster.

## Current findings

The okd-native-apps pipeline enabled the integrated registry with a 40GiB
Retain RWO claim, one replica and Recreate strategy. It built and deployed BKC
and rx-demo by image digest. Run 5ede25bb-ffb4-47cc-b3ab-7d69c5f3ad00 completed
on 2026-09-07 at 21:59 UTC, including a native BKC worker pipeline and rx approval.
BKC code and runtime use a 100GiB PVC with Flask reload; worker changes require
coordinated restarts. This seeded source tree is not yet a Git checkout/hook.
Application PVs use bkc-app-local on the same dedicated server2 filesystem;
VMs retain bkc-local. Both remain local and unreplicated.

Native endpoint: https://bkc-okd.lab.auzietek.com. Existing bkc.lab remains active.
The edge registry on TCP5001 remains available and supplied the pinned BKC base;
OKD's integrated registry holds the resulting native application images.
See [pipeline and acceptance](../pipelines/okd-native-apps/README.md).

Reuse the existing API trigger and planned durable stage watcher work:
[pipeline triggers and stage watchers](pipeline-triggers-and-stage-watchers.md).
