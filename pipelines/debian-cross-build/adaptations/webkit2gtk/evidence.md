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

## GCC SPE internal compiler error (desktop `69bbcbd5`)
- `ArrayPrototype.cpp:688: error: unrecognizable insn ... (ior:SI (subreg:SI (reg:V2SI)) ...)` at `WTF/SIMDHelpers.h:463`, `internal compiler error: in extract_insn` during RTL pass `vregs`.
- Why 2.52.6 built on Debian powerpc and 2.4.8 built on Debian 8 SPE: 2.4.8 had no SIMDe helpers, and plain powerpc has no 8-byte vector mode, so GCC lowers SIMDe's `uint32x2_t` to scalar. Our GCC 14 with the restored SPE backend maps 8-byte generic vectors to SPE `V2SI`, where a pattern is missing.
- An isolated reproducer (same function, WebKit's exact flags) does not ICE, so the crash needs the surrounding inlining. Patching call sites is open-ended: StringCommon.cpp:53/83/146, StringCommon.h:1135 and JSGenericTypedArrayViewPrototype.cpp:255 use the same 8-byte patterns.
- Class fix: `-mno-spe` for powerpcspe (beside Debian's own per-arch SIMDe workaround for riscv). Proven on the SPE g++: the SPE ABI tag and `-mfloat-gprs=double` stay (`efdadd`/`efdmul`, `evldd`/`evmergehi` for doubles, `Tag_GNU_Power_ABI_Vector: SPE`, `ABI_FP: hard float`), and every vector op (`evor`/`evxor`/`evmerge*`) is lowered. `make -pn` shows the flag only on powerpcspe.
- Completion debt: fix the V2SI `ior`-of-subreg pattern in the tabor GCC SPE backend, then drop this flag.

## Introspection under qemu (t-webkit `dd9b1f7f`)
- With -mno-spe, JavaScriptCore, WebCore and WebKit compiled and linked (7943/7957, no ICE). Then `FAILED: WebKit2-4.1.gir`: the g-ir-scanner dump ran the freshly built library under qemu-user and got `qemu: uncaught target signal 11 (Segmentation fault)`. WebKit's allocator reserves large virtual ranges at startup, a known weak spot for 32-bit guests under qemu-user. Debian ports ran this natively. Whether it also fails on the board is the A1222 check.
- Midori does not need WebKit's gir. It ships `core-9.0/vapi/`, and valac-0.56-vapi bundles `webkit2gtk-4.1.vapi` and `javascriptcoregtk-4.1.vapi`.
- Debian-style `nogir` support added: `-DENABLE_INTROSPECTION=OFF`, `Build-Profiles: <!nogir>` on both gir1.2 packages (control and control-common.in), and the .gir lines dropped from the -dev install lists before dh_install-arch. Enabled for webkit2gtk via `proof.source_profiles`. Checked with `make -pn` with and without nogir.
- Completion debt: gir1.2-webkit2-4.1 / gir1.2-javascriptcoregtk-4.1 (needed by Python/GJS WebKit consumers). Retry natively on the board or with a qemu fix.
