# Antigravity task: outstanding amdgpu / radeonsi issues on the Tabor A1222 (big-endian ppc32)

## Context (read first, don't re-derive)
- Board: AmigaOne A1222 "Tabor", NXP P1022 (e500v2, **big-endian 32-bit PowerPC, SPE FPU, no classic FPU**), AMD **Polaris11 RX 550** (GFX8). Debian trixie rebuilt for `powerpcspe`.
- Board access: `ssh root@192.168.1.249` (host `tabor-pny`). Kernel `6.12.113-tabor-e2e-023`.
- Board GPU userspace: Mesa `25.0.7-2+deb13u1+spe5+bocap1+idx1+def1+be5`, xserver-xorg-core `+spe3` (modesetting, BE cursor bswap). Xorg config: `/etc/X11/xorg.conf.d/20-tabor-modesetting.conf` = glamor, GLX, DRI3. Rollbacks: `/root/mesa-be5/rollback-spe4.txt`, `/root/xorg-spe3/rollback-spe2.txt`.
- Build host: `ssh tabor-r730-build` (Debian trixie, R730). AMD SI/CIK docs (PM4 guide, register refs, with .txt) at `/home/owner/amd-docs/` — AMD-proprietary, cite sections, never commit. GFX8 packets/registers: kernel `drivers/gpu/drm/amd/include/asic_reg/gca/gfx_8_0_*`, `vid.h`, Mesa `sid.h`.
- Source trees (laptop, `~/Projects`): `tabor-spe-toolchain-derf-merge-20261123` (kernel), `tabor-spe-toolchain-mesa-spe5-20261123` (Mesa; see `docs/builds/glamor-fault-20261123`), plus prior evidence under `tabor-spe-toolchain*/docs/builds/` (`radeonsi-aco-20261109`, `mesa-le-ib-20261109`, `gpu-memory-contract-20261109`, `mesa-buffer-boundaries-20261109`, `desktop-gl-e-20261115`, `amdgpu-upstream-*-20261107`, `x86-radeon-hardware-20261106`).

## The framing (non-negotiable)
- **It's a port, not a debug.** The same card works on x86 under stock Debian, so driver *logic* is proven. Only question **how each word is represented where it crosses the CPU/GPU boundary**: byte order, 64-bit dword order, bitfield layout. Upstream only ever ran little-endian; "unchanged from upstream" means "never BE-checked", not "verified".
- **It's a class, not a bug.** amdgpu, radeonsi, ACO and the winsys systematically lack BE encode/decode. When you find one site, assume siblings exist. Organize by **GPU-visible object** (rings, IBs, writeback/fences, MQD, IH ring, GART/page tables, ATOM BIOS, ucode headers, SMU tables, UVD/VCE, Mesa mapped buffers, descriptors, vertex/index data), not by crash.
- **Encoding is default, never opt-in.** A previous hang came from the kernel expecting LE user IBs while Mesa only encoded under an env var. Every contract must be one automatic switch that every GL client (Xorg glamor, E, apps) gets without env vars.
- **No rabbit holes.** One cheap check per hypothesis. Otherwise: mechanical sweep of the next untouched link, or a board-vs-x86 diff of the same artifact.

## Task (report-only first pass)
Produce an inventory of **outstanding** BE/ppc32 issues, not fixes:
1. **Board reality check.** `dmesg`, `/var/log/Xorg.0.log`, `glxinfo -B` (on DISPLAY :0 with `XAUTHORITY=/tmp/basilisk-clean-session.xauth`), `dpkg-query -W` for mesa/xorg/libdrm. Note e.g. `amdgpu_device_resize_fb_bar: Problem resizing BAR0 (-22)`. Diff board package versions against the newest built receipts first — several past "bugs" were built fixes never installed.
2. **Kernel sweep.** `make C=2 M=drivers/gpu/drm/amd` sparse endian warnings on the e2e-023 tree (cross toolchain in the SDK on the R730); group by GPU-visible object; mark which are already handled by our patches.
3. **Mesa sweep.** For radeonsi + ACO + amdgpu winsys + libdrm_amdgpu: list every CPU store/load into GPU-visible memory without LE conversion. Suggested method: scratch-retype GPU-visible pointers to an opaque LE type and let the compiler enumerate.
4. **Contract table.** For each GPU-visible object: who writes, who reads, current encoding on our stack, status (OK / broken / unverified), evidence.
5. **Rank** by what blocks the end goal: accelerated radeonsi/ACO under X (glamor + GLX for apps like Basilisk/SeaLion) → GL conformance gaps → Enlightenment compositing on the EFL GL engine.

## Rules
- **Do not change the board** (no installs, module reloads, X restarts) without asking the user — they may be using the desktop on vt2.
- Don't start heavy jobs on the R730 while other `tabor-*` builds run (BKC debian-cross-build lanes and Codex app builds share it); check first.
- Work in a new git worktree; don't commit into the existing worktrees or push anywhere.
- Deliverable: `~/Projects/antigravity-reports/amdgpu-radeonsi-audit-20261202/REPORT.md` (+ raw sparse/grep output alongside), with every claim tied to a file:line, log line, or command output.
