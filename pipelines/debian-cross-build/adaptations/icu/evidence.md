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
- `debian/patches/tabor-genccode-cross.patch`: in `configure.ac` (and the shipped `configure`, in case
  `dh_autoreconf` does not regenerate it), `GENCCODE_ASSEMBLY=` when `$cross_compiling = yes`. pkgdata then uses
  genccode's C output (byte arrays via `write8str`), which is endian-neutral. Native builds are unchanged.
- Lane `t-icu` (dictionary), triggered with `rebuild_targets=icu` because the archive's 76.1-4 counts as ready.

## Check after the build
- `icudt76_dat` header must read `00 90 da 27 00 14 00 00 01 00 02 00 43 6d 6e 44` (isBigEndian=1, "CmnD").
- On the board: `u_init` U_ZERO_ERROR and line/word break iterators open; WebKit renders text.

## Debt
- Same version (76.1-4) as the archive's broken package: the board needs a reinstall from the lane, and
  tabor-archive/tabor-cumulative still carry the broken one until republished.
- Every other ICU consumer on the board (harfbuzz-icu, libxml2?, boost-locale, Qt...) was silently running
  without ICU data too.
