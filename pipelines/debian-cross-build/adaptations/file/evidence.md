# file (libmagic) cross-build adaptation

## Symptom (2026-12-04)
- First native dpkg-buildpackage in the QEMU build root (rpcsvc-proto): the package had no `Depends: libc6`.
  `dh_shlibdeps` ran and defined no `${shlibs:Depends}`: it selects ELF objects with file(1), and file said `data`.
- On the A1222 itself (file 1:5.46-5 from tabor-archive): `file /bin/ls libc.so.6 t.gz t.png` -> all `data`;
  text detection works. Only the compiled-magic (softmagic) path fails.

## Cause
- `/usr/lib/file/magic.mgc` on powerpcspe is byte-identical to amd64's (md5 adce36c2...): little-endian
  (`1c 04 1e f1` header). libmagic-mgc is Architecture: any because the database is in the compiling file(1)'s
  byte order; the cross build compiled it with the build machine's file (magic/Makefile FILE_COMPILE). Same class
  as the icu data fix (adaptations/icu).
- Proof on the board: `file -C -m Magdir` from the file_5.46 orig tarball (sha256 c9cc77c7...) with the board's
  own file gives a big-endian `f1 1e 04 1c` database, and with it ELF, gzip and PNG are identified correctly.
  libmagic itself is fine on e500.

## Fix
- `debian/control`: `Build-Depends: cross-exe-wrapper <cross>` (architecture-properties 0.2.6, depends tabor-qemu-spe);
  without it the sbuild root has no wrapper (first lane build stopped at the `test -x` guard).
- `debian/rules` `override_dh_auto_build`: when build and host byte order differ, recompile magic/magic.mgc with
  the just-built target `src/.libs/file` under the build world's `$(DEB_HOST_GNU_TYPE)-cross-exe-wrapper`
  (qemu e500v2), then fail unless that database identifies `src/.libs/file` as ELF. A missing wrapper fails
  the build (no silent little-endian database). Same-endian and native builds are unchanged.

## Proof
- t-native-tools `c9a08c1a`: the in-build check passed (`src/.libs/file: ELF 32-bit MSB pie executable, PowerPC`).
- Board (dpkg -i the lane's file, libmagic1t64, libmagic-mgc 1:5.46-5): `magic.mgc` header `f1 1e 04 1c`;
  `file /bin/ls libc.so.6 t.gz t.png` -> ELF executable, ELF shared object, gzip, PNG.
