# tdb 1.4.12-1 cross-build adaptation

- Run `9c210c4b` (`tdb_1.4.12-1_powerpcspe-2026-12-02T03:52:09Z.build`) cross-compiled `libtdb.so.1.4.12` and `pytdb.cpython-313-powerpc-linux-gnuspe.so` cleanly, then failed in `dh_install`:
  `+ install .../debian/tmp/usr/local/lib/python3.13/dist-packages/tdb.cpython-313-powerpc-linux-gnuspe.so`
  `dh_install: warning: python3-tdb missing files: usr/lib/python3*`
- Setting `DEB_PYTHON_INSTALL_LAYOUT=deb` (Debian Python 3.12+ sysconfig convention) and relocating any `usr/local/lib/python3*` directory to `usr/lib/` lets `dh_install` package `python3-tdb`, `libtdb1`, `libtdb-dev`, and `tdb-tools` cleanly.
- Unblocks `libcanberra` -> `marco` and `mate-settings-daemon`.
