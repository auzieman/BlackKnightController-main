# Bare Metal VMware Trial Prepare

Review-first preparation lane for validating an experimental ESXi exploration
track on the second R630.

This recipe assumes VMware evaluation media, licenses, and entitlements are
supplied by the operator and are not committed to the repository. BKC should
only store sanitized node identity, boot intent, validation evidence, and
references to local image assets.

Current lab media reference:

- Source path:
  `/home/auzieman/Projects/blackknightcontroller-vmware/VMware-VMvisor-Installer-8.0U3e-24677879.x86_64.iso`
- Version label: `8.0U3e`
- Build: `24677879`
- SHA256:
  `9782c96ffd01cc56da17ec31573da69f4cba2f9402e67c8b55d05d9472c7376a`

The ISO itself remains outside the repository. The repository `.gitignore`
already excludes `*.iso`.

## Second Host Intent

The second physical R630 should use this VMware lane rather than the Debian
Trixie/OpenStack lane. This host is intentionally experimental: the first goal
is to prove installer-media handling, first boot, and ESXi management
reachability before treating it as stable lab capacity. Its provisioning NIC MAC
is intentionally marked
`runtime-required` until observed from DHCP/PXE traffic, the switch MAC table,
or iDRAC inventory. The authenticated Redfish inventory now identifies LOM1
as `20:04:0f:e9:70:40` on system serial `CN747516B80013`.

Current observed BMC state:

```text
r630-vmware-01 iDRAC/BMC: 192.168.1.122 on temporary home LAN DHCP
```

That address is useful for first contact and inventory collection. It is not
the final desired management placement; the BMC should move to the 10.x
management side after the switch/bridge path is validated.

Intended split:

```text
r630-openstack-01   Debian/Trixie PXE validation, later OpenStack prep
r630-vmware-01      experimental ESXi installer ISO boot and API validation
```

For the VMware host, BKC should validate the local ISO reference and stage
bootable installer assets from that operator-supplied media. The media itself
stays outside Git; only checksum, version, image-node identity, boot intent, and
validation evidence belong in the repository/runtime model.

`boot.cfg` is always derived from the exact staged vendor ISO. BKC changes only
the HTTP prefix, title, and kickstart URL, then verifies that every referenced
kernel/module exists. Do not maintain a copied module list across ESXi builds.

The runnable version should prove that BKC can:

1. Register a physical host and BMC before an OS exists.
2. Validate DHCP/PXE/HTTP installer delivery.
3. Render an ESXi-style unattended install profile from declared inputs.
4. Perform a one-shot PXE boot without causing install loops.
5. Validate management endpoint reachability after first boot.
6. Record datastore, NIC, API, and evaluation/license state evidence.
7. Optionally register the host with a trial vCenter or keep it standalone.

The lab access contract is deliberately split: `admin` / `changeme123@44` is the
operator login, while BKC receives root SSH access through its rendered public
key. BKC uses that SSH identity for automation and obtains short-lived ESXi API
sessions when API access is needed; no long-lived API token is committed.

Current filming target:

```text
Server2 ESXi management: https://10.20.0.114/
ESXi root/admin demo password: changeme123@44
```

VMware-specific API and installer details belong behind provider actions so the
physical node lifecycle stays shared with Linux, Windows, Proxmox, and future
platforms.
