# Edge monitoring migration

BKC stages: prepare → migrate → collectors → publish → verify. Source versions are deliberately
kept during the move: Grafana 11.1.4, Prometheus 2.53.1, Loki 3.1.1, Tempo 2.6.1.
Upgrades are separate from migration. Target is the three-node edge Trixie
Kubernetes cluster, not server2's OKD management monitoring.

The dispatcher uses environment inputs, renders Jinja forwarding configuration,
stages executable scripts privately, and records receipts. Prepare captures
existing datasource/dashboard configuration and checks cluster identity, PVC
bindings and mounted data filesystems. Runtime credentials never enter Git or
BKC stage output. Existing Grafana settings and users travel with its database.

Migration briefly stops the four source Swarm services and streams Grafana's
quiesced files into its retained PVC, checking each regular file's SHA-256 before
startup. The user prefers only a week of telemetry, so Prometheus/Loki/Tempo
start with fresh data by default. Set preserve_telemetry_history in defaults to
true to use the same full-copy/checksum mechanism for their history if needed.
An incomplete previous seed is moved aside on retry. Source data stays intact.
A deployment failure restores source replicas; an accepted migration is never
reseeded on subsequent applies.

Grafana and Prometheus use kube1's 8/80GiB claims. Loki and Tempo use kube2's
96/16GiB claims. Memory limits are 512MiB/1GiB/1GiB/768MiB respectively. Prometheus,
Loki and Tempo retention is seven days per the user's lab preference; data is
removed asynchronously by their retention mechanisms. PVC capacities are not
hard directory quotas and local persistence does not provide host-loss recovery.

Existing scrape jobs are retained. Three new node-exporter pods and authenticated
kubelet/cAdvisor API scrapes cover all three edge nodes. Existing Swarm exporters
remain. Some historical targets may be down; acceptance records those separately
and requires all nine new node/kubelet/cAdvisor targets to be up.

Acceptance checks all four services, Grafana dashboard count, new collector
scrapes, a Loki log write/query, a Tempo trace write/query and bound PVCs. Only
then does a small Swarm nginx service forward the existing ports 3000, 9090,
3100, 3200 and OTLP HTTP 4319 to Kubernetes NodePorts. Existing edge hostnames and
collector URLs continue to work. Source Swarm services remain scaled to zero
and retain their original mounts; publication failure restores their ports and
replicas. This does not move Gitea or package storage.

`action=verify` leaves deployment alone and performs synthetic log/trace checks.
`start_at` supports prepare/migrate/collectors/publish/verify; prepare still refreshes the
run's private configuration snapshot. Receipts live under
`/var/lib/bkc/edge-monitoring/runs/<run-id>` on kube1, with publication receipts
on edge. Successful verification removes the temporary service-spec snapshot;
intended Kubernetes Secrets and failed-run private snapshots remain.

## Debugging history

- 8875abb8-dd31-4e81-a5c7-a22044e5ada6: YAML date serialization failed in prepare;
  corrected serialization, no service/data changes.
- afff8ec6-5323-4c31-b349-47625115f9fb: empty-destination scale failed and interrupted
  recovery; source replicas restored directly, both script paths corrected.
- 731a9780-28ad-4c83-b638-7934b1f215d4: history-copy retry; superseded after the retention clarification.

## Server2 metrics

The collectors stage creates a dedicated read-only cluster-monitoring-view
identity in OKD and a separate NodePort service for the existing Prometheus web
port. A private ns1 TCP proxy forwards 192.168.1.10:19094 to that service. Edge
Prometheus validates the serving CA and service name and presents the dedicated
bearer token stored in a Kubernetes Secret. The service-account token is retained
for this external integration; rotate it by deleting the dedicated OKD token
Secret and rerunning collectors. It has no cluster-admin permissions.

A 60-second federation scrape requests a limited set: target health, node status,
BKC project pod phases and node memory. OKD's operator-managed monitoring remains
the source. This does not duplicate its entire metrics database or replace its
alerts. It also does not install a cluster-wide Kubernetes log shipping agent.

The large Loki history copy in run 731a9780-28ad-4c83-b638-7934b1f215d4 was stopped
following the user's retention clarification; its recovery restored Swarm.
Fresh telemetry run: 0d20b0c3-8804-4dc8-ae39-866e1f1b1647 (services accepted; collector relay failure corrected in the later resume).

## Accepted deployment

Run 6cef1877-577d-4598-85b9-40469a9ff76c completed 2026-09-08 00:03 UTC
(September 7 local time). All four services Ready, four PVCs Bound, nine new edge
collector targets up, OKD federation up, Loki write/query and Tempo write/query
passed. Public Grafana HTTPS health returned 200. Existing Grafana retained 20
dashboards and one folder (21 database rows); the new overview is additional.
Existing scrape inventory reports 12 historical targets down, including obsolete
K3s/ESXi endpoints. Those were not presented as new migration failures.

Endpoint forwarding service monitoring_kube-forward is healthy; original
monitoring services are retained at zero replicas and their data is intact.
The original on-disk history and incomplete copy directories are outside active
seven-day retention and remain available for deliberate cleanup later.

Final retirement/verification run: eb30b537-83e9-4465-879f-f2dc01fb6ee7.
Readback confirms 22 active targets up and none down after removing the five
obsolete ESXi/K3s jobs listed in defaults. The new Grafana overview renders live
charts at https://grafana.lab.auzietek.com/d/bkc-kubernetes-lab. Its screenshot
is in docs/images/edge-monitoring-20260907/grafana-kubernetes.png.

### Refresh collectors, dashboards, and plugins

After migration, select `action=apply`, `start_at=collectors`. This preserves live data and refreshes dashboard assets, host collectors, private metrics paths, and Grafana plugin initialization. `action=verify` checks without enrollment or rollout.

The collector stage enrolls Telegraf 1.38.3 on kube1–3, r730-ai-01 and r630-openstack-01. It streams the existing ns1 static binary, verifies the pinned SHA-256 before installation, renders a host-specific configuration and executable installer, runs an unprivileged `bkc-telegraf` systemd service, and removes staged installation scripts/configs. It refuses to replace an active unmanaged Telegraf service. Per-host receipts record identity, version and hash.

Private metrics traverse scoped ns1 relays: 19095 → OKD rx-demo metrics, 19096 → AI factory Telegraf, 19097 → OpenStack host Telegraf. Only edge Kubernetes node addresses are allowed through the relay firewall rules. Existing OKD federation remains authenticated and TLS-validated; it now includes native workload readiness, CPU and memory.

Grafana uses a non-root init container with the same pinned Grafana image. The pipeline caches SHA-256-verified archives from the retained original deployment on the Grafana PVC. The init container installs missing Grafmaid 1.0.6 and Flow 1.20.1 from that cache and validates installed versions before the server starts, with no internet dependency. A mismatched version fails explicitly instead of silently upgrading. The legacy single-host dashboard's missing SingleStat and pie-chart plugins are converted to native Stat and Pie chart panels, retaining its UID.

Dashboard JSON lives in `assets/` and overrides the old source snapshot during prepare. Rx dashboards are scoped to `okd-server2`; synthetic loadgen is optional and not deployed. Missing latency data stays missing rather than being converted to zero. Primary BKC remains on OpenStack; native BKC panels and fallback Swarm panels are explicitly labelled. Cluster-wide Kubernetes log shipping remains a separate task.

For diagrams/dashboard edits only, use `action=dashboards`, `start_at=collectors`.
This applies the dashboard ConfigMap and runs acceptance without rolling out services
or reinstalling host agents. Acceptance waits until Grafana's dashboard API matches
the staged panel titles, types, expressions and Mermaid content, including legacy
dashboards whose files omit UIDs. It also proves plugin installation into an empty
temporary directory using only the cached archives, then removes that directory.
The topology dashboard uses focused diagrams so detailed labels remain readable.
