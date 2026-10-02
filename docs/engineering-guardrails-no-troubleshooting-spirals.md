# Engineering Guardrails: Do Not Repeat Troubleshooting Spirals

## Why this note exists

During the Server1 Debian Trixie filming work, a common PXE installation path
expanded into repeated speculative changes and re-analysis. A run was labeled
`proven` without sufficiently durable proof that a fresh installation had
rebooted from its newly written disk and passed first-boot validation. Later
failures triggered discussion of alternate installers, firmware theories,
networking changes, and larger redesigns before the exact failing boundary was
captured.

The result was regression risk, operator frustration, lost filming time, and
unnecessary token and iteration cost. This is a bad BKC engineering pattern.
Do not repeat it.

## Required troubleshooting order

For a previously working pipeline:

1. Freeze the last known-good source and record its commit and artifact hashes.
2. Compare the failed run against that exact source, rendered artifacts,
   inputs, inventory, firmware state, and target hardware state.
3. Identify the last positively observed boundary and the first missing one.
4. Add read-only evidence at that boundary before changing implementation.
5. Change one causal variable only.
6. Run the smallest relevant automated test.
7. Perform one real end-to-end attempt.
8. Keep the change only when the intended end state is independently proven.

Do not begin with architecture changes, alternate products, blog-derived
recipes, or parallel installation paths when a known workflow has regressed.

## Evidence beats narrative

Do not infer successful installation from any of the following alone:

- PXE DHCP success
- kernel or initrd download
- preseed download
- installer process visibility
- package installation output
- a GRUB command exiting successfully
- an address answering SSH without proving target identity and deployment ID

A bare-metal Debian run is successful only when the same deployment proves:

- expected disk identity and firmware mode before erasure
- expected partition table and filesystems after installation
- GRUB target appropriate to the active firmware mode
- installed kernel, initramfs, and generated `grub.cfg`
- PXE disarmed before reboot
- local-disk boot
- expected host identity over SSH
- matching BKC deployment marker
- first-boot filesystem, network, SSH, and inventory validation

Until then, the pipeline remains `candidate`, even if it worked once.

## One-path rule

Maintain one Debian Trixie bare-metal workflow with an explicit firmware branch
inside it. Do not accumulate competing direct-login fixes, rescue scripts,
standalone wipe sessions, and alternate pipeline copies.

Normal debugging may use BKC SSH, iDRAC SOL, Redfish, HTTP logs, or rescue media
to collect evidence. Any required repair must be folded back into the single
pipeline before declaring success.

## Change budget

After the first failed retry:

- stop automatic retries;
- do not change more than one behavioral variable without a written causal
  explanation;
- do not widen scope until the current boundary has evidence;
- do not call a workaround a fix;
- do not promote a pipeline based on manually repaired state.

If two consecutive attempts fail at the same boundary, require a focused
diagnostic or controlled reference installation before another destructive
attempt.

## Known-good fragments

Once a script or template is end-to-end proven:

- assign it a stable fragment ID;
- record its SHA-256 digest;
- add a focused contract test;
- document the proof run;
- avoid editing it while debugging orchestration around it;
- update its digest only after a new end-to-end proof.

“Known good” means the resulting machine or service reached its validated end
state. It does not mean the fragment merely executed.

## Communication discipline

Lead with observed facts, the exact failing boundary, and the single next test.
Do not repeatedly reassure the operator that a pipeline is ready when final
validation is missing. During filming, use unambiguous cues:

- `HOLD` — candidate or diagnostic work remains.
- `RECORD NOW` — the exact deployed version has completed its proof run.

## Current Server1 lesson

For Server1, firmware, PERC, DHCP, iPXE, kernel/initrd delivery, and preseed
delivery were all observed. The unresolved boundary was Debian disk/GRUB result
through local-disk first boot. Work outside that boundary was noise until that
evidence existed.

The correction must remain narrow, be tested as a candidate, and must not be
labeled proven until Server1 boots from disk and passes the complete first-boot
receipt twice without direct repair.

### Firmware-mode regression discovered

The live SOL trace later proved Server1 was booting PXE with a Legacy override.
This followed firmware changes made while investigating the ESXi lane. The
earlier Server1 intent was UEFI, but subsequent Debian debugging incorrectly
treated the changed firmware mode as a partitioning/GRUB implementation defect.

Before changing a previously working installer, compare and record the target's
current firmware mode against the last working run. A firmware-mode change is a
hardware configuration regression and must be corrected at that boundary; do
not compensate by inventing a second partitioning recipe unless Legacy BIOS is
an explicit supported target.

## Build provenance: sync yo self

Do not build application images from a partial or stale build-server checkout.
The build server is the right place to compile and push images, but only after
the source tree has been synchronized to the intended repo state.

Before building BKC, micro-blog, or another app image:

1. record the source path, branch, commit, and dirty status;
2. synchronize the complete intended tree to the build host;
3. verify the build host sees the same commit or an explicit staged snapshot;
4. tag the image with a meaningful source/run label;
5. record the image digest in the pipeline receipt.

Partial `rsync` hotfixes are acceptable for temporary diagnosis, but they must
not become the source for a “current” application image. A partial source tree
can produce a valid container that is still the wrong truth.

## BKC cockpit muscle memory

For lab work, use the declared BKC paths before improvising:

1. Prefer the existing Docker context for swarm inspection and service changes:
   `docker --context bkc-openstack-swarm ...`.
2. Trigger BKC-visible pipeline runs through BKC's own CLI/runtime, not a
   detached shell loop that leaves no run receipt.
3. Treat the IPFire tunnel as the operator visibility path for BKC UI/API,
   especially when the public route is not the active working surface.
4. Do not hot-patch read-only BKC containers. Build, push, and roll a new image
   unless the change is explicitly diagnostic and throwaway.
5. When lab-build is unreachable, record that as a routing/inventory issue and
   use the active swarm manager only as a practical fallback, not as the new
   source of truth.

The practical mantra: context first, BKC run second, Docker service third,
manual shell last.
