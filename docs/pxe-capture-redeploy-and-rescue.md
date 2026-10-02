# BKC PXE capture, redeploy, and rescue

Recorded from the user's design discussion on 2026-09-07. Preserve this as a
core-feature direction, not a one-off OKD migration. This document records the
design; it does not claim that generalized redeployment is implemented.

## Existing foundation and ancestry

The user described existing rescue-PXE collectors for raw `dd` images and
filesystem tar archives, streamed directly to the controller or through a remote
proxy collector. Locate and reuse those implementations before adding another
collector. The user identified TurboLinux PowerCockpit and Clonezilla as the
precedents for this workflow.

The accepted `okd-server2-storage-migrate` pipeline supplies a working example:
PXE rescue enrollment, remote XFS dump, partition and boot backups, trial restore,
guarded repartition, filesystem restore, metadata reconciliation, boot and
application verification. Its server-specific assumptions must become explicit
inputs before reuse on other machines.

## Capture contract

Store a versioned manifest alongside checksummed backup artifacts:

- Source disk identity, sizes, sector sizes, partition table and partition GUIDs.
- Filesystem types, labels, UUIDs, mount relationships, encryption and volume
  management where present.
- BIOS/UEFI mode, bootloader configuration, boot partitions, kernel, initramfs
  and kernel arguments. Partition-table backup alone does not capture all boot
  state.
- Selected capture method: whole disk (`dd`), filesystem archive (tar/XFS dump),
  or selected partitions/directories. Record consistency and quiescence state.
- Direct-controller or proxy-collector destination, checksums, restore
  prerequisites, and per-stage receipts. Keep credentials and private image
  contents outside public PXE assets and the repository.

## Redeploy contract

Discover and identify the destination, validate capacity and format support,
apply a supplied partition layout, restore selected content, then repair boot
configuration. Restore or install the required kernel and regenerate the
initramfs when storage or network hardware changes require different drivers.
Update boot and mount references when target identities change.

Make identity policy explicit: recovery of the same machine versus deployment
of a distinct clone. Handle machine IDs, host keys, network configuration and
application/cluster identity accordingly; an installed cluster disk is not
automatically a safe template for a new cluster member.

Verify filesystems, boot, networking and the intended services. A prepared,
tuned image may deploy faster than an installer, but measure that per image
and target. Filesystem captures support layout changes; raw disk images carry
the source layout's constraints.

## Rescue as an independent feature

Expose the same toolkit without requiring capture or redeploy: boot rescue via
PXE, discover and mount local disks or remote storage, diagnose boot/network/
filesystem problems, repair selected components, and pull selective backups.
Provide a debugging path with logs and receipts alongside automated stages.

## BKC execution model

Use existing pipeline machinery: supply environment variables or render Jinja
payloads, make scripts executable, deliver, execute, collect receipts, and clean
up according to retention policy. Keep rescue enrollment separate from disk
writes. Resume from validated stage state; do not blindly replay partitioning
or overwrite partial captures. Retain recovery artifacts until acceptance.

Next implementation work should first inventory the existing collectors and
boot toolkit, then extract reusable stages from the accepted OKD migration.
Preserve the working server2 pipeline while doing that refactoring.

Related: [accepted storage migration](../pipelines/okd-server2-storage-migrate/README.md)
and [pipeline triggers and stage watchers](pipeline-triggers-and-stage-watchers.md).
