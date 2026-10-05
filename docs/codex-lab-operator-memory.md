# Codex Lab Operator Memory

This is the quick scan file for Codex/operator sessions before touching lab
power, BKC runners, SSH tunnels, or private lab services.

## R730 consolidation — October 2, 2026

R730 now boots restored bare-metal OKD 4.22.0-okd-scos.9 as `openshift01`
(former server2 identity), management `10.20.0.241` and service
`192.168.2.241` on one NIC. 128 GB RAM, 40 threads; donor serial S402DVMR
has independent EFI/boot and 1 TiB root. UEFI OKD-R730 0004 is first,
Debian 0001 remains second. Device names changed after reboot: identify disks
by serial/UUID, never remembered sdX names. Preserve both original disks,
September 7 XFS/etcd backup on Debian and the separate vg_llm mirror.

Health acceptance: all 34 operators Available, none Degraded/Progressing;
all aggregated APIs available, current node heartbeat, KubeVirt Available,
cluster DNS working, no failed host services and zero exposed ECC counters.
Five old failed installer pods are historical September 7 attempts. Verified
client/serving CSRs were approved after checking cluster/node identity;
remaining signer trust reconciled automatically. Legacy OS-image PVC capacity
still describes the former 3349 GiB filesystem; VM capacity must be replanned.

Native BKC is restored at https://bkc-okd.lab.auzietek.com/ with four Ready
pods, retained 100 GiB data and 8 GiB Redis claims backed by directories on the
OKD root (not hard quotas). User approved copying edge private runtime and
credentials; SQLite online backup, integrity check, HTTPS readiness and actual
jobs through both queues passed. The pinned recovery image is retained in the
private edge registry and imported into node storage; re-import if evicted until
TLS registry integration is established. No cluster-wide insecure registry
setting was added. Native and edge instances are independent snapshots.

The main https://bkc.lab.auzietek.com/ now reaches the working edge fallback,
not the retired OpenStack .232 host. Console/OAuth/native-app nginx upstreams
use 10.20.0.241:443 through ns1 with TLS verification; old IPFire .80:10443 was
unreachable. Catalog lists the R730 and disables retired or unrestored links.
Gitea stays on edge Kubernetes. Existing pipelines still assuming factory .130
or retired OpenStack need adaptation before execution.

Ollama VM `ai-services/ollama` is running with runStrategy Always, 12 vCPUs,
32 GiB RAM, an imported 80 GiB Ubuntu 24.04 boot disk and 10.20.0.130.
Secondary OVN localnet uses the existing physnet:br-ex mapping. Preserved
vg_llm/data (500 GiB) was fully synchronized before reboot and is attached
as a Retain raw-block PVC. Never mount it on the host while the VM runs.
All 11 model manifests and referenced blob sizes were checked read-only.

The approved R730 reboot completed successfully. Master MCP is Updated,
not Degraded; both RTX 3060 Ti functions are bound to vfio-pci and allocated
to the guest. IOMMU groups contain only the expected GPU/audio functions.
MachineConfig 99-master-ollama-vfio rendered as
rendered-master-0159729fb30470b68ee05e07e8dabcb4. No forced power cycle was needed.
The fresh etcd/static-resource backup remains in the private pre-reboot-backup
directory. The guest sees the GPU and preserved ext4 model volume.

Initial cloud-init apt update stalled on IPv6 advertised by the shared LAN.
Guest netplan disables RA/DHCPv6 and apt forces IPv4. The initial stalled apt
was terminated; provisioning completed under bkc-ai-setup-final.service.
Cloud-init retains the original failed bootstrap status; actual setup and
service verification passed. Guest reboot activated kernel 6.8.0-146-generic
and NVIDIA 580.178.04; nvidia-smi reports the RTX 3060 Ti and 8192 MiB VRAM.
Ollama v0.35.1 serves all 11 preserved model entries. GPU inference passed;
a warm qwen2.5-coder:1.5b sample produced 23 tokens at 126.14 tokens/sec
(0.31 seconds request time; one short sample, not a broad benchmark).
Open WebUI v0.11.4 is healthy; generated admin login and model listing passed.
The edge upstream is 10.20.0.130:8080 and the catalog links to
https://openwebui.lab.auzietek.com/. Signups are disabled. Private operator
login receipt is ollama-vm/private/webui-login.json outside this repository.
llmfit v1.1.16 is installed in the guest; run llmfit for the TUI. JSON fit
recommendations are estimates; several results have unsuitable formats or
hardware assumptions and must not be treated as validated Ollama candidates.
Guest SSH uses auzieman and the BKC key, with separate known-hosts file
/app/runtime/ollama-vm-known-hosts in the edge BKC worker.
Do not reclaim the original Debian disk.
Reusable source: ops/lab-recovery/ollama-vm-20261002/; render scripts expect
GPU_SCRIPT or PUBLIC_KEY/GUEST_SCRIPT supplied by the caller as documented.

Receipts: operator workspace `lab/consolidation-20261002/`; repeatable recovery
scripts under `ops/lab-recovery/20261002/`. Private seeds and keys stay off Git.

## Private source recovery — October 2, 2026

Gitea is deployed on edge Kubernetes, namespace/deployment `gitea`; the older
September 7 snapshot below predates this installation. Its UI is
`https://lab.auzietek.com/gitea/` and Git SSH is `192.168.1.14:30222`.
The AlpinE laptop initially resolved the hostname to unreachable public IP
74.208.50.93 because its Fedora-era hosts override was missing. On October 2
the mapping `192.168.1.15 lab.auzietek.com` was restored in `/etc/hosts`; both
the landing page and Gitea returned HTTP 200 with normal TLS validation.
This service is outside the R630/R730 consolidation targets.

Private repository: `ssh://git@192.168.1.14:30222/auzietek/BlackKnightController.git`.
Recovery branches are `recovery/workstation-20261002`, `lab/deployed-20261002`,
and `okd/deployed-20261002`, plus dated R730 source refs. Deployed snapshots
include authored runtime pipeline/service files; credentials and mutable
database/dictionary state were excluded. See each deployed branch's
`RECOVERY-SNAPSHOT.json` for the captured-file hashes and scope.

R730 AUZiX source recovery is in private `auzietek/AuziX`. Three dirty source
checkouts were committed on recovery branches before transfer. Existing build
mirror refs, model-arena/e-menu heads, and filtered non-Git authored source
trees are preserved separately under `recovery/r730-*`.

Private development and recovery belong in Gitea. GitHub receives only an
explicitly reviewed, filtered public branch; never push all recovery refs or
enable full push mirroring to GitHub. Detailed verification receipts are in
the operator workspace `lab/consolidation-20261002/`.

## Current lab services — September 7, 2026

This is a dated acceptance snapshot, not a substitute for checking live state.
The former server2 ESXi environment was replaced by native OKD; do not treat its
old .114/.121 endpoints as a new outage or power it on to repair Portainer.

| Area | Current role | Operator entry point |
| --- | --- | --- |
| Server1 / OpenStack | Primary BKC and OpenStack Swarm | https://bkc.lab.auzietek.com/ |
| Server2 / OKD | Native BKC, rx-demo, persistent image registry, KubeVirt | https://sft-console.lab.auzietek.com/ |
| Native BKC | PVC-backed source/state, web reload, normal/slow workers | https://bkc-okd.lab.auzietek.com/ |
| rx-demo | Native workflow app, SQL, RabbitMQ, Redis, telemetry collector | https://rx-okd.lab.auzietek.com/ |
| Edge Kubernetes | Three Trixie kubeadm nodes, monitoring tier | https://grafana.lab.auzietek.com/d/bkc-kubernetes-lab |
| Edge Swarm | Landing page/TLS proxies, Portainer, old registry, fallback BKC | http://192.168.1.15:8080/ |
| Portainer | Four active environments: edge Swarm, edge kube, OpenStack Swarm, OKD | https://portainer.lab.auzietek.com/ |
| ns1 / Proxmox | DNS, PXE, NFS, management access and durable guest disks | Existing lab aliases and BKC storage pipelines |

The edge cluster is plain kubeadm/Trixie despite historical OpenShift pipeline
names: kube1 .14, kube2 .59, kube3 .239 on 192.168.1.0/24. Server2 is native OKD,
node openshift01, management10.20.0.241 and service192.168.2.241. The laptop's
okd-server2 context uses its persistent API tunnel; the factory retains cluster
admin tooling. Do not expose kubeconfigs, credentials or backup contents on OBS.

### Storage and monitoring

- Edge: 128GiB new local disk per kube node; ns1 256GiB new NFS plus 64GiB root
  relief. Nine Retain PVCs were accepted. Monitoring occupies Grafana8GiB,
  Prometheus80GiB, Loki96GiB, Tempo16GiB; Gitea/shared-service claims are prepared.
- Server2: 384GiB root, 2TiB application/VM filesystem, about919GiB VG free at
  initial acceptance. Static bkc-app-local PVs hold registry40GiB, BKC100GiB,
  BKC Redis8GiB, SQL20GiB, RabbitMQ8GiB, rx Redis4GiB. VM class remains bkc-local.
- These are local retained volumes, not replicated storage or hard directory quotas.
- Monitoring moved to edge Kubernetes. Prometheus, Loki and Tempo keep seven
  days of active telemetry. Grafana retained20 dashboards and one folder, plus
  the new Kubernetes overview. Old Swarm data/partial copies remain for later
  cleanup and do not expire under the new services' retention.
- All22 active scrape targets passed after removing retired ESXi/K3s jobs. Nine
  new edge node/kubelet/cAdvisor targets and read-only OKD federation are included.
  Loki log and Tempo trace write/query checks passed. No cluster-wide Kubernetes
  log shipping agent was added; rx uses the retained Loki/Tempo endpoint URLs.

### Management paths and pipeline receipts

Primary bkc.lab currently reaches10.20.0.232, not the fallback192.168.1.15:5000.
A BKC worker reaching its own OpenStack floating IP must go through ns1; direct
hairpin SSH times out. OpenStack Portainer agent9001 uses Swarm ingress so agent
task placement does not invalidate the fixed manager endpoint. OKD agent TLS is
forwarded via ns1:19093, metrics via ns1:19094, with scoped firewalld rules and
supervised socat relays. Failed systemd socket listeners are disabled.

- okd-native-apps: deployment, registry, routes, topology grouping and functional
  approval/native-worker checks. Original acceptance5ede25bb-ffb4-47cc-b3ab-7d69c5f3ad00;
  topology1d05cc28-444b-45ba-af09-7b450c9ea85e.
- edge-monitoring-migrate: seven-day telemetry, collectors, stable public ports.
  Final active-target cleanup eb30b537-83e9-4465-879f-f2dc01fb6ee7.
- lab-portainer-reconcile: healthy agents, meaningful names/tags, retired ESXi.
  Final run ff6d5366-f435-4919-b8c9-ecf3568b47bc.
- lab-edge-catalog: current landing-page links and disabled retired destinations.
- edge-storage-prepare/status: disk/PVC acceptance and read-only capacity checks.

Gitea/package hosting, BKC Git hooks/NFS mapper integration, SuiteCRM, possible
Kanboard relocation and the sample OKD workstation VM remain planned. Do not
present storage preparation or template availability as those apps being deployed.

See [walkthrough](weekend-lab-walkthrough-2026-09-07.md),
[monitoring pipeline](../pipelines/edge-monitoring-migrate/README.md), and
[Portainer pipeline](../pipelines/lab-portainer-reconcile/README.md).

## First rule

Do not infer the active control surface from memory. Check the runner and the
current repo notes first:

```bash
ops/lab-power.sh preflight
ops/lab-power.sh status
ops/lab-power.sh check-autostart
```

## IPMI rule

IPMI is always spoken from `ns1` into the lab-management side. Do not try to
infer BMC state from the laptop, edge BKC, public DNS, OpenStack, or Docker
contexts.

The pattern is deliberately boring, but the ipmitool transport is an observed
per-BMC detail, not a lab identity rule:

```text
operator/current BKC runner
  -> ssh root@192.168.1.10  # ns1
      -> ipmitool -I <observed-transport> -H <bmc-ip> -U root ...
```

`ns1` is also the truth source for DHCP leases, ARP/neighbors, and which host
claimed which address. If an OS IP is reachable but the BMC/IPMI IP is not,
state that split plainly; do not invent a different power-control story.

Observed 2026-08-23:

- `server1` / `10.20.0.119`: BMC reachable; `ipmitool -I lanplus` with the
  shared lab IPMI secret reports chassis state. Basic `lan` failed.
- `server2` / `10.20.0.102`: BMC reachable; `ipmitool -I lanplus` with the
  shared lab IPMI secret reports chassis state. Basic `lan` failed.
- `r730-ai-01` OS / `10.20.0.130`: reachable; SSH, Docker, and Ollama can be
  healthy even when the BMC is dark.
- `r730-ai-01` BMC / `10.20.0.115`: dedicated iDRAC/BMC link. On 2026-08-23
  it was dark because of a loose cable; ns1 had no ARP and both `lan` and
  `lanplus` failed below authentication. After reseating, `.115` answered ping,
  22, 80, 443 and appeared as MAC `44:a8:42:3f:52:bc`; `ipmitool -I lanplus`
  reported chassis power on. Do not chase credentials while `.115` is
  unreachable; verify cable/link/ARP first. The OS side at `.130` can be alive
  while the BMC side is unplugged.

Use the current BlackKnightController checkout on the laptop or a current BKC
runner image. A stale edge BKC container may have an older `/app` checkout and
unseeded SSH host keys.

## BKC CLI / paper-trail rule

Use `bkc-cli` or a BKC-visible pipeline for remote actions by default. The goal
is to leave a receipt: rendered script/config, target, stdout/stderr, status,
validation, and run history.

Direct shell is acceptable for:

- read-only inspection;
- bootstrap checks when BKC itself is down;
- one-off hypothesis proof before converting the step to a pipeline.

Direct shell is not the durable fix path. If the command changes state and will
be repeated, fold it back into BKC/pipeline logic. See
`operator/bkc-cli-first.md` and `docs/codex-bkc-operating-notes.md`.

The laptop may not have BKC Python dependencies active. Prefer the BKC runtime
container or proper BKC service/CLI environment for `bkc-cli` actions.

## BKC render-first rule

BKC is not just a remote shell runner. Treat scripts, configs, package metadata,
desktop entries, system units, source fragments, and even small C/Lua/Python
programs as render targets.

The durable pattern is:

```text
intent JSON + target facts + Jinja/template
  -> BKC renders the exact artifact server-side
  -> BKC records the rendered artifact/checksum
  -> BKC stages it to the target
  -> BKC chmod/chown/compiles/places/runs as the artifact type requires
  -> BKC collects stdout/stderr/status/facts
  -> BKC cleans up or preserves evidence by policy
```

Do not think of interpreted scripts as monoliths. They are no different from an
HTML template: loopable, dynamic, argument-driven logic rendered on demand.

For AUZiX this means package-bot checks, installers, package hooks, menu
entries, validators, build scripts, and ISO/disk install runners should be
compiled from intent whenever they are target- or profile-dependent. AUZiX may
keep standalone sample scripts for users without BKC, but BKC mode should
prefer rendered artifacts.

If troubleshooting discovers a new rule, fold it back into one of:

- a JSON intent/defaults file;
- a Jinja/template artifact;
- a package contract;
- a BKC pipeline stage;
- an adapter rule for OS/package-tool behavior.

See `docs/architecture/bkc-intent-adapter-package-ops.md`.

## Mental map

- `.9` / `root@192.168.1.9`: Proxmox core VM state.
- `ns1` / `root@192.168.1.10`: private lab bridge, DHCP, PXE, IPMI execution,
  and routing vantage point.
- `lab-edge` / `root@192.168.1.15`: edge Docker swarm, nginx, registry,
  fallback BKC.
- `bkc.lab.auzietek.com`: intended OpenStack-hosted BKC, not the stale edge
  fallback container.
- `server1` / `10.20.0.240`: OpenStack/bare-metal lane.
- `server2-esxi` / `10.20.0.114`: ESXi host.
- `esxi-swarm-mgr` / `10.20.0.121`: ESXi-hosted Docker swarm manager.
- `r730-ai-01` / `10.20.0.130`: AI/Ollama worker OS address.
- `r730-ai-01` BMC / `10.20.0.115`: iDRAC/IPMI address.

## Usual hiding spots

- `ops/lab-power.sh` — lab wake, wait, park, preflight, `.9` autostart checks.
- `pipelines/lab-bringup-health-gate/README.md` — LAB 00 runbook and repair
  boundaries.
- `ops/workstation-ssh/README.md` — named SSH aliases, Docker contexts, and
  local tunnel ports.
- `ops/workstation-ssh/bkc-lab.conf` — exact SSH alias map.
- `operator/r730-ai-01-bringup.md` — R730 DHCP/PXE/BMC/IPMI notes.
- `pipelines/baremetal-ai-lab-worker-prepare/README.md` — R730 AI-worker role
  and BMC proof notes.
- `pipelines/ipfire-lab-edge-prepare/memory/fragments.json` — ns1/IPFire edge
  ownership guardrails.

## Runner sanity

If running from inside BKC:

```bash
pwd
git rev-parse --short HEAD 2>/dev/null || true
sed -n '1,80p' /app/ops/lab-power.sh
ops/lab-power.sh preflight
```

If the script only lists server1/server2 or lacks `wait`, `preflight`, r730, or
OpenWebUI checks, that container is stale. Rebuild/redeploy it or run from the
current repository checkout instead.

Fresh ephemeral containers should use `LAB_SSH_STRICT=accept-new`, the script
default. If a host was intentionally rebuilt and SSH says host identification
changed, repair the specific lab entry only:

```bash
ssh-keygen -R 192.168.1.10
ssh-keygen -R 192.168.1.15
ssh-keygen -R 192.168.1.9
```

Do not blanket-disable host-key checking for public or unknown hosts.

## Power/control boundaries

Allowed during normal bring-up:

- power on known bare-metal hosts through `ops/lab-power.sh start`;
- power on already-known VMs;
- restart already-known services;
- refresh stale SSH host keys for known lab hosts only;
- record evidence fragments.

Do not do these without explicit repair mode:

- reclone VMs;
- rerun destructive PXE;
- wipe or repartition disks;
- change firewall ownership/policy;
- rewrite DHCP reservations.

### Monitoring refresh and detailed topology — September 7, 2026

- Grafana topology: `https://grafana.lab.auzietek.com/d/bkc-lab-topology`, with focused diagrams for entry points, edge/PVC placement, OpenStack VMs/BKC, OKD projects, rx application flow, metric relays and access/log/trace paths. BKC activity keeps UID `bfppoy5unfpxcf` and links to the detailed map. Planned Gitea/mirror/package services, SuiteCRM, Kanboard migration and a workstation VM remain explicitly planned; retired ESXi is not an active target.
- `edge-monitoring-migrate`, `action=apply`, `start_at=collectors` now owns additional host enrollment, rx metrics connectivity, dashboard JSON and plugin pre-init. Earlier accepted refresh `f91ae63b-c038-4a65-afca-5c2c320fc8fd` verified 28/28 Prometheus targets and an rx approval through its read model. Run `a5fedf64-95d7-442f-a567-87db235a96ef` added live HTTPS readiness probes for primary BKC, native BKC, rx UI and rx API, all returning HTTP 200.
- Five added Telegrafs: kube1 `.14`, kube2 `.59`, kube3 `.239`, AI factory `10.20.0.130`, physical OpenStack `10.20.0.240`. Service `bkc-telegraf`, UID `bkc-telegraf`, config `/etc/bkc-telegraf/telegraf.conf`, binary `/opt/bkc/telegraf/1.38.3/telegraf`. Existing ns1, PVE and Swarm agents remain intact. This covers the physical OpenStack host; it does not add per-container metrics for every OpenStack guest.
- ns1 scoped metrics relays: `bkc-metrics-rx.service` LAN port 19095 → OKD 30964; `bkc-metrics-factory.service` 19096 → factory 9273; `bkc-metrics-openstack.service` 19097 → OpenStack host 9273. ns1 uses source `10.20.0.10` on the management network. OKD application metrics service: `bkc-edge-rx-metrics` in `bkc-shared-services`.
- Prometheus jobs `bkc-telegraf-hosts` and `rx-demo-okd-otel` retain host/cluster identity. Authenticated OKD federation now also exports BKC project readiness, CPU and memory. Rx dashboards use `cluster="okd-server2"`; synthetic-load panels are optional, with no loadgen deployed. No Kubernetes-wide log agent has been added.
- Grafana retains version 11.1.4. Required Grafmaid 1.0.6 and Flow 1.20.1 plugins are declared in pipeline defaults. SHA-256-pinned archives from the original retained deployment are cached at `/srv/bkc-pv/grafana/bkc-plugin-cache`; the non-root init container installs missing plugins from that cache. This matters because the Grafana pod currently has no public-internet route. The old SingleStat/pie-chart dashboard uses native panels now, retaining its UID.
- Dashboard assets live under `pipelines/edge-monitoring-migrate/assets/`; ConfigMap projection and Grafana's 30-second provisioning scan can delay visible updates. Acceptance must inspect rendered Mermaid content as well as missing-plugin messages: an absent optional loadgen previously left an unquoted placeholder that broke Mermaid parsing.
- Final dashboard-only acceptance `6fc225a3-70eb-4268-b4bb-53861ccabf12` completed. It verified all staged dashboards through Grafana's API (including legacy UID-less files), both plugin archives with an empty-directory installation, 28 healthy scrape targets, and a completed synthetic rx approval. Earlier failed attempts remain in BKC with their template-helper / legacy-UID diagnostics.

### Shared BKC theme — September 7, 2026

`bkc-theme-refresh` completed run `4cf3019f-bec7-44ff-83ba-5fe8ebb8d95f` across primary OpenStack, edge fallback and native OKD. All three now serve the shared BlackKnight/Auzietek · Lancelot theme, including `/resources`. Swarm web presentation files are immutable Docker configs; native files persist on its code PVC. Each instance retained its own resource-graph module with a marked theme hook. Workers/executors were not replaced.

Source: `static/`, `html_templates/`, and the theme pipeline's corresponding `assets/`. Update the packaged assets with future theme edits. Pipeline inputs support preview/apply/verify and all/primary/edge/okd. Private original files, service snapshots and receipts are under `/var/tmp/bkc-theme/<run-id>/` on each management host. See `notes/lancelot-theme-rollout-2026-09-07.md` for validation details. Resource inventory descriptions were not changed by this visual rollout.

### 2026-09-07 — OpenShift / Kubernetes inventory feed

Primary BKC now consumes a separate tenant `kubernetes_inventory.json` through `services/kubernetes_inventory.py` and the resource graph. Pipeline `lab-kubernetes-inventory` performs collect → publish → enable → verify. It reads server2 OKD through the factory's existing `oc`/kubeconfig and plain edge Kubernetes through kube1's `kubectl`/admin.conf. Remote collectors use environment configuration and are removed after capture. Both clusters must succeed before atomic publication. Secret/config contents and pod environment/specs are excluded.

First successful run `3e9aec07-5ff4-46fa-9244-d31aa4dd1ee7`: OKD 704 objects (1 node, 80 namespaces, 151 pods, 9 PVCs/9 PVs, 16 routes); edge 95 objects (3 nodes, 10 namespaces, 23 pods, 9 PVCs/9 PVs). No live KubeVirt VMs returned. Counts are observations, not fixed expected totals. Cluster-scoped UID identities and actual owner, placement, route and storage relations prevent cross-cluster name collisions. Full inventory is browsable at `/inventory?q=okd-server2` and `/inventory?q=edge-kubernetes`; resource/PVC inspection uses the existing tree/relationship views. The overview canvas remains a reduced projection.

Primary web gets two immutable Docker configs for the graph integration, with per-run service-spec/source backups on the management host and rollback on acceptance failure. Ordinary refreshes need no web restart. This does not synchronize edge fallback/native BKC instance databases. Snapshots are currently on demand and show stale after 24 hours. This does not turn pods into SSH host-rule entries. See `pipelines/lab-kubernetes-inventory/README.md` for receipts and limitations.

Inventory acceptance: corrected rollout `fde10539-6b0f-4c3a-bac3-d2fdf8a84bd3` COMPLETE; unchanged repeat `84ddce73-a52a-4934-81d1-bf507b0e51bb` COMPLETE with primary web container `b84b7298dc5a` unchanged. Four inventory unit/regression tests and two existing Cytoscape checks passed; four UI routes rendered 200. All 18 observed PVCs were Bound. Failed intermediate run `8c628a3a-9591-40e1-8b1c-24895aed1077` exposed config removal by ID and unguarded rollback; use config name for replacement, and rollback only when the service spec actually changed. Regression test preserves prior service on rejected updates.

Cytoscape follow-up: the first inventory feed only reached the inventory tree. The workbench had both a type filter/display cap and stale hard-coded expansion packs. `project_workbench` now adds explicit Server2 OKD / Edge Kubernetes roots after the cap and generates expansion packs from inventory relationships. Cluster groups divide nodes, application/system namespaces, storage and operators; object expansion shows containment, ownership, placement, mounts and bindings. All 801 observed records are reachable from the two roots. A small marker-delimited JS hook merges these packs into the existing workbench, replaces server2's ESXi expansion with OKD, and sends inventory object inspection links to `/inventory`. Pipeline enable preserves and patches live `routes/beta_ui.py` and `static/beta/beta.js`, retaining original backups and theme hooks. Initial projection rollout failed its UI acceptance on a colliding Service `type` fact; corrected by keeping graph type separate from resourceType, with fixture coverage and complete live-snapshot validation.

Portainer updated October 2, 2026: CE 2.45.1 on lab-edge, with matching
2.45.1 agents on Edge Trixie Kubernetes and restored R730 OKD. Existing admin
login, HTTPS route and API access to all three active environments verified.
Retired ESXi and OpenStack entries remain explicitly labeled retired.
Stopped-data backup and original service/compose definitions are private on
edge at /var/lib/bkc/portainer/upgrade-20261002/. Restore the pre-upgrade data
before downgrading; image-only rollback is insufficient after DB migration.
Live compose /srv/stacks/portainer/docker-compose.yml pins the image digest.
The legacy lab-portainer-reconcile dispatcher still assumes the retired
factory/OpenStack hosts; do not run its full workflow without adapting those
paths. Recovery manifests/scripts are ops/lab-recovery/portainer-20261002/.

October 3 power-loss recovery: OKD operators and node recovered without an
additional reboot. vg_llm/data initially reported DA and a refresh-required
member; both physical disks passed short direct reads, metadata was backed up,
and lvchange --refresh restored AA / 100% / idle. This does not prove full-disk
hardware health. Both WWNs were registered with lvmdevices because the CoreOS
device allowlist was empty and dmeventd could not find vg_llm. Monitoring is on.
WebUI and Ollama health checks passed. At initial diagnosis native BKC was ImagePullBackOff:
192.168.1.15:5001 serves HTTP, while OKD image.config cluster spec is empty.
Automatic approval review blocked the persistent insecureRegistries exception;
User subsequently explicitly approved the exact exception; it is now applied
and BKC has recovered (see the later record below). Recovery metadata is private on the R730
at /var/lib/bkc/recovery-20261003; local evidence is lab/recovery-20261003/.

October 3 lab power revision: edge runtime/catalog lab-power-control now uses
ops/lab-power.py via the shell wrapper, copied beside run-lab-power.sh. Only
the R730 (service tag 4XC6282, core@10.20.0.241) is a power target. No IPMI or
retired R630 actions; shared-LAN routing is used unchanged. start gives manual
power-on instructions and restores saved VM policies after control-plane and
mirror gates. stop saves policies, halts managed VMs, waits for VMI removal,
and schedules OS poweroff; no live shutdown/start was tested or executed.
Eight mocked safety/behavior tests pass. Live status from edge worker passes
host/control-plane/mirror/AI checks and correctly fails for native BKC 503.
Live pre-change backup: edge /var/lib/bkc/lab-power-backups/1791038574269830225.
See pipelines/lab-power-control/README.md for interrupted-stop recovery.

October 3 follow-up: user explicitly approved HTTP image pulls specifically
from 192.168.1.15:5001. Patched image.config.openshift.io/cluster preserving
other settings. MCP converged to rendered-master-9dd2f7831405f8406461d97cfbf3de7d;
restarted only the three failed BKC deployments; all four BKC pods are Ready.
Browser TLS for bkc-okd and openwebui remains valid Let's Encrypt, expiring
October 30; that is separate from the private registry's HTTP endpoint.
WebUI raw function-call JSON was observed in Qwen 7B chats. Direct Ollama
without tools returned prose. Disabled meta.capabilities.builtin_tools only
for qwen2.5-coder:7b, :7b-vscode-8k and :7b-vscode-12k via model override API.
Authenticated WebUI chat with session metadata then returned prose without
tool calls. Existing chat history was preserved; refresh and use a new chat.
Private SQLite backup and verification receipt on the AI VM:
/var/lib/bkc-ai-setup/webui-chat-fix-20261003/. Other models/agent tools unchanged.

October 3 resale USB PERC preparation: build-usb.py --perc-tools bundles static
Dell perccli64 007.0127 and jq 1.8.2 for offline use. Current target remains
server1 R630 MAC 80:18:44:de:fd:38, reduced 16 GB, sole ST1200MM0088 SAS HDD.
Only after MAC/chassis/RAM checks: require one H730/H730P Mini, inventory one
physical disk, record serial, delete existing virtual disks and foreign config,
convert unconfigured-good to JBOD, and recheck disk identity/state. Unexpected
inventory or failed commands stop installation. No controller factory reset,
firmware changes, forced bad-disk recovery, or full-disk overwrite. Logs copied
to installed /var/log/resale-perc*. Hardware PERC execution is not yet tested.
Five offline mock/guard tests pass, including zero mutations on unexpected
physical-drive count. Static tools run in an empty chroot; embedded initrd
contents verified. Build: lab/consolidation-20261002/trixie-usb/server1-perc-quick-build.
Dell download: https://dl.dell.com/FOLDER04470715M/1/perccli_7.1-007.0127_linux.tar.gz
Archive SHA256: 9cf8080a60cc8b45002d86762b0a7bd869b15ade94777d29ac838c72098cedb7
CLI SHA256: 9c13b000aa56b4240c5b4bc677b191405308522ed75104f0d10e6c1118ef1329
jq: https://github.com/jqlang/jq/releases/download/jq-1.8.2/jq-linux-amd64
jq SHA256: b1c22172dd303f3be49e935aa56aa48a8b7a46e0bc838b4997d3bb451495870f
Private credentials retained; binaries and generated media are not committed.
Obsolete preliminary and original full-wipe generated ISOs removed to free
build space; source, receipts, credentials and previous quick ISO retained.

October 5 installer troubleshooting: USB still reportedly hangs at partitioning
0%; no installer log received, so root cause remains unconfirmed. New builder
ops/lab-recovery/r630-trixie-7040/build-interactive-usb.py uses Debian's native
newt TUI at medium priority, DHCP and the ISO's network-console component.
It has NO automatic disk/controller modifications or hardware-identity gates.
Boot defaults to STOP. Choose interactive install, configure network, choose
Continue installation remotely using SSH, and set a temporary installer password.
Connect as installer; use Start menu OR shell. Only one installer-menu session
should be active. PERC and jq are bundled for manual diagnostics; /bkc-status
collects read-only inventory plus syslog into /tmp/bkc-diagnostics/status.txt.
No keys or passwords are baked in. Partitioning and RAID changes are interactive
operator tasks. This is not the previously rejected unguarded automatic eraser.
The previous guarded builder's silent infinite waits were replaced with an
error on tty2 and a diagnostic shell; those edits do not change the existing USB.
Current new build directory: trixie-usb/interactive-build-20261005. SanDisk was
not attached to the laptop during preparation; writing and hardware boot await
its return. Removed only obsolete server1-quick-build generated ISO for space;
its receipt/credentials/source and latest PERC ISO remain available.
Reference: https://www.debian.org/releases/trixie/amd64/ch06s03.en.html#network-console

October 5 USB follow-up: user reinserted the SanDisk Cruzer Glide serial
03001919041721081205. Interactive ISO written to that exact 15376318464-byte
USB and all image bytes read back successfully, SHA256
eb204e47315f833ca7563e5fc5adb293906dc62047decedc51be4ed9e1366905.
Receipt: trixie-usb/usb-interactive-write-receipt.json. Hardware boot and SSH
connection are still pending. Current USB is interactive, not the PERC-auto ISO.

October 5 live R630 repair: installer reachable via ns1 at 10.20.0.111,
not directly from laptop. Service tag 3TTDHL2, NIC 80:18:44:de:fd:38.
Bundled old perccli crashes with vsyscall=none; Linux sda had failed 3.35 TB
RAID-0 and sector-zero I/O errors. User cabled uplink directly to dedicated
iDRAC 10.20.0.119. Verified sole ST1200MM0088 serial S400B4RQ, deleted
Disk.Virtual.0:RAID.Integrated.1-1 with realtime job JID_912344097397, then
converted bay 0 to Non-Raid with realtime job JID_912346225496. Both jobs
Completed 100%; final disk status Ok, Non-Raid, 1117.81 GB, RAID use 0.00 GB,
no predicted failure. Virtual-disk query returns none (STOR0104). No reboot
requested. Installer disk reads await moving lab uplink back to NIC1.
No software bridge was configured; ports 2–4 do not yet forward traffic.
Receipt: lab/consolidation-20261002/server1-nonraid-verification-20261005.json.

October 5 R630 3TTDHL2 installation completed and disk boot verified.
Linux sees the correct ST1200MM0088 Non-RAID disk; initial-sector read passed.
Installed minimal Debian 13, kernel 6.12.107+deb13-amd64, UEFI GRUB, SSH, sudo,
CA certificates and D-Bus; no desktop. Root /dev/sda2 ext4, EFI /dev/sda1,
swap /dev/sda3. Debian Boot0004 first in firmware order. Reboot returned at
10.20.0.117 via ns1 (new DHCP lease), hostname r630-trixie-fd38. Authenticated
owner login verified root on internal disk, SSH/D-Bus active, zero failed
units, no kernel disk I/O errors, 750 MiB root used. First-login verification
required changing the old generated password; current PRIVATE credential is
trixie-usb/interactive-build-20261005/installed-owner-login.json. Re-expired
owner password for buyer handoff. No persistent remote access keys added.
HTTPS apt sources retained; bootstrapped ca-certificates with ns1 CA bundle
using a per-command CA option, then removed temporary bundle. Root locked.
Still only quick repartition/install, not a full erase or sanitization.
Evidence: lab/consolidation-20261002/server1-install-verification-20261005.json.
This boot test applies to 3TTDHL2 only, not the other retired R630.

October 5 R730 hard-power-cycle audit: host reachable, OKD control/operator
checks pass, no failed host units, Ollama VM Ready, BKC/WebUI/Ollama HTTP200
and 11 models. Model mirror again DEGRADED DA (not AA), failed member
S402E28Y / WWN 0x5000c500984a7a07, currently sdc/rimage_0. Healthy remaining
member S400XVSB currently sdb. Kernel exceeded read-error threshold for
sector 0 at 14:20:08 UTC and disabled dm-1. A 64 KiB direct physical read
now succeeds; not a full-disk health test. No refresh/repair applied during
this read-only audit. Root cause unresolved and repeated since October 3.
User floated selling R730; no wipe/decommission approval. Live OKD, AI VM,
GPU workload, model storage and BKC local runtime need migration/backups first.
