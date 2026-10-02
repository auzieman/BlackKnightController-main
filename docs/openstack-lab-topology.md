# OpenStack Lab Topology

The OpenStack lab should be treated as a routed island behind controlled entry
points, not as another flat extension of the home LAN.

## Naming

Preferred DNS suffix:

```text
lab.auzietek.com
```

Avoid using `.local` unless we intentionally disable or work around mDNS
behavior. `.local` is commonly claimed by multicast DNS and tends to create
awkward split-DNS failures on Linux desktops, macOS, and some appliances.

Useful aliases can still be created for demo friendliness:

```text
bkc.lab.auzietek.com
grafana.lab.auzietek.com
openstack.lab.auzietek.com
horizon.lab.auzietek.com
```

Current controller ownership:

```text
bkc.lab.auzietek.com       primary BKC, OpenStack Docker Swarm bkc-alt
192.168.1.15:5000          legacy/fallback edge BKC, not the primary brain
192.168.1.9                edge/utility host: IPFire/ns1/NFS/Grafana helpers
```

## Network Shape

Original design subnets used `10.1.x` placeholders. The current living lab uses
`10.20.0.0/24` for the management/provisioning/service fabric while the
OpenStack tenant network remains private at `172.24.10.0/24`.

Current live shape:

```text
192.168.1.0/24     home LAN, operator-side access where routed/proxied
10.20.0.0/24       lab management/provisioning/service fabric
172.24.10.0/24     OpenStack tenant/internal network
192.168.2.0/24     server2 OKD service network (added 2026-09-07)
```

Server2 now has management `eno1` at `10.20.0.241/24` and service `eno2`
at `192.168.2.241/24`. ns1 retains `10.20.0.10/24` and adds
`192.168.2.10/24` on its lab link. DHCP models these as a shared physical
network with distinct subnets; no switch VLAN changes were made. Server2's
preferred default route remains on management. Other hosts' existing service addresses
on `10.20.0.0/24` remain in use.

Physical switch convention while VLANs are still flat:

```text
left side          service / uplink / operator-visible provider paths
right side         management / provisioning / BMC / LOM control paths
```

The exact VLAN IDs can be assigned later. The BKC model should store the subnet
role independently from the VLAN number so we can renumber without breaking
pipeline intent.

For the current single-node OpenStack host, use a dual-homed service pattern:

```text
VM tenant NIC      172.24.10.x  internal cluster/application traffic
VM service NIC     10.20.0.x    lab-visible service/API/edge traffic
```

This keeps tenant traffic private while letting selected service VMs receive a
real lab-side address. The current OpenStack host already has the intended
provider plumbing shape: `flat_networks = provider`,
`bridge_mappings = provider:br-ex`, and `br-ex` mapped to the secondary service
NIC path. Bring up and validate the provider side before depending on it for
browser or Docker API access.

The first managed switch target is the Dell PowerConnect N3048. BKC should
discover it read-only first, then connect switch ports, VLAN roles, observed
MACs, and PXE events to the physical server model. See
`docs/switch-discovery-and-pxe.md` and
`pipelines/n3048-switch-discovery-prepare/`.

## Edge Pattern

Use a small number of intentional entry points:

- `ns1`: provisioning router, DNS authority/forwarder, DHCP/PXE/HTTP image
  service, and temporary route anchor.
- `bastion-01`: SSH and operator entry point into the 10.1.x networks.
- `nginx-edge-01`: reverse proxy for browser-facing lab services.

Most OpenStack hosts and services should not need direct presence on
`192.168.1.0/24`. Browser and API exposure should flow through `nginx-edge-01`
or a later OpenStack load balancer/provider network.

## Service Placement

Candidate migration targets:

```text
BKC API/UI           -> 10.1.2.x behind nginx-edge-01
Grafana              -> 10.1.2.x behind nginx-edge-01
Loki/metrics stack   -> 10.1.2.x internal first, proxied only where useful
Registry/cache       -> 10.1.2.x internal
Horizon              -> 10.1.2.x behind nginx-edge-01
OpenStack APIs       -> 10.1.2.x internal/proxied as needed
Bastion SSH          -> 192.168.1.x plus 10.1.1.x
```

This gives a clean demo story: the home LAN can reach a few stable names, while
the actual lab platform remains its own managed network.

## Workstation Routing and DNS

There is no universal `/etc/routes.d` standard across Linux desktops. The most
reliable workstation pattern is:

1. Keep the workstation on normal home LAN DHCP.
2. Add persistent static routes for lab subnets through the lab router/bastion.
3. Add split DNS for `lab.auzietek.com`.

If the workstation uses NetworkManager, store the routes on the home LAN
connection:

```bash
nmcli connection modify "Wired connection 1" +ipv4.routes "10.1.0.0/16 192.168.1.10"
nmcli connection modify "Wired connection 1" +ipv4.dns "192.168.1.10"
nmcli connection modify "Wired connection 1" +ipv4.dns-search "lab.auzietek.com"
nmcli connection up "Wired connection 1"
```

If we use `systemd-resolved`, split DNS can be made more explicit:

```bash
resolvectl dns <interface> 192.168.1.10
resolvectl domain <interface> "~lab.auzietek.com"
```

For BKC automation, a small workstation-prep pipeline should render one of
these patterns based on the detected network manager rather than hand-editing
global resolver files.

## BKC Modeling

Represent the route and DNS pieces as first-class resources:

```text
network:home-lan
network:lab-provisioning
network:lab-management
network:lab-services
network:lab-tenant-provider

node:vm:ns1
  -> routes_to -> network:lab-provisioning
  -> routes_to -> network:lab-management
  -> provides_dns -> zone:lab.auzietek.com
  -> provides_pxe -> network:lab-provisioning

node:vm:bastion-01
  -> bridges_access_to -> network:lab-management

node:vm:nginx-edge-01
  -> proxies -> service:bkc
  -> proxies -> service:grafana
  -> proxies -> service:horizon
```

The Resource Graph should eventually show this as home LAN on the left, edge
nodes in the middle, and OpenStack/VMware lab networks on the right.

## ns1-Owned OpenStack Edge Reservation

`ns1` owns DHCP and service address hygiene on `10.20.0.0/24`. Keep normal DHCP
small and predictable, then reserve a high lane for OpenStack provider/floating
addresses.

Current allocation model:

```text
10.20.0.100-10.20.0.120   ns1 DHCP dynamic lab leases
10.20.0.230               bkc-swarm-mgr-01 direct provider/service port
10.20.0.231               tenant-demo-router external/SNAT address
10.20.0.232-10.20.0.239   OpenStack floating/service IP pool A
10.20.0.240-10.20.0.242   reserved: server1, server2 provisioning, Kolla public
10.20.0.243-10.20.0.253   OpenStack floating/service IP pool B
10.20.0.232               OpenStack app FIP: bkc-alt on :5000, micro-blog on :18081
```

The normal browser/API path for OpenStack-hosted lab apps is therefore:

```text
edge.lab.auzietek.com:8090
  -> lab-edge nginx
  -> 10.20.0.232:18081
  -> Neutron floating IP
  -> bkc-swarm-mgr-01 / 172.24.10.183:18081
```

The normal browser/API path for the primary lab BKC is:

```text
bkc.lab.auzietek.com
  -> lab-edge nginx
  -> 10.20.0.232:5000
  -> Neutron floating/service IP
  -> bkc-alt_bkc on the OpenStack Docker Swarm
```

Cold bring-up regression fixed on 2026-08-07: Neutron agents, router, floating
IP association, ARP for `10.20.0.232`, and the direct provider/service SSH path
can all look healthy while the app FIP is still broken. The failing state showed
DNAT from `10.20.0.10` to `172.24.10.183:5000` stuck as `UNREPLIED`. The fix was
two-part: allow tenant-side `tcp/5000` in `bkc-openstack-swarm-allow`, and keep
the dual-homed swarm manager's tenant-source replies on `ens3` while
provider-source replies stay on `ens4`. Do not declare the OpenStack service
network healthy until `curl -I http://10.20.0.232:5000/` succeeds from both ns1
and lab-edge.

The previous `10.20.0.240:18091` namespace tunnel is retained only as a
diagnostic fallback. If a pipeline needs it for discovery, it should record that
it is bypassing the normal OpenStack edge model.

## First Pipeline Slice

The next useful pipeline should be review-first:

1. Declare the DNS zone and subnets.
2. Validate ns1 can route to each lab subnet.
3. Validate workstation route and split-DNS intent.
4. Plan `bastion-01`.
5. Plan `nginx-edge-01`.
6. Record service migration targets for BKC, Grafana, registry/cache, and
   Horizon.

Actual route mutation should stay gated until the switch/VLAN details and final
ns1 interface mapping are known.
