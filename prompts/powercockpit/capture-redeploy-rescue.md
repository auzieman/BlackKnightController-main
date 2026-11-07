# BKC capture, redeploy and rescue slice

Use `$bkc-powercockpit-reference`. Read `docs/pxe-capture-redeploy-and-rescue.md`
and inspect the existing collectors/accepted storage migration before adding code.
Use the recovered image, layout, personalization and boot-action artifacts as
behavioral references. Reconcile any direct worker preparation into a reusable
pipeline/action artifact with a receipt; do not leave an unexplained one-off.

Implement only the requested slice: rescue enrollment, capture/catalog, restore,
or personalization/boot validation. Keep image manifests, target layout,
per-node identity and deployment records separate. Include source/destination
identity, consistency state, checksums, boot method, kernel/initramfs and driver
requirements, network discovery and stage validation. Make architecture and
firmware differences explicit adapters, not guessed universal boot commands.

Use a disposable VM/disk for automated acceptance. Prove the requested end state:
for deployment, local-disk boot, matching deployment marker, SSH identity,
filesystem/network and inventory verification. Prove inspection/resume after
interruption without blind re-partitioning. Source-media inspection does not
authorize production disk changes or network-boot service activation.
