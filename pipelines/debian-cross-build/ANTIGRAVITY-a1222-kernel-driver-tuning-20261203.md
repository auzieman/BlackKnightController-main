# A1222 kernel and driver tuning: investigation prompt (2026-12-03)

Companions: `ANTIGRAVITY-amdgpu-radeonsi-audit-20261202.md` (driver BE audit) and
`ANTIGRAVITY-a1222-render-performance-20261202.md` (rendering stack notes). Same rules: **report first**. Don't change
the board, the kernel config or the running X session without the user's OK. The user is often using the board.

## Why now
Midori (WebKitGTK 2.52.6) now runs on the A1222 (see `HANDOFF-2026-12-03.md`). We measured where its frames go, and
the limit is pixel movement, not WebKit layout. The goal is to rank kernel/driver/X levers that cut per-frame cost
**before** hardware GL lands, then the ones that make GPU compositing possible.

## Measurements (Midori, software path, Xvfb; harness in /tmp/bench on the board)
| window | scroll fps | frame p50 / p95 |
|---|---|---|
| 710x530 | 19-21 | 44 / 74 ms |
| 1280x720 | 9.8 | 90 / 122 ms |
| 1920x1050 | 4.8 | 199 / 227 ms |
- Frame time scales with pixel count. Per-thread CPU during a 150-frame scroll (710x530): WebKitWebProcess main
  3.5 s (layout + Skia CPU raster), midori UI main 3.0 s (GTK/cairo draws the frame), Xvfb 2.6 s. Serialized chain,
  so 2 cores are only ~half busy.
- WebKit's runtime knobs (`WEBKIT_DISABLE_COMPOSITING_MODE`, `WEBKIT_FORCE_COMPOSITING_MODE`,
  `WEBKIT_SKIA_CPU_PAINTING_THREADS=2`) made no difference. GTK reports "failed to initialize GL" on Xvfb.
- Compiler is already tuned (`-mcpu=8548 -mtune=8548`, isel, SPE double).
- These numbers are from Xvfb (no VRAM). **The real :0 session has not been measured with the same harness.** That
  is the first task below.

## Platform facts (measured 2026-12-03)
- P1022, 2x e500v2 @ 1199.88 MHz, no cpufreq. Kernel `6.12.113-tabor-e2e-023`, `PREEMPT_VOLUNTARY`, `HZ=1000`,
  `NO_HZ_IDLE`, `SCHED_DEBUG=y`, `NR_CPUS=2`.
- Memory: 8 GB RAM, `HIGHMEM=y`, `LOWMEM_SIZE=0x30000000` (768 MB lowmem), `PAGE_OFFSET=0xc0000000`,
  `PHYS_64BIT=y` (36-bit), `SWIOTLB=y`, `ARCH_DMA_DEFAULT_COHERENT=y`, `DMA_NEED_SYNC=y`. `vm.swappiness=60`.
- GPU: RX 550 Polaris11 on amdgpu (module), 4 GB VRAM, BAR 256 MB (resize -22), TTM as module,
  `DRM_FBDEV_EMULATION=y`, `DRM_FBDEV_OVERALLOC=100`. Module option `polaris11_le_user_ib=1`.
- Perf counters: `FSL_EMB_PERF_EVENT_E500=y`, `/sys/bus/event_source/devices/cpu` present, `perf_event_paranoid=2`.
  No `perf` binary on the board yet.
- Live X on :0 (MATE): `-configdir /tmp/tabor-xorg-software-control` = modesetting, `AccelMethod none`,
  `ShadowFB true`. The board's real config `/etc/X11/xorg.conf.d/20-tabor-modesetting.conf` is glamor,
  `ShadowFB false`, and is untested on the current kernel/Mesa (LightDM will use it).

## Questions to investigate (rank by expected win; cite code/docs for each answer)
1. **VRAM write path on e500.** With ShadowFB + modesetting, every damaged frame is CPU-copied into a dumb buffer in
   VRAM through the 256 MB BAR. How does `ioremap_wc` / TTM's `ttm_io_prot` / `drm_gem_*` map that on
   powerpc e500 (WIMG bits)? Is it cache-inhibited + guarded with no write gathering, and if so, what are the
   options (e.g. `_PAGE_NO_CACHE` without guarded, e500 store gathering)? Estimate MB/s for CPU->VRAM stores on
   this path vs to system RAM (propose a tiny benchmark: memcpy into an mmap'd dumb buffer vs malloc).
2. **HIGHMEM cost for pixel buffers.** X SHM segments, GTK/cairo surfaces and WebKit's shared frame buffers are
   mostly in highmem (768 MB lowmem). Where do kmap/kmap_atomic or bounce copies occur on the frame path (SHM
   attach, TTM populate, dma-buf)? Is `VMSPLIT`/`LOWMEM_SIZE` worth raising (e.g. 2G/2G split) for this workload,
   and what breaks (userspace address space for WebKit's allocator, which already reserves large VA ranges)?
3. **SWIOTLB.** With 36-bit physical RAM and Polaris's 40-bit DMA, does amdgpu ever bounce through swiotlb on this
   board (check `dmesg` for "software IO TLB", `/sys/kernel/debug/swiotlb/*` used counts during a scroll)? Any
   bounce on GTT/dma-buf paths would be catastrophic for frame copies.
4. **glamor on :0** with the current kernel + Mesa be5: does X start with glamor (Xorg.0.log), and does a Midori/
   GTK scroll get faster (same harness, real :0 at 1920x1080)? This needs the user at the board (session restart).
5. **Scheduler/preemption for an interactive 2-core box.** Does `PREEMPT` (full) or `PREEMPT_DYNAMIC` help frame
   latency here; is `SCHED_DEBUG` overhead measurable; would `CONFIG_HZ=250` vs 1000 matter on e500?
6. **perf for the board.** Plan a cross-build of `tools/perf` from the kernel tree for powerpcspe (minimal deps:
   NO_LIBTRACEEVENT etc. as needed), so we can profile WebKit/GTK/X per frame with `perf record -g` (DWARF unwind
   will need the new `-dbgsym` packages; the lane now links `--build-id`). Hypothesis to test: per-frame pixel
   format conversion (Skia N32 vs cairo ARGB32 vs X visual on big-endian) is a large share of UI/X time.
7. **Path to GPU compositing.** What is the shortest route to a working radeonsi BE GL context for GTK3/WebKit
   (EGL on X11/GLX, dmabuf renderer), given the existing BE audit? List blockers in order.

## Deliverable
A short report with: ranked levers (expected gain, risk, how to measure), exact kernel config/module options or X
options proposed, and the benchmark commands. No changes applied.

## Update 2026-12-04: X11 / glamor / radeonsi findings (read this first)
Measured on the board. The ground truth is the Elgato HD60 S+ capture on the laptop (`/dev/video0`, grab one frame with
ffmpeg). Don't trust in-X screenshots here: under broken glamor, `xwd` reads back all zeros.

### What changed on the board
- `xserver-xorg-video-amdgpu` 23.0.0 was in the archive but not installed (a normal Debian desktop pulls it in through
  `xserver-xorg-video-all`). It is installed now and X autoprobes it. The forced
  `/etc/X11/xorg.conf.d/20-tabor-modesetting.conf` (modesetting + glamor) is moved to
  `/root/xorg.conf.d.aside-20261204/`. To revert, move it back.
- `/usr/local/sbin/tabor-mate-test` (the MATE test session on vt2) now starts glamor X with `GALLIUM_THREAD=0`;
  `tabor-mate-test sw` is the software-only control (modesetting, `AccelMethod none`, ShadowFB). The previous script is
  `/root/tabor-mate-test.before-gallium-thread-20261204`.
- E (`tabor-e-session.service` + `.d/` drop-in) already set `GALLIUM_THREAD=0` and `MESA_SHADER_CACHE_DISABLE=true` in
  the X server's environment. That is the whole reason E had GL and MATE did not: the `/opt/tabor-e-gl-be5-spe9-20261125`
  Mesa and the system Mesa are byte-identical (libgallium, radeonsi_dri, EGL, GLX, gbm sha256 match).

### Matrix (Mesa 25.0.7 `+spe5…+be5`, kernel 6.12.113-tabor-e2e-023, 1920x1080)
| X driver / config | X server env | Result on HDMI (capture) |
|---|---|---|
| amdgpu DDX, autoprobed, no config | none | **black, cursor only** |
| amdgpu DDX, autoprobed | `GALLIUM_THREAD=0` | **works**: glamor radeonsi/ACO, DRI3, Present, KMS pageflip, SYNC fences, AIGLX radeonsi |
| modesetting, forced glamor config | none | **black** (xwd: all zeros; gfx ring fences advance, no faults) |
| modesetting, forced glamor config | `GALLIUM_THREAD=0` | works |
| modesetting, `AccelMethod none` + ShadowFB | none | works (software; what all Midori timings so far used) |
`MESA_SHADER_CACHE_DISABLE` is not needed: `GALLIUM_THREAD=0` alone fixes it (isolated run).

### Questions for this round (driver + X11 radio/display support), ranked
8. **Mesa threaded context on big-endian SPE (top blocker).** With `u_threaded_context` on (the default with 2 CPUs),
   glamor inside Xorg renders nothing; with `GALLIUM_THREAD=0`, it renders correctly. Find the BE/ppc32 bug:
   - batch/call serialization layout (`tc_call` headers, `tc_payload` packing);
   - 64-bit atomics on ppc32 (libatomic, `p_atomic_*` on uint64);
   - `util_queue` / futex use;
   - buffer-list/sequence numbers;
   - the `threaded_resource` busy-tracking bitmask (`BITSET` word order).
   Upstream has said radeonsi "is known not to work yet on big endian hosts" (fdo bug 99859 / mesa#1254, black screen
   with cursor under glamor). Our be5 Mesa fixed the rest; this path is the remaining gap. The fix lands in Mesa so the
   env var can go. Until then, every X server here (LightDM too) needs it.
9. **Marco frames under glamor.** With glamor working, window title bars (Marco frames) and the panel's tray icon don't
   draw. The windows are reparented and the frame geometry is right. Suspect depth-32 ARGB visuals/pixmaps on BE (glamor
   format/swizzle for a8r8g8b8 vs x8r8g8b8). This matters for E's compositor too. Marco's compositor isn't running
   (`_NET_WM_CM_S0` unowned) even with `compositing-manager=true`; check why.
10. **atombios hang on modeset.** Switching X modes logged `atombios stuck in loop for more than 20secs` (tables D58C,
    D446). It happened on 3840x2160 and on VT/teardown modesets. 1080p bring-up is clean. The HDMI sink is the Elgato
    HD60 S+, whose EDID changes with its state: "HD60 S+" 1080p/698 mm now, and earlier a 4K/1016 mm EDID (the TV's,
    passed through). Which encoder/transmitter tables are these? Is it HDMI 2.0 scrambling/TMDS >340 MHz on BE? Is
    `atom.c` byte-swapping a parameter block wrong for these tables? `amdgpu.dc=-1` (DC active on Polaris).
11. **PCI revision 0xff is genuine** (config space byte 8 = 0xff; 1002:67ff rev ff is a real RX 550 SKU). Don't
    chase it.
12. **GTK/WebKit GL.** On Xvfb, GTK reports "failed to initialize GL", so WebKit runs without accelerated compositing.
    Re-test GTK GL on the real glamor `:0` with `GALLIUM_THREAD=0`. With a GTK GL context, WebKit's
    AcceleratedBackingStore exists. That unlocks GPU compositing for Midori, and it also sidesteps the watch-page crash
    (a WebKit diagnostic build, `21c2c04`, is investigating the no-GL path).

### Upstream references
- Glamor crashes on big endian hardware: https://bugs.freedesktop.org/show_bug.cgi?id=99859 (GitLab mesa#1254)
- radeonsi ppc64 glamor backtrace: https://lists.freedesktop.org/archives/mesa-dev/2017-June/160372.html
- GFXv8/Polaris on big endian (RX 550 on POWER9, LE works / BE not): https://lists.freedesktop.org/archives/amd-gfx/2018-June/023022.html
- Debian powerpc 2025 (acceleration stack for this GPU on BE ppc64): https://lists.debian.org/debian-powerpc/2025/09/msg00140.html
