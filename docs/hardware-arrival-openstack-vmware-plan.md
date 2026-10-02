# Hardware Arrival: OpenStack and VMware Tracks

The incoming R630-class hardware should be treated as physical inventory before
it becomes hypervisor capacity. BKC should know the server, BMC, NICs, MAC
addresses, provisioning profile, image assets, and validation evidence before a
disk is touched.

## Track Split

Two tracks are prepared:

- OpenStack lab track: prove BKC can PXE install a base OS, enroll the host,
  validate the hardware baseline, and hand off to an OpenStack installer
  provider.
- VMware evaluation track: prove BKC can PXE install or prepare an ESXi-style
  host from operator-supplied evaluation media, validate first boot, and
  optionally register it with a trial vCenter.
- OpenShift transpose track (2026-09-05): PXE the same Trixie base, then
  `trixie-openshift-host-prepare`. Do not migrate VMware guests. Reuse existing
  BKC workload pipelines on the new host. See
  `docs/openshift-transpose-plan-2026-09-05.md`.

These tracks should share the same lower layers: BMC discovery, DHCP/PXE/HTTP
delivery, one-shot boot intent, image checksum validation, installer events,
first boot evidence, and BKC enrollment.

Current host assignment:

```text
first R630    Debian/Trixie service-LAN PXE validation, OpenStack host prep path; iDRAC observed at 192.168.1.240
second R630   experimental ESXi installer ISO boot path; iDRAC observed at 192.168.1.122
```

## Delivery-Day Checklist

1. Record each server serial number, asset tag, iDRAC/BMC address, and rack
   label.
2. Record each provisioning NIC MAC address before enabling destructive PXE
   install.
3. Decide whether the first host is assigned to OpenStack, VMware, or a
   temporary rescue profile.
4. Validate ns1 provisioning services on the isolated provisioning network.
5. Cache only legal/operator-supplied installer media and checksums.
6. Run validation-only BKC pipelines before enabling disk writes.
7. Enable one-shot PXE install only after BMC and MAC identity match.
8. Clear PXE install state after first boot so hosts do not reinstall.
9. Enroll the installed host with the appropriate control plane: BKC SSH for a
   Linux base OS, VMware API/SSH for ESXi-style hosts.
10. Record evidence in the Resource Graph and pipeline run history.

## OpenStack Preparation

The OpenStack lane should initially focus on host readiness rather than full
cloud deployment. The useful first proof is:

```text
physical_machine
  -> bmc reachable
  -> provisioning NIC identified
  -> base OS image validated
  -> one-shot PXE intent rendered
  -> base OS installed
  -> BKC SSH enrolled
  -> Trixie Neutron/Open vSwitch host prep completed
  -> virtualization, disk, NIC, and time checks passed
  -> OpenStack installer inventory produced
```

Installer choice should remain a provider boundary. Kolla Ansible, OpenStack
Ansible, or another installer can consume the same normalized host facts later.

The first concrete host-prep recipe is
`pipelines/trixie-openstack-host-prepare/`. It installs the OpenStack client,
Neutron host packages, Open vSwitch, kernel module settings, and sysctl values,
but leaves Neutron agent activation deferred until the control plane provider
supplies RabbitMQ, auth, and ML2 configuration.

The first useful cloud-level proof is not just that OpenStack packages exist. It
is that BKC can authenticate to the OpenStack API, see Horizon, seed a small
project, create network/compute primitives, and boot a smoke instance. Capture
that boundary with `pipelines/openstack-lab-seed-and-validate/`.

Seeded baseline:

```text
Horizon dashboard
Keystone API credentials
bkc-demo project
bkc-demo-admin user
provider-lab external network
tenant-demo-net self-service network
bkc.nano flavor
cirros-bkc-smoke image
bkc-demo-key keypair
bkc-demo-allow-ssh-icmp security group
bkc-openstack-smoke-01 instance
```

Once that path works, the validation loop should become:

```text
bare-metal reset
  -> PXE base OS install
  -> BKC firstboot enrollment
  -> Trixie OpenStack host prep
  -> selected OpenStack installer provider
  -> Horizon/API validation
  -> seed cloud primitives
  -> launch smoke VM
  -> record evidence
```

Before touching the R630s, BKC can smoke test the package/config path with
`pipelines/trixie-openstack-package-smoke/` against a clone or reuse of the
foo.bar SuiteCRM Trixie VM. That proves the repeatable install/config mechanics
without claiming the VM can run a real OpenStack role.

The edge network should be planned before migrating BKC into the new platform.
Use `10.1.0.0/24` for provisioning, `10.1.1.0/24` for management, and
`10.1.2.0/24` for service/API exposure. Browser-facing services should be
reached through a planned `nginx-edge-01` proxy, and operator SSH should enter
through a planned `bastion-01` instead of putting every lab service directly on
the home LAN.

The preferred DNS suffix is `lab.morgans.home.arpa`, not `.local`, because
`.local` commonly collides with mDNS. The first draft recipe for this layer is
`pipelines/openstack-lab-edge-network-prepare/`; the full topology note is
`docs/openstack-lab-topology.md`.

## VMware Evaluation Preparation

The VMware lane is experimental at first. It should keep repository data
sanitized while BKC explores ESXi installer-media handling, first boot, and
management API validation. VMware installation media, licenses, and evaluation
entitlements are operator-supplied and should not be committed.

Current lab media reference:

```text
/home/auzieman/Projects/blackknightcontroller-vmware/VMware-VMvisor-Installer-8.0U3e-24677879.x86_64.iso
sha256: 9782c96ffd01cc56da17ec31573da69f4cba2f9402e67c8b55d05d9472c7376a
```

This path is a local operator media cache. BKC may validate and stage from it,
but the ISO must remain outside git.

The useful first proof is:

```text
physical_machine
  -> bmc reachable
  -> provisioning NIC identified
  -> operator-supplied installer asset validated
  -> ESXi-style kickstart intent rendered
  -> one-shot PXE install planned
  -> management endpoint reachable
  -> datastore and management NIC evidence recorded
  -> optional vCenter registration planned
```

This keeps the enterprise demonstration track realistic without hard-coding
VMware-specific assumptions into the core provisioning model.

For the second host, the next required runtime fact is the provisioning NIC MAC.
Once observed, add it to the runtime dictionary for
`baremetal-vmware-trial-prepare` and keep the lane gated until the ISO checksum
and one-shot boot intent validate.

## Current Storage Assumption

The first OpenStack host currently has three approximately 1 TB mechanical
drives. For the first lab run, RAID5 is acceptable when capacity matters more
than write performance. RAID1 plus a single scratch/data disk is the simpler
fallback. RAID10 should become the preferred VM-heavy layout once four or more
drives are available.

## Prepared Recipes

- `pipelines/baremetal-openstack-lab-prepare/`
- `pipelines/baremetal-vmware-trial-prepare/`
- `pipelines/openstack-lab-seed-and-validate/`
- `pipelines/trixie-openshift-host-prepare/`
- `pipelines/trixie-openshift-package-smoke/`
- `pipelines/baremetal-openshift-lab-prepare/`

Both recipes are draft/review-first. They intentionally do not expose runnable
install buttons until real BMC credentials, MAC addresses, image checksums, and
provider actions are in place.
