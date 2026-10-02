September 5, 2026 21:55 PDT — OpenShift transpose (new lane)

Draft BKC folders: trixie-openshift-host-prepare,
trixie-openshift-package-smoke, baremetal-openshift-lab-prepare.
Lab bare metal parked. VM145 not a clone target.
Kanboard sync pending (OpenStack BKC off).

September 5, 2026 22:19 PDT — 147 de-CRM complete; host-prep installed
containerd/docker.io/cni/kubectl. Validate failed: docker-cli missing
because apt --no-install-recommends. Add docker-cli to the required
set. Source 137/145 untouched.

September 5, 2026 22:21 PDT — 147 host-prep validate PASS (smoke).
docker-cli 26.1.5. Swarm manager on 10.20.0.114. Service bkc-smoke
nginx:stable-alpine 1/1, :18080 -> 200. Cluster bootstrap still deferred.
Kanboard sync pending.

September 6, 2026 07:45 PDT — picked up on the full BKC machine.
Uncommitted draft folders are in this tree. 147 smoke receipts from
last night still stand. Cluster bootstrap still deferred. Next is
overlay on the PXE-rebuilt ESXi/build-server host after lab wake,
not a VMware converter. Kanboard still sync pending.

September 6, 2026 07:54 PDT — operator: OpenShift modes confirmed.
This smoke is k8s services only (API/Deploy/Service). Virt and Console
wait. Eating kube1/auzix-k3s is later, after that API is decent.
Lab-edge stays Swarm/nginx. 147 still up: docker 26.1.5, bkc-smoke
:18080 -> 200. Demo root/console password remains changeme123.

September 6, 2026 08:00 PDT — operator: password fails both ways.
147 hashes from 2026-07-11 do not match changeme123. sshd
PermitRootLogin without-password also blocks root password even if
the hash were right. Reset root and auzieman to the demo password
and allow PermitRootLogin yes. Not 145.

September 6, 2026 08:05 PDT — operator: kube1/2/3 offline. Claim their
LAN IPs on 147 (192.168.1.14/59/239) so kube1.lab.auzietek.com can use
the existing *.lab.auzietek.com Let's Encrypt cert. 147 becomes the
kube1 slot. Source VMs 118/124/120 stay stopped. Not 145.

September 6, 2026 08:10 PDT — operator: repeat the process for two
members. 1-lead + 2-workers. Old kube1/2/3 stay down, no onboot.
Workers get kubelet/CNI only, not etcd/API/console. Not 145.

September 6, 2026 08:11 PDT — operator: FQDNs are
kube1.lab.auzietek.com, kube2.lab.auzietek.com, kube3.lab.auzietek.com.
hostname and kubeadm node names use those FQDNs.

September 6, 2026 08:20 PDT — pipeline wiring. Today is
trixie-openshift-package-smoke (137->147/148/149). Shared overlay is
trixie-openshift-host-prepare. Later today is
baremetal-openshift-lab-prepare: server2 LOM 20:04:0f:e9:70:40, Trixie
PXE lease 10.20.0.241, enable_destructive_install default false until
147 drops 10.20.0.114. Not a VMware converter. Kanboard still sync
pending.

September 6, 2026 08:18 PDT — kube1 standup exit 1. kubeadm init,
admin.conf, node Ready, dashboard/nginx all landed. Failed waiting
on bkc-busybox: control-plane taint plus containerd CNI bin_dir
/usr/lib/cni missing flannel (binary is in /opt/cni/bin). Flannel
also auto-picked ens18 10.20.0.114. Untaint + CNI path + iface pin
added to standup script. Kanboard still sync pending.

September 6, 2026 08:34 PDT — rx-demo is the first real OpenShift
workload, not a new app. Existing lanes: deploy, redeploy-from-git,
undeploy, registry preflight. Overlay is k8s/overlays/k3s-demo.
NodePorts published on 192.168.1.239 (kube3). Needs >=2 Ready nodes,
swarm1:5001, NFS /mnt/swarm/shared/rx-demo. 147 is too small. Do not
apply the overlay there. Executor still says k3s kubectl; eating
auzix-k3s is a context switch. Kanboard still sync pending.

September 6, 2026 08:36 PDT — leave-VMware loop locked. CRM pipeline
(137 / small-office-foobar-app-vms + services) converts to namespace
+ pods. Workstations stay full VMs under OpenShift virt, not PVE/ESXi.
Not a Broadcom converter. Not on 147. Identity/Samba still undecided.
Kanboard still sync pending.

September 6, 2026 08:39 PDT — Clonezilla is the dumb ops path for
workstation gold images after personalize. ns1 PXE restore later onto
virt VMs. Not AI ops. Not kube. Not CRM. Candidate only. Kanboard still
sync pending.

September 6, 2026 08:47 PDT — parked a later Auzietek/micro-blog draft
at docs/video-ideas/auzietek-hours-not-tools.md. Status draft. Do not
content-canary until promoted. Mindset note for the next session:
hours we spent vs path vs finish. Kanboard still sync pending.

September 6, 2026 08:51 PDT — effort rank locked. Debian on server2 is
last because server1/2 are the same hardware and Trixie PXE is proven,
not because metal is hard. Medium: OpenShift deploy pattern. Small:
ESXi filesystem -> OpenShift, services already CaC. Theoretical: a
database move. Draft story updated. Kanboard still sync pending.

September 6, 2026 08:53 PDT — R730 is the build host. OpenShift apply
there is non-destructive host-prep only until server2 wipe. Guards:
refuse kubeadm/claim/join/root-reset on 10.20.0.130, skip docker.io if
docker exists, no swapoff, no Ansible decrm. Profile:
defaults-r730-build-host.json. Kanboard still sync pending.

September 6, 2026 09:07 PDT — 137 full-cloned to 148 and 149. Both
running, onboot=0. 137 stopped. 145 left running/untouched. Guest
IPs ens18/vmbr20: 148=10.20.0.109, 149=10.20.0.104. CRM apache/mariadb
stopped on both (137 was still a CRM image). Host-prep then kubeadm
join as kube2.lab.auzietek.com/.59 and kube3.lab.auzietek.com/.239.
Not 145. Old kube VMs 118/124/120 stay off. Kanboard still sync pending.

September 6, 2026 09:22 PDT — operator: whoa, back to pipelines/bkc-cli.
Dashboard on kube1.lab.auzietek.com is working (better than Portainer).
Next stage is not more ns1 hops. Commands are in
notes/openshift-k8s-smoke-standup-2026-09-06.md: trigger
trixie-openshift-host-prepare with enable_k8s_validate=true
expect_workers=true, then rx-demo-k3s-deploy. Do not PXE server2
while 147 holds 10.20.0.114. Kanboard still sync pending.

September 6, 2026 09:28 PDT — operator: cluster looks good. Plan the
sequence; file a BKC issue. Sequence locked in
docs/openshift-transpose-plan-2026-09-05.md (validate, rx-demo, R730
host-prep, server2 last). New AX item:
notes/bkc-executor-live-load-2026-09-06.md — live-load pipeline folders
and executor.json, split the 16k executor into global kinds vs per-lane
plans. Do not container-reload to learn a skill. Kanboard still sync
pending.

September 6, 2026 09:31 PDT — operator: third tier. Core = inventory
etc. Adapters (SSH, Ansible, shared Python) are global but not core.
This morning's pipeline_executor.py OpenShift validate was invented
logic; remote_ops + executor.json already do that. Ticket comment on
notes/bkc-executor-live-load-2026-09-06.md. Kanboard still sync pending.

September 6, 2026 09:34 PDT — operator: main loop dynamically loads
split modules via a careful include path. importlib + allowlisted
roots (pipeline_kinds/, optional handlers.py). No sys.path dump of
pipelines/. Ticket updated. Kanboard still sync pending.

September 6, 2026 09:37 PDT — operator: refresh and test bkc.edge first,
then start OpenStack lab later. Edge BKC was 0/1: missing NFS
/mnt/swarm/AuziX/src. Mounted 192.168.1.10:/srv/nfs/swarm/AuziX and
wrote fstab. Stack now 1/1. /api/v1/ready 200 on
http://192.168.1.15:5000. OpenStack still parked. New executor split
is still laptop-only; edge bind-mounts the Aug 28 pipeline_executor.py.
Kanboard still sync pending.
