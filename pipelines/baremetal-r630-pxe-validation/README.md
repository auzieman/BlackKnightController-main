# Bare Metal R630 PXE Validation

Validation and demonstration lane for the physical-first provisioning model.

This pipeline is intentionally non-destructive. It should prove that BKC can
reason about a powered-off physical server through declared hardware identity,
BMC reachability, NIC/MAC identity, DHCP/PXE boundaries, image assets, and
validation evidence before an operating system exists.

The later runnable version should collect real evidence from BMC/IPMI/Redfish,
DHCP leases, HTTP image checks, iPXE requests, installer callbacks, and first
boot enrollment.

## First Observed Host

The first R630 PXE NIC observed during hardware bring-up is:

```text
MAC: 80:18:44:de:fd:38
LAN/PXE lease: 192.168.1.242
PXE server: 192.168.1.10
Profile: debian-trixie
```

This is the service/LAN-side boot path. The iDRAC/BMC management side should be
tracked separately as a management node with a 10.x address once the dedicated
management cabling, VLAN state, and bridge carrier are validated.

The existing `ns1-trixie-pxe-smoke` preseed model already proves the intended
enrollment pattern: create the install user, install `openssh-server`, inject
the BKC public key into `authorized_keys`, enable SSH, and reboot into a host
that BKC can control. During the first physical hardware pass, manual password
or key resets are acceptable as evidence-gathering steps, but the stable target
state is unattended Trixie install plus first-boot BKC SSH enrollment.

Storage should be validated before the destructive install gate. The current
first-host disk profile is three approximately 1 TB mechanical drives. Prefer
hardware RAID5 through the PERC/iDRAC path if capacity is the priority; use
RAID1 plus a single scratch/data disk if simpler recovery is more important.
Post-OS Linux storage configuration remains the fallback when firmware
automation is not ready.
