# libsdl2-mixer cross-build adaptation (2026-12-06)
- Needed by chocolate-doom/crispy-doom (t-games, Freedoom on the A1222).
- fluidsynth is dep-wait in t-media-core b4ea7ddd (missing-producer chain behind pipewire/libffado/etc.).
- Debian builds the fluidsynth MIDI backend `-shared` (dlopen'd), so it is optional at runtime anyway.
- Change: drop libfluidsynth-dev; `--disable-music-midi-fluidsynth`; drop the fluidsynth shlibdeps-helper
  (it links libfluidsynth only to compute a Recommends). Timidity and native MIDI stay on; chocolate-doom's
  default music device is OPL emulation and needs no MIDI synth.
- Debt: re-enable fluidsynth when t-media-core publishes libfluidsynth-dev.
