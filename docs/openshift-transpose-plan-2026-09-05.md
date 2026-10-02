# OpenShift transpose — 2026-09-05 21:55 PDT

Operator: park AUZiX. Tomorrow overlay this on the build server after
OpenStack/ESXi wake. Do not treat VMware VM migration as the value.
BKC already has the pipelines ESXi/OpenStack performed; transpose those
onto an OpenShift-capable Trixie host.

## What this is not

Not a nested OpenShift cluster in a PVE VM. A VM cannot usefully host
VMs. Not CRC, not a pull-secret OCP install, not a Broadcom export tool.

## What it is

Same shape as the OpenStack track:

```text
PXE Trixie (already proven)
  -> enroll SSH
  -> host-prep (container runtime, CNI, kube/oc clients, sysctl)
  -> small examples later (one compose/swarm service, one k8s/oc workload)
```

Ansible side path: `pipelines/trixie-openshift-host-prepare/ansible/site.yml`.

`trixie-openshift-host-prepare` is the Neutron-host-prep analogue.
`trixie-openshift-package-smoke` vets that script on an edge PVE Trixie
clone. `baremetal-openshift-lab-prepare` reuses the existing one-shot
Trixie PXE lane; it does not copy installer media.

Tomorrow: apply host-prep on the PXE-rebuilt ESXi box (build server),
not a VMware converter.

## Two paths, same overlay

```text
today   trixie-openshift-package-smoke
        137 -> 147 lead, 148/149 workers
        host-prep + kubeadm on kube1/2/3.lab.auzietek.com

later   baremetal-openshift-lab-prepare
        exact MAC 20:04:0f:e9:70:40
        Trixie one-shot PXE lease 10.20.0.241
        then the same trixie-openshift-host-prepare
```

Do not PXE until 147 releases `10.20.0.114` on ens18. That address is
server2's documented ESXi IP. Old kube VMs 118/124/120 stay stopped.
Do not touch 145.

## 147 smoke (2026-09-05 22:21 PDT)

Clone of 137 (CRM stripped). Host-prep validate PASS. docker-cli required.
Swarm manager 10.20.0.114. Service bkc-smoke nginx:stable-alpine 1/1,
:18080 -> HTTP 200. Cluster bootstrap still deferred. 145 untouched.

Kanboard sync pending (OpenStack BKC powered off with lab park).

## Modes (2026-09-06)

OpenShift is not one box. Same idea as OpenStack regions/roles:

```text
lives in a VM     CRC / SNO-in-VM / this 147 host-prep smoke
is a cluster      SNO, compact 3-node, HA, hosted control-plane
makes a VM        OpenShift Virtualization (KubeVirt). Later. Not this smoke.
web UI            Console (Horizon analogue). Needs a real cluster.
providers         Machine API ~ Nova, CSI/ODF ~ Cinder, OVN ~ Neutron
show              OKD on server2: one Console for metal, VMs, containers.
                  Same span as Horizon. Not libvirt. Not kube1 dashboard.
```

147 stays Debian. Not CRC. Not RHEL MicroShift. Not a nested hypervisor.

## This smoke: k8s services only

Focus: API, Deployment, Service, kubectl. Swarm `bkc-smoke` already proved
the container runtime. Next brick on 147 is a single-node k8s API, not
Console, not virt, not a pull-secret OCP.

Eat lab k3s only after that API is decent. Lab-edge (`192.168.1.15`) is
Swarm/nginx. The k3s to replace later is `kube1` / `auzix-k3s` (and the
planned `kube*-esx` move). Do not touch kube1 in this smoke.

The first real app after the API is decent is **rx-demo**, using the
existing BKC lanes (deploy / redeploy-from-git / undeploy). Same overlay
`k8s/overlays/k3s-demo`. Do not apply it on 147. Need workers, registry,
NFS, and `.239` released first.

## Leave-VMware loop (small, locked)

Wiping ESXi on server2 is not a VM converter. The foobar recipe still
comes across, split by class:

```text
CRM / SuiteCRM (137, small-office-foobar-app-vms + services)
  -> namespace + pods

Kanboard (138) is the same shape when we get to it

Workstations (helpdesk-win-01/02, dev-linux-01/02)
  -> still full VMs
  -> OpenShift Virtualization, not PVE/ESXi
  -> later, on bare metal only

foobar-id-01 (LDAP/Samba) not assigned yet
```

Ops add-on, not AI: after a workstation personalize proves good, capture
Clonezilla on ns1 and restore that gold disk onto the virt VM (or a
physical box). Second helpdesk box should not rerun WinPE. Not for kube
nodes. Not for CRM.

147 must not host those VMs. Virt is the "makes a VM" mode, after the
cluster is real.

## Effort rank (operator-locked 2026-09-06)

```text
last, small   Debian on server2. Same R630 class as server1.
              Proven Trixie PXE. Minimal rework. Last because it is a rerun.

medium        OpenShift deploy pattern. Documented. rx-demo apply -k
              plus a kubectl context switch. This is the decent work.

small         ESXi filesystem -> OpenShift. Services are already CaC.
              No converter. Guest disks are not the project.

theoretical   a database move, if one actually has to move
```

R730 (`r730-ai-01` / `10.20.0.130`) is the live build host. Overlay there is
host-prep only: packages, modules, sysctl. No kubeadm, no kube1 IPs, no
swapoff, no docker.io replace, no CRM purge. That is the non-destructive
vet of the OpenShift pattern before any server2 wipe.

## Sequence (locked 2026-09-06 09:28 PDT)

First cluster (PVE clones) is up: kube1 `.14`, kube2 `.59`, kube3 `.239`.
Dashboard on https://kube1.lab.auzietek.com/ is the operator UI. No more
ns1 hops for this cut.

```text
0  done     137 -> 147/148/149, host-prep, kubeadm, join, flannel ens19
1  next     bkc-cli  trixie-openshift-host-prepare
            --input enable_k8s_validate=true expect_workers=true
            paper-trail only. Needs OpenStack BKC back.

2  medium   bkc-cli  rx-demo-k3s-deploy
            existing wired lane. NodePorts on kube3 .239.
            needs swarm1:5001 + NFS. Context switch off auzix-k3s later.
            do not apply as a 147-only overlay.

3  small    R730 host-prep only (defaults-r730-build-host.json)
            packages/modules/sysctl. refuse kubeadm/join/claim.

4  last     baremetal-openshift-lab-prepare
            after 147 drops 10.20.0.114. exact MAC 20:04:0f:e9:70:40
            lease 10.20.0.241. workflow is unwired on purpose.

5  later    leave-VMware: CRM 137 -> namespace+pods (not V2V)
            workstations stay VMs under virt, not this cluster
```

BKC product issue (same day): live-load skills, split executor. Ticket:
`notes/bkc-executor-live-load-2026-09-06.md`. New OpenShift stages go in
`pipelines/<id>/executor.json`, not more Python in `pipeline_executor.py`.

## Later virt (locked 2026-09-06 13:16 PDT)

Metal OpenShift + OpenShift Virtualization is the hypervisor.
KubeVirt VMs replace PVE/ESXi guests. **Kube lives inside those VMs**
(same shape as today's kube1/2/3), not as host CRI on the R730 and
not nested on 147. Workstations stay VMs too. Not this smoke.

R730 light rehearsal (2026-09-06 13:18 PDT): stand up **1–3 all tiny**,
then stop. Layer 1 on this box is libvirt/KVM as the stand-in, not a
real OCP/CNV install (that would take Docker/AUZiX). Layer 2 is one
tiny guest. Layer 3 is kube inside that guest. Not k3d on the metal.
Not HDD images. Default libvirt NAT only (no kube1/2/3, no `.114`).

September 6, 2026 14:32 PDT — server2 Trixie is up at `.241`
(`r630-openshift-01`, enrolled, PXE disarmed). Operator: the complete
lane must include the OpenShift web UI that covers KVM instances.
That UI is Console → Virtualization, not libvirt. `host-prep` only
arms `/dev/kvm`. `cluster` / `virt` / `console` wait for an OKD or
OCP provider. Do not reimage Trixie until that provider is queued.

September 6, 2026 14:34 PDT — operator: even open-source OpenShift
has the full bare-metal-to-container UIs and services, like
OpenStack, and that is the show. Lock: **OKD** on server2. Console
covers metal, Virtualization, and container workloads. OCP is the
paid fork of the same UI.

September 6, 2026 14:39 PDT — operator: it belongs in our web UI and
must be triggered from there. Lane is live on bkc.edge as
`baremetal-openshift-lab-prepare` / Server2 OKD — Console +
Virtualization. Queue Run with the action dropdown.

September 6, 2026 14:43 PDT — operator: once OKD Console is up, the
kube1/2/3 shape on virt is **sft-kube1/2/3**, then rx-demo and
SuiteCRM on that cluster. Lock:

```text
sft-kube1.lab.auzietek.com
sft-kube2.lab.auzietek.com
sft-kube3.lab.auzietek.com
kubectl --context bkc-sft-k8s
```

Those are OKD VirtualMachines, kube inside. Do not claim
`192.168.1.14` / `.59` / `.239`. PVE kube1/2/3 stay the smoke until
this context is decent. rx-demo reuses `rx-demo-k3s-deploy` with the
new context. SuiteCRM is namespace+pods (137 stays source, not V2V).
Draft lane: `okd-sft-kube-lab-prepare` (planned, UI visible, Queue
Run disabled until Console receipt).

September 6, 2026 14:44 PDT — operator: Google's AI makes OKD
bare-metal look easy next to OpenStack. Lab take: the *product* is
easier (one installer, one Console, operators instead of Keystone +
Nova + Neutron + Cinder). This lab already paid the hard OpenStack
tax on Server1 (`native-openstack-all-in-one`). What is still not
easy, and stays in the pipeline: firmware/PXE, `api` + `*.apps`
DNS, the agent ISO, then virt. Do not treat a chatbot summary as
the install. Queue Run on bkc.edge is the proof.

September 6, 2026 14:54 PDT — operator: SCOS it is (engineers end
on RHEL). Blow server2 away. Cattle. Destructive `cluster` is the
agent ISO + UEFI virtual-CD cycle.

September 6, 2026 15:10 PDT — DNS lock: `openshift01.lab.auzietek.com`
is the metal A (like `openstack01`). Operator UI is
`sft-console.lab.auzietek.com` on lab-edge with the existing
Let's Encrypt wildcard. `sft-oauth` for login. Map file is
`ops/lab-certs/lab-auzietek-map.json`. Do not write ns1 dnsmasq.
`sft-kube1/2/3` wait for VM addresses.

September 6, 2026 15:32 PDT — standup is a multi-stage Queue Run:
`apply-lab-dns` → `build-okd-agent-iso` → `boot-okd-metal`.
virt/console after API. Not five dropdown clicks.
