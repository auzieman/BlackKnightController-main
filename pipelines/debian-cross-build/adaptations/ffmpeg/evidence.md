# ffmpeg cross-build adaptation (2026-12-05)
- t-demo-media baa5122a / t-ffmpeg cd28f748: ffmpeg dep-wait on cleancss, nasm, libopenal-dev, libplacebo-dev, libpocketsphinx-dev, librav1e-dev, librubberband-dev, libsdl2-dev, libsmbclient-dev, libvidstab-dev, libx264-dev, libzmq3-dev (all :powerpcspe).
- Debian's own bootstrap profiles `pkg.ffmpeg.stage1` + `pkg.ffmpeg.noextra` (dictionary `source_profiles`) drop placebo, pocketsphinx, rav1e, sdl2, smbclient, x264, zmq, pulse, jack, bluray, rsvg, jxl.
- This patch: `cleancss`, `node-less`, `nasm` are build tools -> `:native`; drop `librubberband-dev` / `--enable-librubberband` (rubberband -> libboost-test-dev + libfftw3-dev -> mpi-default-dev, the openmpi heavy decision).
- Kept: libopenal-dev (adaptations/openal-soft), libvidstab-dev (adaptations/libvidstab).
- Completion debt: rebuild without stage1/noextra and with rubberband once boost/fftw3 (mpi decision), libplacebo (vulkan), x264, sdl2 are published. ffplay is not built under stage1; mpv is the player.
