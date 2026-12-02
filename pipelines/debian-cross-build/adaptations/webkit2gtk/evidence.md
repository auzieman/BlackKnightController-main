# webkit2gtk 2.52.6-1~deb13u1 on powerpcspe

Built proof, not theory:

- **Old rules that built on SPE**: Debian 8 webkitgtk 2.4.8-1 ran stock on Uncle Bob (Debian 8 SPE), with no
  `+powerpcspe` version. Its `debian/rules` lists powerpcspe for strip-`-g` (L50), gives every non-x86/ARM arch
  `-DENABLE_JIT=0 -DENABLE_YARR_JIT=0 -DENABLE_ASSEMBLER=0` (L66, CLoop) and gives 32-bit `-Wl,--no-keep-memory` (L41).
  Source: `/srv/data3/x5000-mirror/reference/uncle-bob-src/webkitgtk-2.4.8/x/debian/rules`.
- **New rules that built on 32-bit big-endian PowerPC**: Debian ports powerpc built webkit2gtk 2.52.6-1 (GCC, not
  clang). The trixie `2.52.6-1~deb13u1` rules are the same for PowerPC; they differ only in armhf clang,
  transitional packages and i386 gamepad. Audit:
  `/srv/data3/x5000-mirror/debian-ports/src/webkit2gtk-2.52.6/AUDIT.txt`.
  - `FORCE_32BIT=ON` and `--no-keep-memory` key on 32-bit.
  - Skia defaults OFF for big-endian, so Cairo is used (OptionsGTK.cmake).
  - JIT is OFF and C_LOOP ON outside x86_64 and ARM64 (PlatformEnable.h).
  - powerpcspe is not in the clang list, so GCC is used.

Adaptation: add `powerpcspe` beside `powerpc` in the two 32-bit memory-saving lists, `-no-integrated-cpp` and
`--param ggc-min-expand=10` (#1125347). That is the old rules' powerpcspe treatment carried into the new package.

## Wave 8: pin the proven 2.52.6 baseline
- Debian ports built `webkit2gtk 2.52.6-1` for big-endian `powerpc` (`libwebkit2gtk-4.1-0 2.52.6-1` in `Packages-powerpc`). The source is mirrored at `/srv/data3/x5000-mirror/debian-ports/src/webkit2gtk-2.52.6` (AUDIT.txt: "Our recorded WebKit attempt used 2.54, not this demonstrated 2.52.6 baseline").
- 2.52.6 has no `architecture-is-little-endian` gate. Skia is OFF on big-endian (Cairo), and JIT is off on 32-bit non-ARM (C_LOOP).
- The adaptation is now against 2.52.6:
  - `powerpcspe` joins `powerpc` in both 32-bit memory-reduction blocks.
  - `ENABLE_GTK4=NO`, with the GTK4 build-deps and the 6.0 packages dropped. Midori 9.0 needs only `webkit2gtk-4.1` (GTK3), and the GTK4 build would double the compile and needs `libgtk-4` for powerpcspe.
- Sysprof and the bubblewrap sandbox follow the rules' own arch/pkg-config guards (both off for powerpcspe).
