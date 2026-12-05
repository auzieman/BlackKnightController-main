# libsdl2 cross-build adaptation
- `t-apps-net` / `base` dep-wait: `fcitx-libs-dev`, `libibus-1.0-dev`, and `libpipewire-0.3-dev` are not built for `powerpcspe`.
- The A1222 uses PulseAudio/ALSA (not PipeWire) and standard X11/evdev input (not fcitx/ibus IMEs).
- Change: Drop optional `fcitx-libs-dev`, `libibus-1.0-dev`, `libpipewire-0.3-dev` from `debian/control` and disable them in `debian/rules`.
- Verified: `libsdl2_2.32.4+dfsg-1+tabor1` built cleanly (`rc=0`) in `sbuild` on `tabor-r730-build` (2026-12-05). Unblocks FS-UAE, Yamagi Quake II, Cube 2 (Sauerbraten), and FFmpeg.
