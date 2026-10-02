# Reconcile lab Portainer environments

BKC pipeline: agents → paths → register → verify. Uses the existing edge
Portainer CE 2.27.9 and upstream matching Kubernetes agent manifest:
https://downloads.portainer.io/ce2-27/portainer-agent-k8s-nodeport.yaml

Adds/reconciles edge Trixie Kubernetes and server2 OKD agents, tags environments,
and repairs the OpenStack Docker agent path. Kubernetes agents use the upstream
cluster-admin service account for Portainer's management features. Containers
run without privilege, host mounts or added capabilities. Headless discovery
publishes addresses before readiness to avoid an agent startup dependency loop.

OpenStack's existing single agent moved to a different Swarm node while its port
used host publication. The pipeline changes publication to ingress so the fixed
manager address works regardless of agent task placement. The old edge tunnel
is retained but Portainer points directly to the working manager port.

Server2's agent is reached through a supervised socat TCP relay on ns1's private LAN
address, 192.168.1.10:19093 → 10.20.0.241:30778. It forwards the agent TLS session;
Portainer's standard agent signature/authentication behavior is retained. Agent
registration uses the TLS options required by Portainer's agent API. The admin
credential is read from its existing private file on edge, never printed.

Existing endpoint IDs and tags are preserved. Names distinguish Lab Edge Swarm,
Edge Trixie Kubernetes, OpenStack Docker Swarm and Server2 OKD. ESXi remains
registered even when offline. Acceptance requests actual nodes/pods or Swarm
services through Portainer's authenticated proxy; stale status alone is not
considered evidence of a working environment. An unreachable ESXi endpoint is
reported as a warning, not silently removed or powered on.

Receipts: /var/lib/bkc/portainer/runs/<run-id> on involved hosts. Runtime files
are staged as executable scripts from BKC's per-run snapshot. Verification
removes the temporary API script and retains safe before/after inventories.

The ns1 firewall permits port 19093 only from edge 192.168.1.15 and the metrics
relay port 19094 only from the three edge Kubernetes nodes. Earlier failed
systemd socket listeners are disabled; supervised relay services are enabled.
The pipeline installs socat if absent. Agent TLS remains end-to-end.

## Acceptance

Run 93af6b0c-2804-4f74-b284-4c69c1427c37 completed 2026-09-08 00:03 UTC.
Actual API proxy inventory passed for Lab Edge Swarm (14 services at check),
Edge Trixie Kubernetes (3 nodes), OpenStack Docker Swarm (14 services) and
Server2 OKD (1 node). Environment IDs 1/2/6 were retained; OKD was added as ID7.
ESXi ID5 returned 502 and remains disconnected; its host/agent IPs were
unreachable from ns1, so it was not removed or powered on.

Final run ff6d5366-f435-4919-b8c9-ecf3568b47bc completed. The September 6 server2
reset notes confirm the old ESXi host was replaced by OKD. Endpoint ID5 is now
named Retired ESXi Swarm (server2), tagged retired, and excluded from active
connectivity acceptance. All four active environments passed actual API reads.
