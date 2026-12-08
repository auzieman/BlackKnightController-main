# fluidsynth cross-build adaptation (2026-12-06)
- t-games c30003fd / t-media-core df31387b: fluidsynth dep-wait only behind libpipewire-0.3-dev; pipewire is deep in
  missing-producer (libcamera, libffado -> dbus-c++, fftw3 -> mpi). Blocks dsda-doom, scummvm, sdl2-mixer MIDI, sox.
- Change: drop libpipewire-0.3-dev, `-Denable-pipewire=off`. ALSA, PulseAudio (the A1222's sound server), JACK
  and SDL2 drivers stay. Same class as adaptations/openal-soft.
- Debt: re-enable PipeWire once pipewire publishes.

# +tabor2: libfluidsynth-dev without the fluidsynth binary dependency (2026-12-08)
- t-games 1cf9d170: dsda-doom and scummvm dep-wait. libfluidsynth-dev Depends `fluidsynth (= ${binary:Version})`
  (upstream exports the CLI in FluidSynthTargets, so the CMake config needs /usr/bin/fluidsynth). fluidsynth is
  Multi-Arch: foreign, and sbuild's cross solver (/usr/lib/apt/solvers/sbuild-cross-resolver) drops foreign-arch
  M-A: foreign packages, so only the amd64 fluidsynth can satisfy it. That one pulls amd64 libsdl2-2.0-0, whose amd64
  libgbm1/libpulse0 are M-A: same at other versions than the SPE builds (Mesa +be6, pulse +spe2): apt falls back to
  the sdl2-compat shim, which Conflicts libsdl2-2.0-0:powerpcspe.
- +tabor1 (version bump only) made the dependency unsatisfiable instead (t-games ca8988b8; reproduced with the lane's
  sbuild command, dose3: `missing fluidsynth:powerpcspe (= ...+tabor1)`).
- Change: debian/patches/tabor-no-export-cli.patch installs the CLI without EXPORT; libfluidsynth-dev drops the
  fluidsynth dependency. Only test/cmake uses FluidSynth:: targets (nocheck). Verified: dpkg-source -x -> patch -p1
  -F 0 -> dpkg-source -b.
