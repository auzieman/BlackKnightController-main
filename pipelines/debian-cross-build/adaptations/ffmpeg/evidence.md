# ffmpeg cross-build adaptation (2026-12-05)
- t-demo-media baa5122a / t-ffmpeg cd28f748: ffmpeg dep-wait on cleancss, nasm, libopenal-dev, libplacebo-dev, libpocketsphinx-dev, librav1e-dev, librubberband-dev, libsdl2-dev, libsmbclient-dev, libvidstab-dev, libx264-dev, libzmq3-dev (all :powerpcspe).
- Debian's own bootstrap profiles `pkg.ffmpeg.stage1` + `pkg.ffmpeg.noextra` (dictionary `source_profiles`) drop placebo, pocketsphinx, rav1e, sdl2, smbclient, x264, zmq, pulse, jack, bluray, rsvg, jxl.
- This patch: `nasm` (arch any build tool) -> `:native`. `cleancss`/`node-less` stay unqualified: they are `Architecture: all`, so `:native` is unsatisfiable (run 3552a328: `unmet build dependencies: node-less:native`, same class as librsvg python3-docutils); drop `librubberband-dev` / `--enable-librubberband` (rubberband -> libboost-test-dev + libfftw3-dev -> mpi-default-dev, the openmpi heavy decision).
- Kept: libopenal-dev (adaptations/openal-soft), libvidstab-dev (adaptations/libvidstab).
- Completion debt: rebuild without stage1/noextra and with rubberband once boost/fftw3 (mpi decision), libplacebo (vulkan), x264, sdl2 are published. ffplay is not built under stage1; mpv is the player.
- 2026-12-06 (t-media-core df31387b): the lane builds `--arch-all`, so `override_dh_auto_build-indep` ran `apidoc` and
  failed with `doxygen: not found` (Debian gates doxygen `<!nodoc>` but not ffmpeg-doc or the indep doc steps).
  Change: `ffmpeg-doc` gets `Build-Profiles: <!nodoc>`; build-indep and install-indep are no-ops under nodoc.
