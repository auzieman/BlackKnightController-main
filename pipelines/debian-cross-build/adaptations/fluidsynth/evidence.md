# fluidsynth cross-build adaptation (2026-12-06)
- t-games c30003fd / t-media-core df31387b: fluidsynth dep-wait only behind libpipewire-0.3-dev; pipewire is deep in
  missing-producer (libcamera, libffado -> dbus-c++, fftw3 -> mpi). Blocks dsda-doom, scummvm, sdl2-mixer MIDI, sox.
- Change: drop libpipewire-0.3-dev, `-Denable-pipewire=off`. ALSA, PulseAudio (the A1222's sound server), JACK
  and SDL2 drivers stay. Same class as adaptations/openal-soft.
- Debt: re-enable PipeWire once pipewire publishes.

# +tabor1 local version (2026-12-08)
- t-games 1cf9d170: dsda-doom and scummvm dep-wait. libfluidsynth-dev:powerpcspe Depends `fluidsynth (= 2.4.4+dfsg-1+deb13u3)`;
  fluidsynth is Multi-Arch: foreign and trixie amd64 ships the identical version, so apt picked the amd64 binary. Its
  amd64 libsdl2-2.0-0 needs amd64 libgbm1/libpulse0, which are M-A: same with different versions than the SPE builds
  (Mesa +be6, pulse +spe2), so apt fell back to the sdl2-compat shim, which Conflicts libsdl2-2.0-0:powerpcspe.
- Change: debian/changelog `+tabor1` so only the SPE fluidsynth satisfies the `=` dependency. Same pattern as
  adaptations/mate-desktop. Rebuilt via t-games sync_targets.
