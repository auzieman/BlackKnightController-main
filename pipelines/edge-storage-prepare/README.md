# Edge persistent storage

Provisions storage for edge Kubernetes monitoring/Git and ns1 NFS through BKC.
This does not install/migrate Grafana, Prometheus, Loki, Tempo or Gitea.

## Allocation

| VM | New disk | Use |
| --- | --- | --- |
| 147 / kube1 | 128 GiB | Prometheus 80 GiB, Grafana 8 GiB |
| 148 / kube2 | 128 GiB | Loki 96 GiB, Tempo 16 GiB |
| 149 / kube3 | 128 GiB | Gitea 96 GiB, database 16 GiB |
| 129 / ns1 | 256 GiB | New NFS: artifacts 96 GiB, backups 96 GiB, Debian cache 48 GiB |
| 129 / ns1 | 64 GiB | Online expansion of the existing root LV/XFS, which also holds the existing Swarm NFS share |

Total new virtual capacity: 704 GiB on Proxmox local-lvm. Allocation requires
at least 400 GiB physical free space after subtracting all new disk capacities.
Thin provisioning does not reserve physical extents; other VMs can consume the
remaining pool. Monitor physical thin-pool data/metadata as well as guest disks.

PV sizes are scheduling reservations, not enforced per-directory filesystem
quotas. Local directories share each node's 128 GiB filesystem; NFS directories
share 256 GiB. Unassigned filesystem headroom is intentional. Hard per-service
quotas and live Grafana capacity alerts remain separate follow-up work.

## Pipeline

`prepare -> allocate -> guest-storage -> pvc -> verify`

Worker dispatcher uses env inputs, renders the Jinja manifest, atomically stages
executable scripts and configuration, executes over SSH, then removes executable
payloads after successful verification. Run receipts/manifests remain under
`/var/lib/bkc/edge-storage/runs/<run-id>` on the relevant hosts. Disk ownership
markers and mount receipts remain in `/var/lib/bkc/edge-storage`.

Proxmox VM names/UUIDs, disk slots, sizes and serials are checked before
allocation. Guest formatting requires an exact disk serial/size and a blank disk;
ownership receipts allow reruns. No existing disk is reformatted. The existing
Proxmox guest agents enroll the BKC public SSH key on kube1/2/3; private key
material is not delivered. ns1's existing authentication is reused.

The root-relief disk becomes an additional PV in ns1's existing root VG. This
intentionally makes that disk a boot dependency; include it in VM backup/restore.
XFS grows online and is not shrunk or moved. Existing NFS exports stay intact.
New `/srv/nfs/kubernetes` exports are restricted to the three current edge node
IPs with root squash. Direct server2 access is not yet configured.

`bkc-edge-local` uses static local PVs, node affinity and WaitForFirstConsumer.
`bkc-ns1-nfs` uses static NFS PVs with RWX. All PVs use Retain and explicitly bind
to named claims in monitoring, gitea and shared-storage namespaces. There is no
dynamic provisioner or default StorageClass. Backing directories allow arbitrary
container UIDs; access control depends on cluster RBAC and NFS client restrictions.
Mount dependencies prevent kubelet/containerd or nfs-server starting over an
unmounted data directory. No existing services are restarted for this change.

Verification uses distinct non-root writer/reader pods for all nine claims,
records pod UIDs/image IDs, and verifies NFS from kube1 then kube2. It leaves the
claims and a small `.bkc-proof` file, removes successful probe pods, and retains
failed pods for debugging. `action=verify` skips provisioning but still creates
probe pods and updates proof files; it is not strictly read-only. It does not
reboot nodes or prove survival of physical Proxmox failure. All these disks
currently reside on the same physical Proxmox host.

## Debug and recovery

- Read the BKC stage error and host run receipts; use `qm config`, `lsblk`,
  `findmnt`, `exportfs -v`, `kubectl describe pod/pvc` and namespace events.
- Fix the cause and rerun the pipeline. Do not remove ownership markers to bypass
  a signature refusal, and do not delete/recreate existing disks to retry.
- A deleted claim leaves its Retain PV/data for explicit recovery; the pipeline
  does not clear claimRef or automatically reassign old data.
- Unmount only unused storage. Root-relief is not detachable after LV expansion.
- PVC retention is not backup. The backups claim is capacity for future backup
  jobs, not evidence that backups exist. Keep a recovery copy off this host.

## Acceptance

The live provisioning and both primary BKC review checks completed successfully.

Live provisioning completed 2026-09-07 21:15:42 UTC on edge BKC, run
`c20eab40-3874-48cd-a925-4af702bdc042`. All nine claims passed write/read using
different pods; all three NFS claims passed across kube1 and kube2. Successful
probe pods were deleted. Edge status run
`f839bbaf-df6a-4ceb-8b97-d62b703b11d3` completed 21:16:12 UTC.

Catalog/scripts are also published to the primary BKC behind bkc.lab for the
walkthrough. Primary-instance verification is recorded separately; it is not
represented as the original provisioning run.

Primary BKC verification completed 2026-09-07 21:19:32 UTC, run
`c1b4a4c7-34e6-43bc-aa14-4a03403ce727`; primary status completed 21:19:41 UTC, run
`7389c65e-9ad8-4a28-ab87-0c662512b569`. Both are reviewable at bkc.lab.
