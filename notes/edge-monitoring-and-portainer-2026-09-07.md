# Edge monitoring and Portainer follow-up

User asked for clearer OKD grouping, missing/disconnected Portainer environments,
and the monitoring tier. Later clarified telemetry history is only useful for
about a week. Implemented through BKC pipelines; no commit or source cutover.

OKD native topology: app.kubernetes.io/part-of blackknight/rx-demo plus connects-to
annotations, selector-safe metadata patches. Run 1d05cc28-444b-45ba-af09-7b450c9ea85e
complete, including native worker and rx approval acceptance again.

Monitoring: edge-monitoring-migrate. Source versions retained while moving to
edge Kubernetes. Grafana quiesced copy passed per-file hashes; 20 dashboards and
one folder retained. The slow NFS Loki history copy was stopped after the user's
retention clarification; original source history and partial destination copies
remain. Fresh Prometheus/Loki/Tempo storage with seven-day retention. All four
services and three node exporter pods Ready. Existing Swarm exporters remain.
Nine new edge node/kubelet/cAdvisor scrape targets passed. OKD federation uses a
dedicated read-only identity, serving CA verification and a scoped ns1 TCP relay.

Cutover run 6cef1877-577d-4598-85b9-40469a9ff76c complete 00:03:38 UTC Sep8
(September7 local). Source Swarm services zero replicas; monitoring_kube-forward
forwards old ports 3000/9090/3100/3200/4319 to Kubernetes. Old data intact.
Overview run 4816338f-5ce5-4e28-8bed-5c93deeb79cc complete. Grafana browser login
and live chart rendering checked; screenshot in docs/images/edge-monitoring-20260907.

Portainer: lab-portainer-reconcile. Upstream 2.27.9 Kubernetes agents adapted to
non-root execution (/tmp cert workspace) and publishNotReadyAddresses discovery.
Edge and OKD agents healthy. OpenStack's replicated agent moved nodes while its
port was host-published; ingress publication repaired the stable manager path.
BKC worker accesses its own floating IP through ns1 (direct hairpin times out).
ns1 systemd socket listeners failed to bind; replaced with supervised socat
relays. Firewalld rich rules scope Portainer to edge, metrics to three kube nodes.

Portainer run 93af6b0c-2804-4f74-b284-4c69c1427c37 complete, real API proxy reads
verified edge Swarm, 3-node edge Kubernetes, OpenStack Swarm and 1-node OKD.
Old ESXi endpoint initially appeared as disconnected; notes/server2-openshift-reset-
2026-09-06.md confirms that host was repurposed for OKD, so it is now classified
retired, not a host to power on. Five obsolete ESXi/K3s scrape jobs account for
all 12 historical down targets. Final retirement runs: monitoring eb30b537-83e9-4465-879f-f2dc01fb6ee7 and
Portainer ff6d5366-f435-4919-b8c9-ecf3568b47bc. Readback shows all22 active targets
up and four active Portainer environments verified. Old ESXi is tagged retired.

Gitea and package service are still not installed. Edge storage is ready for them.
Monitoring does not yet ship every Kubernetes container log; rx telemetry uses
its existing Loki/Tempo endpoint paths, which now forward to the new services.

User follow-up requested grey/stale ESXi links on edge and expanded private lab
reference. Updated deploy/lab-edge/index.html and published through lab-edge-catalog:
seven retired cards are grey, have explicit Deplatformed badges and no anchors.
Native BKC/rx-demo and Kubernetes monitoring overview links added. Live versus
planned services are separated. Browser screenshot accepted in
 docs/images/edge-monitoring-20260907/edge-catalog.png.

Expanded docs/codex-lab-operator-memory.md as the local private operator reference
while awaiting clarification if the user meant a different private document.
Walkthrough now includes current placement, capacity, management paths and runs.
First edge publication186b17b8-4fbe-4d66-bec0-09b923ce02e3 published correctly but
its check matched the word ESXi in Portainer's history text. Corrected the check
to inspect actual href values. Verification retry e8400c11-bd19-4048-9005-ba6862a55038.
All five primary/native BKC, rx, Grafana and Portainer HTTP checks returned200 after
edge rollout. No nginx route or certificate content changed.

## Host coverage, plugin initialization and topology follow-up

Accepted BKC run: `6fc225a3-70eb-4268-b4bb-53861ccabf12` (dashboard-only apply and full acceptance). Previous full collector acceptance: `83d4c187-d0de-40f0-8c0c-caf39d1a73dc`.

Five added Telegrafs cover edge kube1–3, the AI factory and physical OpenStack host. Rx OKD metrics now traverse ns1:19095; native BKC readiness/CPU/memory come through authenticated federation. All 28 scrape targets are up. Readiness probes cover primary/native BKC and both rx HTTP endpoints. The synthetic approval reaches the read model.

Grafana plugin versions and archive SHA-256 values are declared in pipeline defaults, cached on its PVC and installed by a non-root init container without internet. Missing SingleStat/pie-chart panels were converted to native types. Rx Mermaid labels quote dynamic values and mark the absent loadgen optional.

Detailed diagrams: `/d/bkc-lab-topology`. The seven focused views distinguish compute/VM inventory, edge PVC placement, OKD projects, application flow, collector relays and ingress/Portainer/log/trace paths. Primary BKC remains OpenStack, and planned applications remain marked planned. Dashboard-only updates do not roll out monitoring services or reinstall agents; acceptance waits for Grafana to serve the staged content.
