# Tabor (`powerpcspe`) Apps Loop Handoff — 2026-12-08

## 1. Current State & Branch
- **Repo:** `/home/auzieman/Projects/BlackKnightController`
- **Branch / HEAD:** `work/tabor-mate-controlled-build` @ `cdecdeb` (pushed to `gitea`, deployed to `lab-edge` BKC container)
- **A1222+ Board (`192.168.1.249`):**
  - WebKitGTK JSC LLInt + Baseline JIT (`libjavascriptcoregtk-4.1-0 2.52.6-1+tabor10`) live & verified (`google.com`, `auzietek.com`, Gitea, SunSpider 26/26, Octane 12/12).
  - **`gstreamer1.0-plugins-bad` (`1.26.2-3+deb13u3`) + `gstreamer1.0-libav` (`1.26.2-1+deb13u1`) + `ffmpeg 7.1.5`** installed (`h264parse`, `faad`, `avdec_h264` all OK).
    - **Important GPU/UVD note:** `vah264dec` (`libgstva.so`) submitted Polaris UVD packets that triggered a big-endian UVD ring hang + `amdgpu: GPU reset(1) succeeded!`. `libgstva.so` is disabled on the board (`/usr/lib/powerpc-linux-gnuspe/gstreamer-1.0/libgstva.so.disabled-be-uvd`) so Midori safely uses `avdec_h264` + `h264parse` + `faad` until big-endian UVD IB byte-swapping in Mesa `radeon_uvd.c` is addressed.
  - **Local lab hardware on workstation:** Elgato HD60 S+ HDMI capture on `/dev/video1` (`video` group, works) and Prolific PL2303 USB-serial on `/dev/ttyUSB0` (`dialout` group) null-modem'd to A1222+ `tty0`.
  - **`openarena` + `ioquake3`** installed and verified on hardware Polaris RX 550 (`radeonsi, polaris11, ACO`, OpenGL 4.6) with `cl_renderer "opengl1"` and `cg_drawFPS "1"` wired into `/home/tabor/.openarena/baseoa/q3config.cfg` and `/home/tabor/.local/share/applications/openarena.desktop`.
  - **`glmark2`** and **`glxgears`** already installed on the board.
  - **Rollback safety (DO NOT DELETE):** `/root/webkit-rollback-tabor1/` on `192.168.1.249` and `/home/owner/webkit-texmap-20261204/out/` on `tabor-r730-build`.

## 2. Major Unblockers Already Landed (`0e074b1`..`0d169e3`)
- **`gcc-native` pool (`ff072b6`):** Added co-installable `tabor-spe-libgomp1` (real `libgomp.so.1`), `tabor-spe-libgfortran5` (real `libgfortran.so.5`), and `tabor-spe-libstdc++-14-dev` (collision-free C++14 dev provider) in `/srv/data1/tabor-build/linux-live-001/work/gcc14-native-packages-20261204/003` and registered in `dictionary.json`.
- **`boost1.83` (81 `.deb`s) + `boost-defaults`:** DONE.
- **`babl`, `imath`, `openexr`, `lensfun`, `libde265`, `pygobject`, `libldac`, `roc-toolkit`, `libchamplain`, `liblangtag`, `ioquake3`, `openarena`:** ALL DONE.
- **`yquake2`:** Added to `t-games` in `0d169e3` (queued in run `/pipelines/7fb73da0-35c7-4c94-a448-bceb94728d07`).

## 3. Lane Inventory on `tabor-r730-build`
- **`t-games` (27 DONE):** `boost1.83`, `chocolate-doom`, `crispy-doom`, `dosbox`, `dotconf`, `espeak-ng`, `fluidsynth`, `fs-uae`, `hatari`, `ioquake3`, `libao`, `libdumb`, `libdumbtts`, `libmikmod`, `libsdl2-image`, `libsdl2-mixer`, `libsdl2-net`, `libxmp`, `mpeg2dec`, `openarena`, `pcaudiolib`, `raqm`, `sdl-net1.2`, `sdl-sound1.2`, `smpeg`, `sonic`, `sonivox`.
  - Active/queued: `/pipelines/7fb73da0-35c7-4c94-a448-bceb94728d07` (`yquake2`, `supertux`, `dsda-doom`, `scummvm`).
- **`t-media-core` (21 DONE):** `boost1.83`, `ffmpeg`, `fluidsynth`, `glibmm2.4`, `gst-libav1.0`, `libldac`, `liblrdf`, `libsdl2`, `libsixel`, `libvidstab`, `libxml++2.6`, `lua5.2`, `mjpegtools`, `mujs`, `openal-soft`, `qrencode`, `raptor2`, `roc-toolkit`, `sdl12-compat`, `sox`, `yajl`.
- **`t-graphics` (11 DONE):** `appstream-glib`, `babl`, `boost1.83`, `imath`, `lensfun`, `libde265`, `libmypaint`, `libraw`, `libwmf`, `openexr`, `pygobject`.
- **`t-demo-suite` (14 DONE):** `clutter-1.0`, `clutter-gtk`, `cmark`, `cogl`, `gnome-autoar`, `gnome-desktop`, `libchamplain`, `libfilezilla`, `libsdl2`, `libytnef`, `openal-soft`, `pugixml`, `qrencode`, `webkit2gtk`.
- **`t-apps-net` (21 DONE):** `box2d`, `farstream-0.2`, `geocode-glib`, `gssdp`, `gtk4`, `gupnp`, `gupnp-igd`, `hesiod`, `htop`, `libeot`, `libgnt`, `liblangtag`, `libnice`, `libnumbertext`, `librest`, `libstb`, `meanwhile`, `rasqal`, `webkit2gtk`, `zephyr`, `zxcvbn-c`.
- **`t-devtools` (3 DONE):** `boost-defaults`, `elfutils`, `source-highlight` (next: `gdb`).

## 4. Immediate High-Leverage Next Actions for Claude
1. **1-Line Win — `gst-plugins-bad1.0` (`t-media-core`):**
   - Latest log: `/srv/data1/tabor-lanes/t-media-core/builds/gst-plugins-bad1.0/gst-plugins-bad1.0_1.26.2-3+deb13u3_powerpcspe-2026-12-08T14:29:18Z.build`.
   - **Compiled 100% cleanly on `powerpcspe`!** Only failed at the end with `dh_missing: error: missing files, aborting`.
   - Fix: inspect the uninstalled files in that log and add `override_dh_missing: dh_missing --list-missing` (or install them) in `pipelines/debian-cross-build/adaptations/gst-plugins-bad1.0/debian.patch`.
   - **Unlocks immediately:**
     - **YouTube HW video (`vah264dec`) in Midori** on A1222+ (install `gstreamer1.0-plugins-bad` + `gstreamer1.0-libav` on `192.168.1.249`).
     - **`wxwidgets3.2` → `filezilla`** in `t-demo-suite`!
2. **Finish `t-graphics` → `gimp`:**
   - Now that `babl`, `imath`, `openexr`, `lensfun`, `libde265`, and `pygobject` are all DONE, check `libheif`, `gexiv2`, `poppler`, `gegl`, and `gimp` in `t-graphics` (latest run `e3b44e8c`).
   - Note: `poppler` in `closure.txt` wanted `qtbase5-dev` (optional Qt5 wrapper — easy adaptation to drop Qt5 frontend from `poppler` if needed for `gegl` + `evince`!).
3. **Install `yquake2` on A1222+ once `7fb73da0` finishes:**
   - User wants to copy their local Quake 2 `baseq2` data files over to the A1222+ and wire a clean launcher icon.
4. **User's DTP / Productivity & Benchmark Wishlist to Add:**
   - **`evince`** (PDF/document viewer — pairs well with `poppler` once Qt5 is dropped from `poppler`).
   - **`sysbench`** (CPU/memory/IO benchmark for the A1222+ hardware showcase alongside `glmark2` + OpenArena).
   - **`keepassxc`** (C++/Qt password manager — `qrencode` and `zxcvbn-c` are already built!).
   - **`libreoffice`** (`t-apps-net`), **`evolution`** & **`filezilla`** (`t-demo-suite`), **`mpv`** (`t-media-core`), **`gdb`** (`t-devtools`).
5. **Later Roadmap (User-Flagged):**
   - Midori / WebKitGTK GPU acceleration (Skia GL tile rasterization + VA-API).
   - Clean consolidated Gitea Debian/APT repo (`/api/packages/<owner>/debian`) for Trevor's image and `auzietek.com` release pages (zero lab overrides).
   - Server consolidation (retire second server / Kanboard).

## 5. BKC Deployment Checklist (Always Follow)
- Always verify every new/edited `debian.patch` with **full `dpkg-source -x` → `patch -p1 -F 0` → `dpkg-source -b`** on `tabor-r730-build` (otherwise `build-one.sh` fails to repack the `.dsc`).
- Register every new adaptation in `dictionaries/pipelines/Debian_Cross_Build/dictionary.json` under `"adaptations"` (`patch` + `evidence`).
- Deploy changed files to `lab-edge` container `blackknight_bkc.1`:
  - `dictionary.json` → `/app/dictionaries/pipelines/Debian_Cross_Build`
  - `adaptations/<pkg>` → `/app/runtime/pipelines/debian-cross-build`
- Trigger lanes via:
  ```bash
  docker exec $CID python3 /app/bkc_cli.py trigger-pipeline \
    --pipeline-id debian-cross-build \
    --ref refs/heads/work/tabor-mate-controlled-build \
    --commit <sha> --input lane=<lane>
  ```
