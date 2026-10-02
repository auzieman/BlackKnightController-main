# OKD project zones

Creates the user's three application areas through BKC. The worker renders
Jinja manifests from `zones.json`, stages executable Python and JSON on the
factory, runs the OKD API steps and retains per-run verification receipts.

| Project | Intended occupants | CPU request / limit budget | Memory request / limit budget | PVC request budget |
| --- | --- | --- | --- | --- |
| bkc-shared-services | rx-demo, local Git, SuiteCRM, potential Kanboard relocation | 4 / 8 cores | 8 / 12 GiB | 400 GiB |
| bkc-operations | BKC API/web, workers, operational tooling | 4 / 8 cores | 8 / 12 GiB | 300 GiB |
| bkc-workstations | Persistent developer desktop, office tools, RustDesk | 6 / 8 cores | 10 / 12 GiB | 200 GiB |

These are initial admission budgets, not preallocated resources or disk
partitions. PVC request quotas do not provide a per-directory filesystem size
limit for hostpath volumes. The storage class remains node-local and unreplicated.

The app projects default each container to a request of 100m CPU/128Mi RAM and
a limit of 1 CPU/1Gi RAM. Deployments should specify appropriate resources.
Workstations omit container defaults to avoid injecting a tiny limit into a
KubeVirt launcher; VMs and supporting pods must declare their resources. The
workstation project permits two VM definitions but one active VMI initially.

The memory limit budgets total 36 GiB. At setup server2 had about 61.7 GiB
allocatable, 17.5 GiB existing memory requests and 20.3 GiB observed memory use.
The budgets leave initial headroom but do not reserve memory for unrestricted
system pods. Revisit using actual workload measurements.

Stages: prepare (cluster identity/ownership), apply (namespaces, server dry run,
quotas/defaults), verify (readback plus small-pod acceptance and over-budget
rejection via server dry run). No proof pods are launched. `action=verify`
skips mutation. Existing unmanaged projects with these names stop the pipeline.
Receipts remain under `/var/lib/bkc/okd/project-zones/runs/<run-id>` on the factory.

This foundation creates no application deployments, VM, public route, RBAC
grant or NetworkPolicy. Namespace separation alone does not restrict network
traffic between projects. Add application access and network rules with their
deployment pipelines.

Reuse the existing `small-office-foobar-services`,
`trixie-workstation-personalize`, and related office-demo pipelines. Adapt
service intent to pods/PVCs and desktop provisioning to KubeVirt. The desktop
direction is Debian/MATE with Git, development tools, office applications and
RustDesk unattended access; enrollment and remote reachability require their
own validation. Keep personal credentials in runtime secrets.

BKC's Git/PVC/reload direction is captured in
[`docs/bkc-native-kubernetes-git-and-storage.md`](../../docs/bkc-native-kubernetes-git-and-storage.md).
Git, SuiteCRM and rx-demo placement is planned; Kanboard relocation remains a
candidate and requires identification of the source and a state migration plan.
The built-in registry is operator-managed in `openshift-image-registry`, even
though it serves the shared-services role. It is not moved into an app project.
