# dsda-doom cross-build adaptation (2026-12-08)
- t-games 1cf9d170 (and every pass since 2026-12-06): dep-wait. The cross branch of debian/rules runs a full native
  (amd64) configure+build in build-native, so Build-Depends carries libsdl2-dev:native, libsdl2-mixer-dev:native,
  libgl-dev:native, libglu1-mesa-dev:native, libzip-dev:native. On amd64 those resolve through sdl2-compat
  (libsdl2-compat-dev Conflicts libsdl2-dev:powerpcspe) and M-A: same libs whose versions differ from the SPE builds.
- The native pass only exists to export one tool: prboom2/data/CMakeLists.txt `CROSS_EXPORTS rdatawad` (WAD builder,
  plain C, only WORDS_BIGENDIAN from config.h; unset on amd64 is correct, WAD output is little-endian).
- Change: build rdatawad directly with CC_FOR_BUILD and write build-native/ImportExecutables.cmake by hand; drop the
  five :native Build-Depends. Verified: dpkg-source -x -> patch -p1 -F 0 -> dpkg-source -b; rdatawad compiles on R730.
- Debt: none expected; upstream layout unchanged, so the patch only needs a refresh on a new rules file.
- 2026-12-08b: also drop the bare `fluidsynth` (CLI) Build-Depends. Nothing in debian/rules or prboom2 runs it (only
  libfluidsynth-dev is used), and sbuild-cross-resolver can only satisfy it with the amd64 fluidsynth, which pulls
  the amd64 SDL2 stack (t-games 54958ab7). See adaptations/fluidsynth/evidence.md.
