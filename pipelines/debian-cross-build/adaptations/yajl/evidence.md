# yajl cross-build adaptation

- **Blocker:** `debian/rules` sets `CROSS_CONFIG := -DCMAKE_TOOLCHAIN_FILE="/etc/dpkg-cross/cmake/CMakeCross.txt"`, which does not exist in Debian 13 sbuild (`CMakeDetermineSystem.cmake:152: Could not find toolchain file`).
- **Fix:** Remove the obsolete `dpkg-cross` toolchain file override; `dh_auto_configure -Scmake` already passes `-DCMAKE_C_COMPILER=powerpc-linux-gnuspe-gcc` and all cross flags.
- **Unblocks:** `yajl` -> `raptor2` -> `liblrdf` in `t-media-core`.
