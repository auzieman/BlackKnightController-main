# Lab Kubernetes and OpenShift inventory

Run `lab-kubernetes-inventory` in primary BKC. No inputs required.

- **collect:** deliver an executable Python collector to the factory (server2 OKD) and edge kube1. Supply CLI, kubeconfig, and cluster identity as environment variables. Read API resources, return a sanitized snapshot, remove remote scripts.
- **publish:** atomically replace primary BKC's default-tenant `kubernetes_inventory.json` only after both collections succeed. Retain the preceding snapshot in the run directory. This file is separate from the older single-cluster integration scan.
- **enable:** install the graph adapter, workbench projection and dynamic expansion hook as immutable Swarm configs on primary web, preserving its existing graph implementation and theme. Update only when content changes; retain original service spec and graph source, roll back the service if acceptance fails. Subsequent identical refreshes require no web restart.
- **verify:** check run identity, both clusters, nodes, and unique object UIDs. Enable also verifies graph ingestion and four existing UI routes using an isolated Flask session for the existing admin.

Browse `/inventory?q=okd-server2`, `/inventory?q=edge-kubernetes`, or `/resources/legacy?kind=volume-claim`. The inventory tree and resource relationship views expose all collected kinds; the overview canvas always includes Server2 OKD and Edge Kubernetes. Click a cluster to expand Nodes, Projects, System projects, Storage, and Operators, then expand individual objects. All inventoried resources remain reachable without putting hundreds of pods on the initial canvas.

Includes nodes, namespaces, deployments, StatefulSets, DaemonSets, ReplicaSets, jobs, CronJobs, pods, services, ingress/routes, PVCs/PVs, storage classes, OpenShift operators/version, and actual KubeVirt VMs/instances when the API exists. Cluster + object UID avoids cross-cluster name collisions. Relationships include namespace membership, controller ownership, pod placement, mounts, volume binding, storage class and route backend. Labels retain app grouping. Secrets, ConfigMaps, full pod specs and environment variables are never collected.

This is an on-demand snapshot, not a watch. Entries become stale after 24 hours; deleted resources disappear after a successful refresh. Failed collection leaves the previous published snapshot intact. No workload or storage resources are changed. Administrative kubeconfigs stay on their existing management hosts. Optional absent APIs are recorded; access errors fail collection rather than silently erasing objects.

Receipts: worker `/tmp/bkc-runs/<run>/lab-kubernetes-inventory/`; primary management host `/var/tmp/bkc-kube-inventory/<run>/`. Original code/config receipts are private. The feed currently serves primary BKC; it does not replace separate edge/native BKC inventories or SSH host rules.
