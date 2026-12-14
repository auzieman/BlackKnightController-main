# BKC Pipelines

This directory is the landing zone for repository-backed pipeline recipes.

Current runtime definitions still live in `services/pipeline_catalog.py` and
`services/pipeline_executor.py`. New or migrated lanes should use one folder per
pipeline so the recipe, assets, templates, checks, and notes stay together.

See `docs/pipeline-folder-layout.md` for the contract.

## Modules

- [BlackKnight Relay](zed-local-router/README.md) installs a local AI gateway
  for stock Zed and Chat Completions clients. Use the standalone Compose
  installer or the `blackknight-relay` BKC pipeline.

## Promoted Examples

- `rx-demo-k3s-redeploy-from-git/`: commit-triggered rx-demo redeploy example
  with k3s rollout, CloudEvents generation, and Loki/Grafana validation.
- `ns1-provisioning-network-prepare/`: graph-driven scaffold for preparing an
  isolated ns1 provisioning NIC before DHCP/PXE is enabled.
- `ns1-provisioning-dhcp-prepare/`: guarded DHCP configuration scaffold for the
  isolated ns1 provisioning network.
- `ns1-lan-mac-pxe-prepare/`: temporary LAN-side MAC-only DHCP/PXE bring-up
  scaffold for one physical server when isolated switch/VLAN cabling is not
  settled yet.
- `ns1-default-pxe-diagnostics/`: safe fallback PXE diagnostic profile for
  unexpected PXE clients, using a bounded PXE-only DHCP pool and RAM-only
  networked rescue boot intent.
- `ns1-trixie-pxe-smoke/`: review-first Debian Trixie netboot and disposable
  VMID 132 PXE smoke lane.
- `auzix-installed-root-recovery/`: scaffold for installed-root repair and
  validation gates.
- `bkc-resource-graph-ui-review/`: review lane for the Cytoscape Resource Graph
  canvas, filters, layout controls, context menu, and position persistence.
- `baremetal-bmc-discovery-prepare/`: non-destructive DHCP iDRAC/BMC discovery
  lane that observes ns1 neighbors and validates Redfish reachability before
  power/reset automation.
- `baremetal-r630-pxe-validation/`: validation-first scaffold for managing a
  powered-off physical server through BMC, NIC/MAC, PXE image, and evidence.
- `baremetal-lab-reset/`: review-first reset boundary for wiping and rerunning
  physical OpenStack and ESXi provisioning without touching shared services.
- `baremetal-openstack-lab-prepare/`: delivery-day OpenStack track scaffold for
  physical host identity, PXE readiness, base OS enrollment, and installer
  handoff validation.
- `trixie-openstack-host-prepare/`: post-enrollment Debian Trixie host prep for
  Neutron/Open vSwitch packages, kernel networking settings, and validation
  evidence before the OpenStack installer provider runs.
- `openstack-lab-seed-and-validate/`: post-installer OpenStack API ownership
  lane for Horizon, Keystone auth, demo project/user, provider and tenant
  networks, image/flavor/keypair/security group, and a smoke VM.
- `trixie-openstack-package-smoke/`: lab-safe package/config smoke lane that can
  reuse or clone the foo.bar SuiteCRM Trixie VM to test OpenStack host-prep
  scripts without claiming bare-metal readiness.
- `openstack-lab-edge-network-prepare/`: review-first routed edge plan for the
  10.1.x OpenStack lab networks, split DNS, workstation routes, bastion,
  nginx proxy, and service migration targets.
- `n3048-switch-discovery-prepare/`: read-only Dell Networking N2024/E04W
  discovery scaffold for switch identity, VLAN/port intent, LLDP/MAC-table
  observations, and PXE-to-node evidence. The folder name is legacy from the
  first visual assumption.
- `trixie-openshift-host-prepare/`: shared post-enrollment Trixie prep and
  gated kube1/2/3.lab.auzietek.com standup/join. Used by both clone smoke and
  the later server2 PXE cut.
- `trixie-openshift-package-smoke/`: today path. PVE clones from 137 into
  147/148/149. Never touch 145. Old kube VMs 118/124/120 stay off.
- `baremetal-openshift-lab-prepare/`: later path. Exact-MAC Trixie PXE on
  server2 (`20:04:0f:e9:70:40`, lease `10.20.0.241`), then the same host-prep.
  Destructive install stays false until 147 drops `10.20.0.114`. Not a VMware
  migrator.
- `baremetal-vmware-trial-prepare/`: delivery-day VMware evaluation track
  scaffold for operator-supplied installer media, ESXi-style boot intent, first
  boot validation, and optional vCenter registration.
- `vmware-k3s-lab-prepare/`: draft composition lane showing how ESXi capacity
  can bind target nodes and dictionary values, then reuse the existing k3s
  deployment recipe instead of copying it.
- `small-office-foobar-reference/`: recipe-level `foo.bar` small-office demo
  scaffold for identity/storage, CRM, two Windows helpdesk workstations, and
  two Linux developer workstations.
- `small-office-foobar-app-vms/`: runnable SuiteCRM/Kanboard application VM
  shell lane that clones `foobar-crm-01` and `foobar-tickets-01` from the
  prepared Trixie base.
- `small-office-foobar-services/`: runnable identity/storage, CRM endpoint,
  and ticket endpoint service lane for the `foo.bar` small-office demo.
- `small-office-foobar-reset/`: safe reset scaffold for wiping only `foo.bar`
  demo targets and generated evidence while preserving shared lab services.
- `auzietek-vps-ops-inventory/`: read-only IONOS/Auzietek VPS inventory and
  health snapshot lane for SSH, Docker/Swarm, nginx, disk/log/update posture,
  and public preview endpoint evidence.
- `auzietek-vps-backup-prepare/`: application-aware backup candidate for nginx,
  compose metadata, micro-blog, legacy Drupal, and Kanboard before deploy,
  cleanup, maintenance, or cutover work.
- `auzietek-beta-preview-deploy/`: repeatable micro-blog beta preview deploy
  lane that preserves remote `.env` and the VPS-only localhost nginx binding.
- `auzietek-vps-failover-sync/`: dry-run-first rsync/failover candidate that
  captures the historical paired-host pattern: whichever host is active primary
  for persistent data syncs to the opposite host, with `/svc` versus `/srv`
  planning scopes.
- `auzietek-vps-maintenance-check/`: safe maintenance and security posture lane
  for updates, reboot-needed status, listening ports, TLS expiry, logs, Docker
  image posture, and gated rolling restarts.
- `auzietek-vps-cleanup-dryrun/`: dry-run cleanup planner for retired remote
  artifacts with explicit preserve rules and gated apply.
- `auzix-public-beta-shelf/`: gated public AUZiX beta shelf publish lane for
  `auzix.auzietek.com`, staging `index.html`, `repo/`, `isos/`, and
  `receipts/` from lab-build outputs onto the Auzietek IONOS public path.

See `docs/small-office-foobar-example.md` for the packaged architecture,
credentials, validation evidence, and BKC SSH handoff pattern.

See `docs/hardware-arrival-openstack-vmware-plan.md` for the incoming hardware
OpenStack and VMware evaluation preparation tracks.

## FooBar Demo Links

- Pipeline list:
  `http://swarm1.lab.auzietek.com:5000/pipelines?q=small-office-foobar`
- Reference recipe:
  `http://swarm1.lab.auzietek.com:5000/pipelines?pipeline=small-office-foobar-reference`
- App VM clone lane:
  `http://swarm1.lab.auzietek.com:5000/pipelines?pipeline=small-office-foobar-app-vms`
- Service provisioning lane:
  `http://swarm1.lab.auzietek.com:5000/pipelines?pipeline=small-office-foobar-services`
- Clean service provisioning run:
  `http://swarm1.lab.auzietek.com:5000/pipelines/42ec95f7-7414-4e29-826a-325cd632f4d9`
- Browser-facing service IPs:
  recorded by `configure-demo-lan`; use those `192.168.1.x` links from the
  workstation unless the `*.lab.foo.bar` names have been registered in DNS.
- Identity portal checkpoint:
  `http://192.168.1.244/phpldapadmin/`
- CRM checkpoint:
  `http://192.168.1.59/suitecrm/`
- Ticket checkpoint:
  `http://192.168.1.133/kanboard/`
- Trixie PXE validation run:
  `http://swarm1.lab.auzietek.com:5000/pipelines/12caa567-6119-4e53-97a4-4aa1acf97463`
- Windows PXE validation run:
  `http://swarm1.lab.auzietek.com:5000/pipelines/06c3157f-91dc-4a6f-819e-12a324b77759`
- FooBar Grafana lifecycle:
  `http://swarm1.lab.auzietek.com:3000/d/small-office-foobar/foobar-small-office-lifecycle?orgId=1&refresh=5s`
- FooBar Grafana kiosk playlist:
  `http://swarm1.lab.auzietek.com:3000/playlists/play/dfrsvccecc074d?kiosk`

Repository-backed examples should stay sanitized. Use selectors, variables, and
integration references instead of lab-only hostnames, credentials, tokens, or
absolute paths unless the path is intentionally part of the product contract.

Mounted dictionary pipelines may copy or override these recipes for a live lab,
but the main repository examples should remain portable enough for tests,
documentation, and demos.

## September 2026 native lab services

- [okd-native-apps](okd-native-apps/README.md): BKC/rx-demo deployment, topology grouping, routes and functional acceptance.
- [edge-monitoring-migrate](edge-monitoring-migrate/README.md): retained Grafana settings, seven-day telemetry, edge collectors and OKD federation.
- [lab-portainer-reconcile](lab-portainer-reconcile/README.md): Kubernetes agents, repaired Swarm connectivity, environment tags and API inventory checks.

- [lab-edge-catalog](lab-edge-catalog/README.md): current service links and disabled Deplatformed ESXi cards.

- `bkc-theme-refresh` — preview, deploy and verify BlackKnight/Auzietek themes across primary OpenStack, edge fallback and native OKD; persistent presentation files and per-instance graph hooks.

- `lab-kubernetes-inventory/`: read-only server2 OKD and edge Kubernetes inventory,
  atomic tenant snapshot, resource ownership/placement/route/storage relationships,
  and primary BKC graph adapter acceptance.
