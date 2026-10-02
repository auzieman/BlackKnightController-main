# Weekend lab walkthrough for OBS

Start in primary BKC at https://bkc.lab.auzietek.com/pipelines, then open
the OKD console at https://sft-console.lab.auzietek.com.

## Story and existing pipeline entry points

| Walkthrough stop | Pipeline / evidence | What to show |
| --- | --- | --- |
| Reuse the office recipes | small-office-foobar-reference, small-office-foobar-services, trixie-workstation-personalize | Service versus desktop provisioning already exists; adapt providers and deployment form |
| Yesterday's light Kubernetes | trixie-openshift-package-smoke, trixie-openshift-host-prepare | Trixie kubeadm VMs147/148/149; kube1/2/3 all Ready on live Sep7 readback |
| Full OKD on server2 | baremetal-openshift-lab-prepare | DNS, media, boot, installation, virtualization, storage and publication stages |
| Console access | okd-lab-edge-publish | IPFire forwarding, nginx TLS, native console/OAuth routes and verification |
| Rescue and storage migration | okd-server2-storage-migrate | Enroll rescue PXE, collect, trial restore, guarded partitioning, restore and acceptance |
| Quota-controlled areas | okd-project-zones | Jinja inputs, staged executable payload, prepare/apply/verify stages and admission receipts |
| Debugging alongside automation | baremetal-openshift-lab-status | Read current cluster, node and edge diagnostics without rebuilding |

The rx-demo deployment recipe exists in the legacy catalog/executor:
`dictionaries/pipelines/Rx_Demo_K3s_Deploy/pipeline.json` and
`services/pipeline_executor.py`. Its manifests now inform the self-contained okd-native-apps pipeline; it is not currently a self-contained `pipelines/rx-demo-k3s-deploy`
directory. There is already a working Swarm registry on edge TCP5001.

## Runs worth opening

- Edge publication acceptance: `f86b72a2-e7ed-4ff3-bdab-34db6950147c`.
- Trial restore initially stopped on metadata differences:
  `cb162b4f-a804-473d-9b52-74ca09df5348`.
- Resume, verify trial and restore root:
  `d83d540d-727a-481a-bb1f-49427d87d0e8`.
- Completed migration after the storage-stage correction:
  `74f38f40-4c76-4452-8e13-264c9dde6e65`.
- Project creation and quota enforcement:
  `4cd4b89d-9874-4ef6-b90b-d38cea39d730`.
- Fresh project verification requested for the walkthrough:
  `6e05cbff-5ead-4733-9a0f-e305174a0475`, complete20:00:13 UTC.
- Fresh cluster/node/edge diagnostics:
  `2b1a713f-14d8-47f3-918f-9d9cdb2c076e`, complete20:01:36 UTC.

The failed runs demonstrate why stage receipts and resume matter. They were
real script failures, investigated and corrected in pipeline source, not hidden
or renamed as successes. The migration retained backup and trial images and
verified file contents, metadata, filesystem health, boot and PVC persistence.

## Current result versus next work

Server2: root384GiB, VM filesystem2TiB, VG free about919GiB. The accepted run
preserved the cluster identity, applied storage through MachineConfig and
passed a PVC write/read test across separate pods. Browser acceptance showed
Virtualization Available with zero alerts.

Three projects exist with tested quotas: bkc-shared-services, bkc-operations,
bkc-workstations. Native BKC and rx-demo now run in operations/shared-services.
The integrated OKD registry is enabled with persistent storage; the edge registry
remains a separate running service. Gitea, SuiteCRM, possible
Kanboard relocation and the RustDesk desktop remain subsequent work.

The laptop has kubectl, oc and k9s, context okd-server2, and a persistent SSH API
tunnel. This workstation bootstrap was performed directly and documented in
`docs/okd-workstation-access.md`; it is not yet a BKC pipeline run. Likewise,
historical edge-cluster notes include direct debugging while BKC was parked.
Distinguish those exceptions from the pipeline-backed work when presenting.

## Live demonstration

Run `okd-project-zones` with `action=verify`: it checks the live budgets and
proves quota admission using server dry runs, without launching pods. Run
`baremetal-openshift-lab-status` for the diagnostic side. Show the historical
installation/rescue runs rather than rerunning their destructive stages for
the recording.

Useful screen views: BKC stage/run history, rendered project template,
project quota usage, OKD Virtualization, then k9s on context okd-server2.
Keep private kubeconfigs, backup contents, terminal credential files and secret
views out of the recording.

Design follow-ons are saved in:
- `docs/pxe-capture-redeploy-and-rescue.md`
- `docs/bkc-native-kubernetes-git-and-storage.md`
- `docs/pipeline-triggers-and-stage-watchers.md`

## Edge storage addition

New BKC catalog entries:

- `edge-storage-prepare`: VM identity/slot guards, disk allocation, guest mounts,
  ns1 NFS export, nine static Retain PVCs and replacement-pod persistence proofs.
- `edge-storage-status`: read-only capacity/mount/PVC inventory for the tour.

Show the defaults and scripts: 128GiB per edge Kubernetes node, 256GiB new NFS
and 64GiB ns1 root relief. Explain physical thin-pool space versus guest/PVC
capacity. This storage work does not deploy the monitoring/Gitea applications.
The first attempt's wipefs option failure and subsequent resume are retained
in BKC, showing that allocated disks are reused without reformatting old disks.
Use the latest successful run receipts before describing acceptance as complete.

Primary BKC tour links (both complete):

- [PVC persistence verification](https://bkc.lab.auzietek.com/pipelines/c1b4a4c7-34e6-43bc-aa14-4a03403ce727)
- [Capacity and PVC inventory](https://bkc.lab.auzietek.com/pipelines/7389c65e-9ad8-4a28-ab87-0c662512b569)

Nine claims passed separate writer/reader pods; NFS also passed across nodes.
704GiB of new virtual disks were allocated. ns1's existing root/NFS filesystem
is now 122GiB, plus a separate 256GiB NFS filesystem. Proxmox's separate root
filesystem remains tight; the status pipeline reports it. Application migration
onto these claims is subsequent work, not part of this acceptance.

## Native BKC and rx-demo acceptance

- [Deployment pipeline, complete](https://bkc.lab.auzietek.com/pipelines/5ede25bb-ffb4-47cc-b3ab-7d69c5f3ad00)
- [Native BlackKnight](https://bkc-okd.lab.auzietek.com/) — existing BKC user database retained.
- [rx-demo UI](https://rx-okd.lab.auzietek.com/) — synthetic prescription bkc-okd-5ede25bb is Approved.

Show okd-native-apps stages: prepare, storage, registry, images, bkc, rx-demo,
routes, expose, verify. Then show native BKC's successful edge-storage-status
run 44678b20-11f0-41d7-8be1-7bf5078debe3: the new worker executed a real SSH-backed
pipeline. Four BKC and eight rx pods were Ready; five app PVCs Bound. Browser
screenshots are in docs/images/okd-native-apps-20260907/.

The earlier failed native worker proof exposed PVC fsGroup changing SSH key
permissions. Show the corrected startup permissions and resume-at-bkc acceptance
as an example of debugging feeding back into the pipeline. Source and runtime
persist on PVC; Git hooks and the NFS mapper are still future integration.

## Console grouping and monitoring follow-up

Native OKD topology now groups workloads as blackknight and rx-demo, with
connection annotations. [Grouping and app verification](https://bkc.lab.auzietek.com/pipelines/1d05cc28-444b-45ba-af09-7b450c9ea85e) completed.

New reviewable pipelines: edge-monitoring-migrate and lab-portainer-reconcile.
The former preserves Grafana settings and migrates telemetry onto the prepared
edge PVCs; retention is seven days per the user's preference. The latter restores
Kubernetes agents, tags environments and repairs the OpenStack agent path. See
their README files for acceptance status and limitations before presenting.

## Monitoring and Portainer acceptance

The edge monitoring tier is now deployed: Grafana, Prometheus, Loki and Tempo
on the four retained PVCs. Grafana settings, 20 existing dashboards and one folder
were preserved; the new Kubernetes overview is additional. Active telemetry
retention is seven days. Old Swarm data and incomplete historical copies remain
outside that retention for later cleanup.

- [Grafana: Kubernetes lab overview](https://grafana.lab.auzietek.com/d/bkc-kubernetes-lab)
- [Monitoring cutover acceptance](https://bkc.lab.auzietek.com/pipelines/6cef1877-577d-4598-85b9-40469a9ff76c)
- [Overview deployment and verification](https://bkc.lab.auzietek.com/pipelines/4816338f-5ce5-4e28-8bed-5c93deeb79cc)
- [Portainer environment reconciliation](https://bkc.lab.auzietek.com/pipelines/93af6b0c-2804-4f74-b284-4c69c1427c37)

Nine edge node/kubelet/cAdvisor targets and OKD federation passed. Synthetic Loki
logs and Tempo traces were written and queried successfully. Four monitoring
PVCs are Bound. Existing public ports and the Grafana HTTPS hostname are retained.
The screenshot docs/images/edge-monitoring-20260907/grafana-kubernetes.png shows
live charts. Cluster-wide Kubernetes log shipping is not installed by this run.

Portainer has four working environments with meaningful names/tags: Lab Edge
Swarm, Edge Trixie Kubernetes, OpenStack Docker Swarm, Server2 OKD. The former
server2 ESXi environment is retired following the OKD rebuild. Its old agent is
not a new outage. The old ESXi and replaced K3s scrape jobs were removed by the final cleanup run; all 22 active targets are up.

Final tour receipts:

- [Monitoring, active target cleanup and acceptance](https://bkc.lab.auzietek.com/pipelines/eb30b537-83e9-4465-879f-f2dc01fb6ee7)
- [Portainer, active environments and retired ESXi label](https://bkc.lab.auzietek.com/pipelines/ff6d5366-f435-4919-b8c9-ecf3568b47bc)

## What runs where

| Location | Live services | Prepared / planned |
| --- | --- | --- |
| Server2 OKD | Native BKC, rx-demo, persistent image registry, virtualization operator | Workstation VM, SuiteCRM, possible Kanboard relocation, Git/NFS development integration |
| Edge Trixie Kubernetes | Grafana, Prometheus, Loki, Tempo, node collectors, Portainer agent | Gitea and package hosting; their PVCs are ready |
| Edge Swarm | TLS/landing page, Portainer, existing registry, fallback BKC, monitoring port forwarding | Original monitoring services retained at zero replicas |
| Server1 OpenStack Swarm | Primary BKC, micro-blog canary, OpenWebUI, infrastructure services | Future explicit BKC cutover |
| ns1 / Proxmox | PXE, DNS, NFS, new storage capacity, private management/metrics relays | Further image/redeploy and backup automation |

The expanded private operator reference is docs/codex-lab-operator-memory.md.
The edge landing page groups retired ESXi destinations separately as grey,
non-clickable Deplatformed cards and links to the current native apps/monitoring.
Publishing is through lab-edge-catalog, with previous HTML configuration retained.

[Edge catalog publication and corrected verification](https://bkc.lab.auzietek.com/pipelines/e8400c11-bd19-4048-9005-ba6862a55038).
Browser screenshot: docs/images/edge-monitoring-20260907/edge-catalog.png.
The first receipt's false positive on Portainer's ESXi history text is retained;
the final check examines actual link destinations.

### Telemetry and topology follow-up

Open [the detailed lab topology](https://grafana.lab.auzietek.com/d/bkc-lab-topology) for compute boundaries, application dependencies and monitoring/storage paths. Then show [BKC activity](https://grafana.lab.auzietek.com/d/bfppoy5unfpxcf) and [Rx executive flow](https://grafana.lab.auzietek.com/d/rx-executive-flow).

The BKC `edge-monitoring-migrate` collector stage now adds five Telegrafs (edge kube1–3, AI factory and physical OpenStack), connects OKD rx-demo metrics, and pins Grafana plugins with an offline pre-init cache. Prometheus has 28 active scrape targets. Native BKC resource metrics and primary/native HTTPS readiness are separate checks. The pipeline verifies a synthetic rx approval through its read model as well as Loki/Tempo write-and-query checks. Seven-day retention remains in place.

The topology distinguishes running services from planned Gitea/mirroring/packages, SuiteCRM, Kanboard migration and the workstation VM. OpenStack guest container telemetry and cluster-wide Kubernetes log shipping are still distinct coverage gaps; the optional Rx load generator is not deployed.
