# Edge storage status

Read-only operational companion to `edge-storage-prepare`. Reuses its versioned
dispatcher/defaults from the BKC runtime. Reports Proxmox storage, guest disk and
inode availability, fstab verification, nodes, StorageClasses, PVs and PVCs.
Warnings identify Proxmox storage below 15% free or the thin pool below the
400 GiB floor. This is an on-demand inventory, not a running metrics collector.

Receipts: Proxmox `/var/lib/bkc/edge-storage/runs/<run-id>/status.json`, plus BKC
stage output. It changes no volumes, exports, claims or workload pods.

Primary BKC acceptance: run `7389c65e-9ad8-4a28-ab87-0c662512b569`, complete
2026-09-07 21:19:41 UTC. Proxmox local/root capacity warning remains visible.
