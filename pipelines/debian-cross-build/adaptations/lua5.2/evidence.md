# lua5.2 cross-build adaptation

- **Blocker:** `override_dh_auto_build` invokes `$(MAKE) linux` without `CC`/`CXX`, causing `libtool` to compile `.lo` objects with host `gcc` (x86_64 `EM: 62`) and fail linking with `powerpc-linux-gnu-ld`.
- **Fix:** Include `/usr/share/dpkg/buildtools.mk` and pass `CC="$(CC)" CXX="$(CXX)"` to `$(MAKE) linux`.
- **Unblocks:** `lua5.2` -> `mpv` in `t-media-core`.
