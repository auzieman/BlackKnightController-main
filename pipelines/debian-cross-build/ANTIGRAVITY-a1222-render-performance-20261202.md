# A1222 desktop rendering and performance: diagnostic notes (2026-12-02, evening)

Companion to `ANTIGRAVITY-amdgpu-radeonsi-audit-20261202.md` (driver BE audit). This file is what we observed on the
board while running MATE + Basilisk/SeaLion. Same rules apply: report-first, don't change the board without asking.

## Symptoms (user, at the board)
- Basilisk and SeaLion "crawl": slow scroll/repaint, though they paint sooner than before. SeaLion sat at 93% CPU on its quit dialog.
- Terminology (EFL) under MATE opens a window but never paints its contents (shows whatever was behind it).
- MATE itself (marco, mate-panel, mate-terminal, Plank) is usable but laggy.

## Hardware / stack facts (measured)
- CPU: NXP P1022, 2x e500v2 @ 1.2 GHz (`/proc/cpuinfo`, `nproc` = 2). Everything CPU-rasterized is slow by nature.
- GPU: Polaris11 RX 550, 4096M VRAM, BAR=256M (`amdgpu_device_resize_fb_bar: Problem resizing BAR0 (-22)`), 4010M GTT.
  DPM works: `power_dpm_force_performance_level=auto`, sclk at 697 MHz (of 214-1071), mclk 625 MHz (of 300/625/1500).
  `ppfeaturemask=0xfff7bfff`. Module option `polaris11_le_user_ib=1` (the BE user-IB contract).
- Kernel `6.12.113-tabor-e2e-023`. Mesa `25.0.7-...+be5` system-wide (libgl1-mesa-dri, libegl-mesa0, libglx-mesa0, libgbm1); libdrm-amdgpu1 2.4.124-2.
- `/dev/dri/card0` (video) + `renderD128` (render); user `tabor` is in both groups.
- No GL diagnostic tools on the board (`glxinfo`, `eglinfo`, `glxgears`, `es2gears` absent; mesa-utils not installed).

## What is actually rendering today
1. **X is CPU-only in the current session.** The session on vt2 was started (by our MATE test launcher, copied from the Nov 29
   Basilisk "bare X comparison") with `-configdir /tmp/tabor-xorg-software-control`:
   `AccelMethod none`, `ShadowFB true`, `glamor disabled`, GLX = `DRISWRAST`, "AIGLX: Screen 0 is not DRI2 capable".
   The board's real config `/etc/X11/xorg.conf.d/20-tabor-modesetting.conf` is glamor + GLX + DRI3 (enabled 2026-11-28 after the
   Mesa be5 ACO fix), but **there is no surviving Xorg log proving glamor works on the current kernel/Mesa**: only
   `/var/log/Xorg.0-smoke.log` (Nov 16) mentions glamor. LightDM (installed tonight) will start X with the real config — that is the
   first glamor desktop session since the be5 install. Capture `/var/log/Xorg.0.log` from it.
2. **The browsers don't use GL at all.** `/proc/<pid>/maps` of Basilisk/SeaLion show no libGL/libEGL/radeonsi/swrast; profiles have no
   `layers.*`/`gfx.*` overrides, so Gecko (UXP) uses basic (software) layers: content rasterized by the CPU, then pushed to X.
   **So glamor alone will help X-side compositing/blits, not the browsers' own rasterization.**
3. **Basilisk does not use MIT-SHM** (0 SysV mappings in `/proc/<pid>/maps`), while Plank, mate-terminal and the panel clock applet
   *do* share SysV segments with Xorg and render correctly. So MIT-SHM works on this big-endian X for GTK/cairo; Basilisk is
   sending every frame through the X socket (XPutImage). Check why (Gecko's nsShmImage / `MOZ_X11` shm path disabled at build
   time? a pref? a BE workaround?).
4. **No soft-float in the browsers.** Neither `/opt/basilisk/libxul.so` nor `/opt/sealion/libxul.so` imports `__adddf3`/`__muldf3`/
   `__divdf3`/`__floatsidf`/... — double math is on SPE hardware (efd*).
5. **EFL big-endian workarounds are per-session env, not global.** `/root/.xinitrc` sets `ECORE_EVAS_NO_ARGB=1 ELM_ENGINE=software_x11
   ECORE_EVAS_ENGINE=software_x11 ECORE_X_NO_SHM=1 EVAS_NO_SHM=1`. Under MATE these were absent → Terminology never paints.
   Now global for LightDM sessions via `/etc/X11/Xsession.d/45tabor-efl-bigendian`. Given (3), the EFL SHM problem is likely an
   **EFL-side byte-order bug in its SHM image path**, not an X server problem — a candidate for a real fix instead of the env.

## Questions for the driver/graphics investigation (ranked)
1. Does glamor actually run on the current stack (kernel e2e-023 + Mesa be5 + xserver +spe3)? Evidence: Xorg log from the LightDM
   session (`glamor initialized`, GLX provider = DRI2/radeonsi, not DRISWRAST), and a GL client on DRI3 (install `mesa-utils` —
   `glxinfo -B` renderer string must be radeonsi/AMD, not llvmpipe).
2. If glamor runs: XRender throughput vs ShadowFB on the same workload (e.g. `x11perf -aa10text -comppixwin -putimage500`, x11perf
   is in `x11-apps`), and whether any rendering corruption appears (BE pixel formats: ARGB8888 vs BGRA, glamor's format tables).
3. Gecko acceleration: can UXP use OpenGL layers (`layers.acceleration.force-enabled`, `gfx.xrender.enabled`) on radeonsi BE? Expect
   BE texture-upload/format bugs (same class as [[amdgpu-lacks-be-encoding]]: pixel words crossing CPU↔GPU without swizzle).
4. Basilisk/SeaLion MIT-SHM: why off; turning it on is likely a cheap CPU win independent of the GPU.
5. EFL SHM + ARGB on BE: find the byte-order bug in ecore_x/evas SHM and 32-bit visual paths so the env workarounds can go.
6. BAR resize -22 (256M BAR window on 4G VRAM): impact on glamor/radeonsi upload performance (CPU-visible VRAM limits).

## Useful board facts
- `tabor-mate-test` (glamor) / `tabor-mate-test sw` (software control) / `tabor-mate-test off`; LightDM via `systemctl start lightdm`.
- Rollbacks: `/root/mesa-be5/rollback-spe4.txt`, `/root/xorg-spe3/rollback-spe2.txt`, `/root/20-tabor-modesetting.conf.before-dri3-glx-20261128`.
- `xset`/`xrdb` are absent (x11-xserver-utils waits on a powerpcspe `cpp`); X blanking is disabled via `-s 0 -dpms` server flags.
