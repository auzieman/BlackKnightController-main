# icu cross-build adaptation

## Symptom (A1222, 2026-12-03)
- Midori against the fixed webkit2gtk (`13b56aa`): the UI comes up, but `WebKitWebProcess` aborts (`SIGABRT`,
  silent) and is respawned in a loop. A blank page renders; any text (plain, bold, a `.txt` file) aborts. strace:
  the last thing before `tgkill(SIGABRT)` is opening `DejaVuSans-Bold.ttf`, i.e. text layout.
- ICU probe on the board (`dlopen libicuuc.so.76`): `u_init` -> `U_INVALID_FORMAT_ERROR`; `ubrk_open`
  (character/word/line/sentence) -> `U_MISSING_RESOURCE_ERROR`. WebKit cannot get a line break iterator.

## Cause
- `libicudata.so.76.1` (libicu76 76.1-4 from the bootstrap archive, `tabor-trixie`) at `icudt76_dat` starts
  `27 da 00 90 00 00 00 14 00 02 00 00 44 6e 6d 43` ("DnmC"). Correct big-endian data starts
  `00 90 da 27 00 14 00 00 01 00 02 00 43 6d 6e 44` ("CmnD"). Every 32-bit word is byte-reversed (the copyright
  string reads "poC " for "Cop"), and underneath the reversal the header says `isBigEndian=0`.
- `source/tools/toolutil/pkg_genc.cpp` writes each `.long` of the `-a gcc` assembly using `U_IS_BIG_ENDIAN` of
  the machine running genccode. In a cross build that is the native amd64 tool from `build-native`, so the
  big-endian assembler stores every word reversed. This happens whatever ICUDATA_CHAR is.
- The data-format half is already right in our lanes: `cross/config.site` sets `ac_cv_c_bigendian=yes`, so
  `AC_C_BIGENDIAN` gives `ICUDATA_CHAR=b` and `data/Makefile` runs `icupkg -tb`. The bootstrap build evidently
  lacked that answer (its data is `l`).

## Change
- First try (`aababc0`, run `b5851506`): `GENCCODE_ASSEMBLY=` for cross builds. pkgdata then falls to
  `writeObjectCode`, which refuses: `genccode: currently only same-endianness ELF formats are supported`. The
  byte-array C path needs `pkgdata -w`, which is not plumbed through ICU's data Makefile. Dropped.
- Fix: `debian/patches/tabor-genccode-cross.patch` patches `writeAssemblyCode` in
  `source/tools/toolutil/pkg_genc.cpp`. ICU data starts with its own byte order (`UDataInfo.isBigEndian` after
  the `0xda27` magic), and the packaged .dat is already in the target's order (`icupkg -tb`). When that order
  differs from the running machine's, each 32-bit word is swapped before `write32` prints it. Files without
  the magic, and same-endian builds, are unchanged.
- Checked before the lane run on the R730: native ICU tools with the patch, `icupkg -tb icudt76l.dat`, then
  `genccode -a gcc` gives `.long 0x90DA27,0x140000,0x01000200,0x436D6E44,...`. Assembled with
  `powerpc-linux-gnu-as`, `.rodata` reads `0090da27 00140000 01000200 436d6e44 ... 20436f70 79726967`
  (" Copyrig"), i.e. correct big-endian ICU common data.
- Second lane run (`8b95a84`, run `1d306b48`) built, but the library was still swapped (`27 da 00 90`). The
  offline check had fed genccode a .dat from icupkg. In the real build, pkgdata repacks the items into its own
  container via `writePackageDatFile(..., U_IS_BIG_ENDIAN ? 'b' : 'l')`, i.e. the RUNNING machine's type. That
  gave a little-endian header/TOC (`90 00 da 27`, isBigEndian=0) around big-endian items, so genccode correctly
  did not swap. The bootstrap archive's library is exactly that container, word-swapped.
- Fix, part 2 (same quilt patch): pkgdata takes the package type from ICU's data name `icudt<NN><b|l|e>`
  (strict match, so `uconvmsg` and other packages are unaffected). Reproduced the exact cross pkgdata command
  with the patched native tools: container `00 90 da 27 00 14 00 00 01 00 02 00 43 6d 6e 44`, assembled
  `.rodata` identical, and all 4136 TOC entries resolve to items with a big-endian header (including
  `icudt76b/brkitr/line.brk`).
- Lane `t-icu` (dictionary), triggered with `rebuild_targets=icu` because the archive's 76.1-4 counts as ready.

## Check after the build
- `icudt76_dat` header must read `00 90 da 27 00 14 00 00 01 00 02 00 43 6d 6e 44` (isBigEndian=1, "CmnD").
- On the board: `u_init` U_ZERO_ERROR and line/word break iterators open; WebKit renders text.

## Debt
- Same version (76.1-4) as the archive's broken package: the board needs a reinstall from the lane, and
  tabor-archive/tabor-cumulative still carry the broken one until republished.
- Every other ICU consumer on the board (harfbuzz-icu, libxml2?, boost-locale, Qt...) was silently running
  without ICU data too.
