# LAB 01 — Power Control

Consolidated R730 / openshift01, service tag 4XC6282, OS address 10.20.0.241.
Runs from edge BKC over its existing routed/shared-LAN connection. No IPMI,
DHCP, bridge, firewall, retired R630, or Proxmox power actions.

- `status`: read-only OS identity, OKD operator readiness, model mirror,
  VM listing, and HTTP checks for edge BKC, native BKC, console, Ollama and WebUI.
  A failed check fails the run. SSH failure means unreachable, not proven off.
- `start`: iDRAC is disconnected; power the R730 on physically first. After
  control-plane and mirror checks pass, restore VM policies saved by `stop`
  and check application health. If recovery is still underway, rerun start.
- `stop`: verify the chassis identity; save VM policies durably; request VM
  shutdown and wait up to five minutes for VM instances to exit; sync; schedule
  OS poweroff in ten seconds. No explicit force/hard-off fallback. KubeVirt
  applies each VM's configured termination grace period. A timeout leaves the
  host running and the saved policies available for `start` recovery.

Edge/Proxmox/ns1/IPFire stay running. OS poweroff being accepted does not prove
physical power-off; the disconnected BMC cannot confirm that remotely.
A manual power-on after a planned stop requires `start` to restore parked VMs.
After an unplanned outage, normal VM autostart remains unchanged.

VM state: `/var/lib/bkc/lab-power/resume.json` on R730 (root-only). Restoration
checks VM UIDs and refuses to overwrite policies changed by another operator.
Unmanaged VM instances block stop before any VM changes. A partially completed
stop also retains the recovery file; run start before retrying stop.

CLI aliases are preserved. `wait` retries startup gates for up to 900 seconds.
The readiness checks do not repair storage or change image registry policy.
SSH overrides: LAB_SSH_IDENTITY, LAB_SSH_KNOWN_HOSTS, LAB_SSH_STRICT.

Deployment: copy ops/lab-power.sh and ops/lab-power.py beside the pipeline
wrapper in both edge runtime and catalog directories. The wrapper continues
using BKC_INPUT_ACTION and the existing status/start/stop form.
