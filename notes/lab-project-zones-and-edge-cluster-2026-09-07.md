# Project zones and existing edge Kubernetes

User requested quota-controlled shared services (rx-demo, Git, SuiteCRM,
possible Kanboard relocation), operations (BKC and workers), and a persistent
remote developer workstation with RustDesk, based on the office-demo pipelines.

Pipeline `okd-project-zones` completed 2026-09-07 19:55:02 UTC, run
`4cd4b89d-9874-4ef6-b90b-d38cea39d730`. Jinja manifests and executable payloads
were staged through the factory. Project/ResourceQuota readback passed; server
dry-run admitted a small pod and rejected an over-budget pod in each project.
No test pod was launched. Projects are bkc-shared-services, bkc-operations and
bkc-workstations, each with a 12Gi aggregate memory-limit budget. Full CPU,
storage and object budgets are in the pipeline's zones.json and README.
No applications, workstation VM or Kanboard migration were deployed in this run.

The user then reminded us that yesterday's Trixie cluster already exists on
edge PVE. Recovered records: VMs147/148/149, kube1/kube2/kube3 at
192.168.1.14/.59/.239; kubeadm, containerd, Flannel and Kubernetes Dashboard.
It is a Kubernetes-only implementation of the earlier OpenShift host-prep
pipeline concepts, separate from server2's full SCOS OKD platform.

Live readback on kube1 confirmed all three nodes Ready, Kubernetesv1.32.13,
ages27–28h. Kube1 has3.8GiB usable RAM,1.1GiB used and2.7GiB available. Metrics
API is unavailable; do not represent that leader-only reading as total cluster
memory. SSH keys from the current workstation/edge runtime were rejected; the
existing credential documented by its root-login pipeline worked. No credentials
or SSH settings were changed. The edge BKC Proxmox integration currently points
at unreachable10.20.0.41:8006; do not infer the guests are down from that failure.

The lab-edge Swarm registry is running, published TCP5001->5000, and /v2/
returned HTTP200. Reuse should be assessed before deploying a second registry.
OKD's own integrated registry remains Removed and unconfigured for storage.

Server2 memory inventory: four16GiB DDR4 DIMMs,2133MT/s,rank2, part string
36ASF2G72PZ-2G1A2 in A1,A2,B1,B2; other slots empty. Micron's matching catalog
entry is MTA36ASF2G72PZ-2G1A2 (RDIMM). User is considering128GiB per node.
Adding four matching16GiB modules is a candidate path for server2; check Dell's
population/memory-mode guidelines before physical installation. Other nodes'
DIMM inventories have not been checked. No purchasing or hardware changes made.

Sources:
- https://www.micron.com/products/obsolete/obsolete-rdimm/part-catalog/part-detail/mta36asf2g72pz-2g1a2
- https://www.dell.com/support/manuals/en-us/poweredge-r630/r630_om_pub/general-memory-module-installation-guidelines?guid=guid-770a902d-9e4f-440e-a77d-b6abc3308396&lang=en-us

Existing reusable pipelines: small-office-foobar-services,
trixie-workstation-personalize, trixie-openshift-host-prepare,
trixie-openshift-package-smoke, rx-demo-k3s-deploy. Latest user discussion allows
native OKD application projects; earlier records also describe guest Kubernetes
VMs as an option. Preserve the edge cluster and existing service instances while
adapting deployments; do not treat old planning notes as authorization to wipe
or migrate running services.

## Placement correction and monitoring inventory

The user explicitly corrected placement: BKC belongs on server2's native OKD
cluster. Edge kube1/2/3 will host monitoring (Grafana, Prometheus, Loki, Tempo and
collectors), with Git hosting a candidate there too. Git product selection is
still being discussed (Gogs/GitLab); no Git installation is authorized by a
product question alone. The new arrangement may eventually take over bkc.lab's
role; this is not yet a DNS cutover or permission to retire the old host.

Read-only source inventory found all four monitoring backends on lab-edge
Swarm, with node-exporter and cAdvisor on three Swarm nodes. Promtail has no
running tasks. Grafana has 21 dashboards. Data sizes: Grafana 24M, Prometheus
1.6G, Loki 3.3G on ns1-backed NFS; Tempo 224K on edge local storage. Existing
ports are 3000, 9090, 3100, 3200 and OTLP HTTP 4319. Preserve dashboard UIDs,
datasources, history and old collector targets through migration. Edge has
three approximately 4GiB nodes and no storage classes/PVs/PVCs yet. No monitoring
services or data have been moved, stopped or modified during this inventory.

## Edge storage provisioning (live work)

The user authorized real storage allocation for edge monitoring/Git and ns1 NFS,
and requested finalized, launched pipelines with content reviewable in BKC.
Actual Proxmox host is `root@192.168.1.9` (hostname pve); both workstation and
BKC managed SSH access work. The old BKC integration address 10.20.0.41 is stale.
Proxmox local-lvm has substantial free space; its separate root filesystem is
still tight (~720MiB free) and has not been resized or cleaned by this work.

Published pipelines: edge-storage-prepare and edge-storage-status. New disk
allocation is 3x128GiB on kube VMs147/148/149, 256GiB dedicated NFS on ns1 VM129,
and 64GiB extending ns1's existing root VG/filesystem online. No old VM or disk
was deleted. Proxmox pool capacity is thin-provisioned and overcommitted in total
virtual sizes; physical free space and per-guest space both require monitoring.

First run f6f81198-aae2-4056-bd80-ec3b184b0415 allocated all five disks, then stopped
before formatting because wipefs's -o means offset, not output. Corrected to
--output and launched c20eab40-3874-48cd-a925-4af702bdc042. It reused the allocated
disks and grew ns1 root from 58GiB to 122GiB (~65GiB free), preserving existing
NFS paths. Remaining mount/PVC verification is pending at this note's creation.

Storage acceptance: run c20eab40-3874-48cd-a925-4af702bdc042 completed at
21:15:42 UTC. Nine claims passed 18 write/read probe records; all NFS claims
were written on kube1 and read on kube2. Cluster kube-system UID is
ad3b07c1-94c1-4734-ad5b-4e8bd89f9ab7. Successful probes were cleaned up.
Status run f839bbaf-df6a-4ceb-8b97-d62b703b11d3 completed 21:16:12 UTC, reporting
1255.31GiB physical thin-pool free and 0.70GiB on Proxmox local/root.

The normal bkc.lab nginx route points to OpenStack 10.20.0.232:5000, not edge.
Published both pipelines to /srv/bkc/runtime/pipelines and metadata to
/srv/bkc/runtime/dictionaries/pipelines on bkc-swarm-mgr-01. Primary BKC container
14267dce5fb2; worker a5b0f3f846b2. Existing managed SSH key reaches PVE and edge
Kubernetes. Primary verification run c1b4a4c7-34e6-43bc-aa14-4a03403ce727 and
status run 7389c65e-9ad8-4a28-ab87-0c662512b569 were launched for the user's tour.
These are new checks, not fabricated copies of the original provisioning run.

Primary verification completed 21:19:32 UTC; primary status completed 21:19:41 UTC. Both passed. No monitoring/Gitea application migration was performed in the storage runs.
