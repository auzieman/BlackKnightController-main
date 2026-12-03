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
