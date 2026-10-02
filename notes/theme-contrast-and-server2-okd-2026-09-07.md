# Auzietek contrast and server2 OKD repair — 2026-09-07

## Theme

Scoped Auzietek overrides replace hardcoded dark pipeline cards, inventory fact
panels, selected catalog rows, stage cards, tabs and AI model controls. Dark
terminal panes retain their own readable foreground. Primary buttons now use
per-theme fills; Auzietek accent and status text use darker foregrounds.

Browser verification used HTML rendered by the running edge BKC application,
with its existing admin identity in an isolated Flask test client (no auth
configuration or account changes). Chromium screenshots and axe 4.10.3 reported
zero color-contrast violations on the inspected pipeline and inventory pages.
This is not a claim of complete site accessibility.

Live CSS was written to both the NFS source and the container's writable file
mount. The mount referenced an older inode after earlier file replacement, so
updating only the source pathname did not update the running app.
Both now match SHA256
`515b9375010e33871143d3507bdd4bff9d823c8152a56e94978423dd58f2a823`.
Source backup: runtime/ui/main.css.bak-20260907-contrast.
Screenshots: docs/images/theme-review-20260907/.

## OKD evidence

- Previous run `3074c0d0` failed because the installed `oc` was not on PATH.
- Added the tools directory to PATH in the image-build payload. Isolated
  regression check verified discovery of a colocated oc with a restricted PATH.
- BKC build-only run `2cf9205d` produced the 884 MiB agent ISO and cluster auth.
- iDRAC 2.40.40.40 returned HTTP 403 for VirtualMedia: insufficient license.
  The existing virtual-CD boot implementation cannot work on this controller.
- RACADM readback: BootMode=Bios. Match it; do not speculate about UEFI.
- ns1 had no active server2 .241 reservation after Trixie PXE was disarmed.
  OKD requires the rendezvous address and local DNS to survive handoff.
- Agent PXE generation from saved ISO state initially failed because
  `AgentArtifacts.TmpPath` had been removed. A partial restore exposed a second
  required file, `coreos/kargs.json`. Focused upstream AgentPXEFiles source review
  established the full extraction contract before another retry.
- Run `9fddbaf5` restored the full recorded base ISO extraction and generated
  checksummed PXE assets, retaining the original embedded ignition and auth.
  This recovery is specific to saved installer state; never remove that state
  to retry asset extraction after a cluster has started.
- `boot-pxe` now publishes and verifies assets, configures only server2's MAC,
  starts a BIOS PXE boot, waits for agent identity over SSH, then removes PXE
  boot directives while retaining its .241 lease and local DNS.

Sources:
- https://github.com/openshift/installer/blob/release-4.22/pkg/asset/agent/image/agentpxefiles.go
- https://github.com/openshift/agentic-skills/blob/main/documentation/openshift-docs/docs/4.22/installing/installing_with_agent_based_installer/prepare-pxe-assets-agent.md

Cluster installation and console/Virtualization acceptance remain pending.

## Live boot and execution lesson

Boot run `d0dd97dd` passed checksums, HTTP preflight, BIOS PXE, CoreOS agent
identity over SSH, and DHCP/PXE disarm. Its wrapper then failed parsing because
I updated the live script in place while Bash still had it open. The machine
handoff succeeded, but the BKC run is correctly retained as failed.

The folder executor now snapshots its pipeline payload into a run-specific
folder before execution. Later live publication must use atomic replacement
for executable scripts; never overwrite an actively executing Bash inode.
This is another concrete reason to use staged executable artifacts.

Run `acff1b8d` resumes from the existing agent, without rebuilding or rebooting,
and has native installation waits followed by HCO and console verification.

## Network and DNS validation recovery

Agent validation rejected overlapping `10.20.0.0/24` addresses on eno1 and eno2,
and a wildcard for the entire cluster domain. User confirmed intentional
service/management roles and authorized a second service range, 192.168.2.0/24.

- DNS recovery run `096335fd` completed: exact node/API/api-int records;
  wildcard only under apps; unknown cluster names no longer resolve.
- ns1 ens19 retains 10.20.0.10/24 and adds 192.168.2.10/24. ISC DHCP declares
  the two flat-link subnets in a shared-network, preserving the management pool
  and adding only the server2 service MAC reservation in the new range.
- eno1 retains 10.20.0.241/24 and the default gateway. eno2 is active with a
  persistent NetworkManager profile at 192.168.2.241/24, without a default route.
- Run `26877b73` applied the change but its immediate ping raced asynchronous
  NetworkManager reapply. Readback confirmed success; verification retry
  `52a80bc9` completed after adding a bounded readiness check.
- At 15:38:19 UTC the agent reported all hosts ready and started installation.
  At 15:40:07 UTC the native installer reported installation in progress.

Future runs now have a dedicated service-network stage. Factory payloads use
per-run directories. ISO reuse preserves state; a missing ISO with existing
state refuses implicit regeneration. Isolated checks verified both behaviors.
Earlier recovery runs' generic stage-complete messages could incorrectly claim
skipped Console/HCO checks passed; updated executor messages defer to actual
command receipts.

Cluster completion, HCO and user-facing edge Console acceptance remain pending.

Additional theme checks: settings, jobs, and pipeline editor screenshots with
Auzietek selected reported no axe color-contrast violations. `/resources` uses
a separate beta template and ignores the theme selection; it was excluded
from Auzietek acceptance. Primary `bkc.lab.auzietek.com` routes to OpenStack
BKC at 10.20.0.232 and still serves its older UI. The contrast deployment and
browser captures above apply to edge BKC (192.168.1.15:5000).

At 15:49:41 UTC server2 reached Writing image to disk: 100%.

At 15:55 UTC, disk boot was verified through `/proc/cmdline` (hd0,gpt3),
`lsblk` (3.3 TB sda with root filesystem), and SSH. The installed system
regenerated DHCP profiles rather than retaining the live-agent NM profile.
Both addresses survived through ns1's reservations. Management has the
preferred default route (metric 100); the service gateway is a secondary
route (metric 101). The firstboot Machine Config Daemon detected that the
base OS tools require an update for the release OS image and queued an
additional reboot. Kubernetes API readiness remains pending.

At 16:05:38 UTC native bootstrap completed. The installed node became Ready
with control-plane/master/worker roles and Kubernetes v1.35.5. Cluster operator
initialization continues; initial waits involved OVN image pulls and serving
certificate creation, followed by etcd/static-pod revision handoff.

New regular-queue pipeline `baremetal-openshift-lab-status` completed run
`d35e130e-d1f3-47fc-b6bf-78cdd19e9fb2` while the installation run occupied the
slow worker. Live catalog metadata is read from `/app/dictionaries/pipelines`,
while executors/payloads are loaded from `/app/runtime/pipelines`; publish both
metadata and executable artifacts. Both OKD pipeline catalog entries are now
updated. The long installation wait still runs as `acff1b8d`.

## Installed cluster and debugging companion

The native installer reported cluster initialization at 16:27:36 UTC, then
waited for the last operator rollouts to stabilize. The same run advanced to
`enable-okd-virt`. ClusterVersion now reports 4.22.0-okd-scos.9, Available=True,
Progressing=False. HCO v1.18.1 is installing through the community stable channel.

A real Chromium login reached the native OKD dashboard using the generated
kubeadmin credential, without exposing it in output. Browser testing uses an
SSH tunnel from the workstation through ns1 and a Chrome resolver rule for the
cluster apps domain. The default internal Console is not yet an edge bookmark.

After the user's requirement that this be pipeline-driven with a debugging
side, the regular-queue companion gained `install-debug`: staged executable
factory/operator and node diagnostics. Run `b03af0ab-4ab8-4468-b184-69be049df4ea`
completed both status and diagnostic stages while deployment continued.
No manual static-pod recovery was necessary: operators retried the transient
API-handoff failures and rolled out successfully.

## Installation and storage passed

Main finish run `acff1b8d-6d81-4342-b4bb-39e4789cecf5` completed at
16:39:27 UTC. HCO Available, KubeVirt v1.8.4 Deployed, console HTTP 200,
and kubevirt-plugin enabled were recorded by the pipeline.

Storage run `350242e3-fdab-47f9-acd2-0596f5774438` completed at 16:43:15 UTC.
The `bkc-local` hostpath CSI storage class bound a PVC and preserved its marker
across a writer pod deletion and a separate reader pod. Test namespace cleanup
was requested after success; receipt stays on the factory. This is local SNO
storage on server2, not replicated storage.

IPFire access works with the BKC managed SSH identity; workstation identity
was rejected. Its actual RED DHCP address is 192.168.1.80 (prepared DNS said
.82). Before publication only Ollama forwarding existed, and edge's old route
to 10.20.0.0/24 went through ns1. New publication uses IPFire to the service NIC.

## Lab edge publication

Publication run `8c72703b-2432-4adb-9cfa-edd62b570126` applied persistent IPFire
forwarding, DNS, nginx and native Console/OAuth component routes. Nginx now
uses Docker config `lab-edge_okd_8c72703b-2432-4adb-9cfa-edd62b570126`.
The previous config is retained. The single nginx task restarted during the
configuration swap; the existing BKC route remains in the preserved config.

The IONOS helper had incorrectly used PATCH on individual records. Official
Hosting API documentation requires PUT with content/ttl/disabled/prio fields.
Corrected the canonical helper and staged that helper in this pipeline; the
method/payload were checked with a mocked request and actual DNS apply/readback.
Earlier failed runs retain their evidence; the first attempt never altered DNS,
and the Docker config-ID removal attempt failed before nginx changed.

Acceptance initially assumed the original `console` route changes its hostname.
OKD instead retains it as a redirect and creates `console-custom`. The verifier
now selects the admitted hostname. OAuth's anonymous root returns 403 by design;
acceptance checks `/healthz` instead. Obsolete waiting verifier processes were
stopped explicitly, and verification was requeued without reapplying deployment.

At 16:59 UTC, a real Chromium login succeeded as kubeadmin through
https://sft-console.lab.auzietek.com and https://sft-oauth.lab.auzietek.com,
using ordinary DNS and strict certificate validation, without a tunnel or
host resolver override. Authentication, console and kube-apiserver operators
completed their rollout. No temporary endpoint or static-pod edits were used.

Known storage limitation: HPP reports `HPPSharingPoolPathWithOS` because this
single-disk SNO uses `/var/hpvolumes` on the OS filesystem. The persistence proof
passes, but VM storage is local, unreplicated, and shares OS capacity. A dedicated
storage filesystem remains a separate capacity/isolation task.

Final edge acceptance `f86b72a2-e7ed-4ff3-bdab-34db6950147c` completed
17:01:19 UTC. Independent diagnostics `9a7a6a08-62c8-441c-b0ff-718d8b045a67`
completed 17:00:42 UTC. HCO readback at 17:02 UTC remained Available=True,
Degraded=False, Progressing=False; KubeVirt Deployed; HPP Available=True,
Degraded=False. The Console's aggregated Virtualization status still reads Degraded and shows
the HPP shared-OS-storage warning, while operator conditions read healthy; the
summary label's cause has not been established.

The authenticated VirtualMachines page loaded through the edge with Create VM
available and installed version 1.18.1. Screenshots are under
`docs/images/okd-review-20260907/`. Final KubeVirt readback reports all components
ready, Degraded=False, and node `kubevirt.io/schedulable=true`. No VM was created
as part of this acceptance. The temporary workstation SSH console tunnel was closed.


## Authorized offline storage migration — in progress

User authorized PXE rescue to reduce the installed OS filesystem and separate
VM storage while preserving the existing cluster. New pipeline
`okd-server2-storage-migrate` stages rescue preparation, diskless smoke test,
etcd backup, graceful shutdown, offline XFS dump, trial restore, guarded
repartition, root restore, LVM layout, disk boot, MachineConfig and acceptance.
The target is 384 GiB root plus a 2 TiB VM filesystem; remaining VG space stays
free. Server1 migration was discussed but has not been authorized or performed.

SystemRescue initially dropped SSH through its default firewall. The Jinja
autorun now allows only factory/ns1/edge and the QEMU smoke gateway. Diskless
smoke passed before production shutdown. Etcd backup completed at 17:39 UTC.
Graceful poweroff exceeded the initial four-minute deadline; both IPMI and
Redfish subsequently confirmed Off. No forced power-off was issued. The
pipeline now allows fifteen minutes and can resume from an already-off state
when the saved cluster identity and etcd snapshot exist.

Rescue enrollment succeeded and DHCP PXE was disarmed on run
`28c808d1-0938-49cb-9691-503975ff0ff6`. That run stopped at xfsdump's invalid
`-f -` syntax, before partition changes. Both streamed dump/restore commands
now use standalone `-`. Run `cb162b4f-a804-473d-9b52-74ca09df5348` resumes
the read-only offline backup and trial restore. At 17:56 UTC the dump was 27%
complete; the original four-partition layout remained intact. Recovery assets
are private on the R730 under `/var/lib/bkc/okd-storage-migration/20260907`.


Offline dump completed successfully (39,037,984,888 bytes), SHA256
`c97a0d5e2828bbb3f9eaf813892d0630656b9ad21f42a7e79e86bf50b7506469`.
The initial trial restore succeeded but its strict comparison stopped the run:
41,524 symlink timestamps, one root directory timestamp, and six missing Unix
sockets; no regular-file content differences. Added rsync reconciliation from
the read-only source, followed by the unchanged full comparison. A completed
trial image can resume without rerunning the restore. Production restore also
reconciles against the retained trial image before acceptance.

Resume run `d83d540d-727a-481a-bb1f-49427d87d0e8` uses action=migrate,
resume_from=trial-restore. Its corrected comparison returned zero differences
and xfs_repair -n passed. Dump checksum revalidation remains in progress before
partition writes. SELinux labels for newly written offline systemd units are
copied explicitly from the installed unit directory, since rescue disables
SELinux and otherwise leaves new files unlabeled.


Trial validation completed 18:34 UTC. Repartition and root restore succeeded;
production restore comparison was empty and xfs_repair -n passed. Storage setup
stopped before PV creation because wipefs -o specifies an offset; corrected to
--output. Resume run `74f38f40-4c76-4452-8e13-264c9dde6e65` uses action=finish,
resume_from=storage-layout. Storage completed 18:50 UTC: root384GiB, vm_disks2TiB,
VG free<919.25GiB, VM files verified, offline units labeled for SELinux.

Installed CoreOS returned 18:53 UTC: same root UUID, root384GiB used41GiB,
separate VM filesystem2TiB mounted at /var/hpvolumes, activation and mount units
active. Node Ready. MachineConfig99-master-bkc-vm-storage created18:53:46 UTC.
MCO controller restarted18:54:33 and awaited leader lease; API/SSH subsequently
went offline during rollout. Verification is still running; final acceptance
has not passed. iDRAC remainsOn; no forced power actions issued. Also observed
systemd-network-generator.service failed parsing the preserved kernel command
line, despite working NetworkManager networking; not changed in this task.


Migration acceptance COMPLETE19:10:03 UTC, run
`74f38f40-4c76-4452-8e13-264c9dde6e65`. New rendered master config
`rendered-master-91e38eb52a8b3ecdcac86c85c8568c7e` is Updated=True,
Updating=False, Degraded=False. Node Ready; all cluster operators healthy;
HCO Available=True, Degraded=False. PVC write/read across separate pods passed
on the dedicated filesystem; proof namespace cleaned by the pipeline. Same
cluster identity preserved. MachineConfig rollout performed a second clean
reboot; the mount returned automatically. Factory migration.complete records
acceptance. Backup, trial image and boot metadata are retained privately.

Post-migration real Chromium login succeeded through normal public DNS and
strict TLS. VirtualMachines page reports OpenShift Virtualization Available,
Alerts0, Nodes1, VMs0, with Create VM enabled. The previous shared-OS-storage
warning is no longer displayed there. Screenshots:
`docs/images/okd-storage-migration-20260907/`. Final storage is root384GiB,
VM XFS filesystem2TiB, free VG<919.25GiB. This remains local storage on one
physical PERC virtual disk; no replication, NFS/RWX or ZFS was added.
