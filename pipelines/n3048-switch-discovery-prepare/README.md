# N2024 Switch Discovery Prepare

Review-first discovery lane for the Dell Networking N2024 managed switch.
The bottom label identifies regulatory model `E04W`, regulatory type
`E04W001`, which Dell maps to the N2024 family.

This recipe is intentionally read-only. It declares the switch, management
endpoint, VLAN/port intent, and the observations BKC should collect before the
switch is used as the authoritative PXE evidence source.

## Known-good console path

The first working management path is the bare serial console cabled from
Server1 to the switch:

```text
Server1: r630-openstack-01 / 10.20.0.240
Device: /dev/ttyS1
Line: 9600 8N1, no flow control
Prompt: console>
Enable prompt: console#
Enable password: not required in the observed lab state
```

Observed identity:

```text
Model: Dell Networking N2024
Serial: CN0P8K2V282984C50089A01
Burned-in MAC: F8B1.5665.3306
Firmware active: 6.2.0.5
```

## Management takeover state

The switch has been minimally taken over for lab management:

```text
Hostname: n2024-lab
Management IP: 10.20.0.100/24 on VLAN 1 by DHCP
SSH: enabled on tcp/22
HTTP: enabled on tcp/80
HTTPS: not enabled yet; switch needs a certificate first
Local admin: admin, privilege 15
```

Modern OpenSSH clients need the legacy RSA host-key option for this firmware:

```bash
ssh -o HostKeyAlgorithms=+ssh-rsa -o PubkeyAcceptedAlgorithms=+ssh-rsa admin@10.20.0.100
```

Next certificate step: use ns1 as the lab CA, issue a cert for
`n2024-lab` / `10.20.0.100`, import it into the switch, select it with
`ip http secure-certificate`, then enable `ip http secure-server`.

Keep switch configuration mutation gated until config export and rollback are
captured.

The first runnable provider should collect:

- management reachability
- model/firmware
- interface list
- VLAN summary
- LLDP/CDP neighbors when available
- MAC address table
- port-to-node evidence for R630 NICs and ns1 uplinks

Do not push switch configuration until we have a known backup/export path and
out-of-band recovery access.
