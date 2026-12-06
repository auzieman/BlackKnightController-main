# fluidsynth cross-build adaptation (2026-12-06)
- t-games c30003fd / t-media-core df31387b: fluidsynth dep-wait only behind libpipewire-0.3-dev; pipewire is deep in
  missing-producer (libcamera, libffado -> dbus-c++, fftw3 -> mpi). Blocks dsda-doom, scummvm, sdl2-mixer MIDI, sox.
- Change: drop libpipewire-0.3-dev, `-Denable-pipewire=off`. ALSA, PulseAudio (the A1222's sound server), JACK
  and SDL2 drivers stay. Same class as adaptations/openal-soft.
- Debt: re-enable PipeWire once pipewire publishes.
