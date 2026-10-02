# Server2 OKD rescue storage migration

Authorized on 2026-09-07: preserve the installed cluster, reduce its OS filesystem,
and separate VM storage. XFS has no in-place shrink, so this is an offline
backup, recreation and restore through SystemRescue PXE.

Target identity: PERC virtual disk WWN `0x61866da0b843f60008b71b7b029d853f`,
server2 management MAC `20:04:0f:e9:70:40`, address `10.20.0.241`.
The original disk has four partitions, no unallocated space and no LVM pool.

Planned layout:

- Preserve BIOS boot, EFI and `/boot` partitions and their identities.
- Recreate partition 4 as 384 GiB XFS, preserving its start, partition UUID,
  filesystem UUID and `root` label.
- Partition 5 is an LVM PV in `bkc_storage`.
- A 2 TiB `vm_disks` LV supplies XFS at `/var/hpvolumes`.
- Leave the remaining volume-group space free for future storage services.

Existing PVC contents move to the new filesystem at the same host path.
Kubelet requires that mount, preventing a failed storage mount from silently
placing new VM disks back on the OS filesystem. The activation/mount units and
kubelet dependency are then persisted through a MachineConfig.

## Phases and receipts

1. `prepare`: checksum-pinned SystemRescue 13.02, backup tools, temporary rescue
   identity, staged Jinja enrollment and PXE assets. Enrollment writes no disks.
2. `rescue-smoke`: disposable QEMU VM verifies boot, enrollment, SSH and tools.
3. `backup-etcd`: native cluster backup copied privately to the factory.
4. `boot-rescue`: MAC-scoped PXE, graceful shutdown, rescue handoff, PXE disarm.
5. `backup-filesystem`: read-only root mount, XFS dump, GPT and boot backups.
6. `trial-restore`: restore into a sparse 384 GiB image on the R730; compare file
   contents, permissions, ownership, links, ACLs and xattrs; run `xfs_repair -n`.
   Reconcile symlink timestamps and long Unix socket paths from the read-only
   source with rsync, because xfsrestore does not reproduce those completely.
   A completed trial restore can resume reconciliation without recopying the dump.
7. `repartition`: require successful backup/trial receipts and exact disk identity
   before writing. Explicit XFS features match the installed 6.12 kernel; new
   rescue defaults for exchange and parent pointers are disabled.
8. `restore-root`: restore the verified dump and compare against the trial copy.
   The retained trial image also supplies the metadata/socket reconciliation.
9. `storage-layout`: create the separate PV/VG/LV, copy and verify existing PVC
   files, install boot dependencies and produce the MachineConfig.
10. `boot-installed`, `persist-storage`, `verify`: restore disk boot, confirm the
    same cluster identity, reconcile the MachineConfig, wait for operators and
    run the existing PVC persistence proof on the new filesystem.

`action=prepare` is the default and leaves server2 running. `action=smoke` checks
rescue only. `action=rescue` stops after the trial restore. `action=finish` starts
at repartition after a successful trial. `action=migrate` runs all phases.
`action=status` reads receipts. `resume_from` skips earlier stages only; each
stage still enforces its prerequisites. Partial partition, restore or VG state
is not automatically overwritten on retry and requires evidence-based recovery.

Factory backups and receipts: `/var/lib/bkc/okd-storage-migration/20260907` on
R730. This is private storage and contains cluster credentials and disk data.
Do not publish its contents through HTTP or commit them. Preserve backup and
trial image until the restored cluster has been accepted.

The rescue firewall permits key-based SSH from factory, ns1, edge and the
QEMU smoke-test gateway. SystemRescue otherwise drops incoming connections.
The disposable VM has a serial socket/log for diagnosing enrollment before
server2 is touched. Distinct known-hosts files separate installed and rescue
SSH identities.

References:
- https://www.system-rescue.org/manual/PXE_network_booting/
- https://www.system-rescue.org/manual/Run_your_own_scripts_with_autorun/
- https://docs.okd.io/latest/etcd/etcd-backup-restore/etcd-backup.html


## Accepted run

Completed 2026-09-07 19:10 UTC:
`74f38f40-4c76-4452-8e13-264c9dde6e65` (resumed storage-layout).
Prior stages' verified receipts were retained across retries. Final root is
384 GiB, VM filesystem 2 TiB, and VG free space is just under 919.25 GiB.
The same cluster returned, MachineConfig rolled out with a reboot, all cluster
operators were healthy, and the PVC persistence proof passed. Browser acceptance
showed Virtualization Available with zero alerts. Backup artifacts remain on
the factory; this pipeline does not automatically discard recovery copies.
