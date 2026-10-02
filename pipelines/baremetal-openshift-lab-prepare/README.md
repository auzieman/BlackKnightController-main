# Server2 OKD Console and Virtualization

Server2 is `openshift01.morgans.lan`, management `10.20.0.241/24` on
`eno1` (`20:04:0f:e9:70:40`), service `192.168.2.241/24` on `eno2`
(`20:04:0f:e9:70:41`). Both interfaces remain active. Management owns the
preferred default route; the service subnet is directly reachable from ns1 at
`192.168.2.10/24`. Access from other subnets requires routing.

The factory is R730 (`10.20.0.130`); ns1 serves local DNS, DHCP and PXE.
Server2 uses classic BIOS PXE. iDRAC's VirtualMedia API currently refuses
access because of its license. Agent PXE has been verified on this hardware.

## Pipeline

Queue `standup` with **Destructive OKD reimage** enabled to boot the installer.
The pipeline dispatches, publishes DNS, builds or reuses the agent ISO,
publishes and boots Agent PXE, configures the service subnet, waits for
bootstrap and installation, installs community HCO through OLM, and verifies
the Console route and Virtualization plugin. It provisions `bkc-local` storage,
proves PVC persistence across pods, and publishes the IPFire/nginx edge through
`okd-lab-edge-publish`.

Each run snapshots its pipeline folder. Factory payloads are delivered to
`/var/lib/bkc/okd-runs/<run-id>/scripts`, made executable, and executed through
SSH. Script inputs use environment variables with lab defaults. Retained
payloads and BKC run events provide diagnostic receipts; cleanup is deferred.
Some older templates and driver settings still contain hardcoded lab values;
`defaults.json` is not yet universally wired into those scripts.

For live progress while installation occupies the slow worker, queue the
separate **Server2 OKD — Status and diagnostics** pipeline (`baremetal-openshift-lab-status`).
It uses the regular worker queue, including operator, node and edge diagnostics.

Recovery actions:

- `build-iso`: build or reuse factory assets, preserving existing cluster state.
- `build-pxe`: recover PXE assets from the saved agent state and base ISO.
- `boot-pxe`: publish and boot existing PXE assets; requires destructive opt-in.
- `service-network`: configure ns1 and the live agent's separate service subnet.
- `finish`: resume installation waits, HCO, storage, Console and edge publication after agent setup.
- `storage`: provision local CSI storage and run the persistence proof.
- `install-status`, `install-debug`: inspect the installed cluster without reprovisioning.
- `dns`, `virt`, `console`: repair or verify one boundary.
- `status`, `reset`, `prove`, `host-prep`: older Trixie preparation actions.

Do not rebuild cluster identity to retry a running installation. Existing state
is preserved; use `finish` after a successful agent handoff. A new cluster
requires deliberate preparation of a separate factory directory.

## Local DNS

`api` and `api-int` have exact records under `openshift01.morgans.lan`.
Only `*.apps.openshift01.morgans.lan` is a wildcard. A wildcard for the entire
cluster domain fails Agent validation. ns1's dedicated
`bkc-morgans-lan-dns.service` serves these records independently of DHCP.

The `sft-console.morgans.lan` and `sft-oauth.morgans.lan` aliases currently point
to edge `192.168.1.15`; edge route acceptance is separate from the factory's
internal Console check. Do not claim those aliases work from DNS alone.

## Acceptance

Success requires native installer completion, node/operator readback, HCO
Available, an enabled `kubevirt-plugin`, and a successful Console HTTP response.
Recovery actions skip unrelated stages; their success is not evidence that the
whole cluster or Virtualization is installed.

## Browser access

Use **https://sft-console.lab.auzietek.com**. OAuth uses
`sft-oauth.lab.auzietek.com`; both are covered by the existing lab wildcard
certificate. The publication lane owns DNS, IPFire forwarding, nginx, and
OKD component routes. See [edge pipeline](../okd-lab-edge-publish/README.md).
The older morgans.lan edge aliases are not supported browser entry points.
