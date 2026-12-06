# libldac cross-build adaptation

- **Blocker:** `dh $@ --buildsystem=soong` (`mini-soong`) invoked host `cc` (x86_64) instead of `powerpc-linux-gnuspe-gcc`, causing `dh_strip` (`powerpc-linux-gnuspe-objcopy`) to fail with `Unable to recognise the format of the input file`.
- **Fix:** Include `/usr/share/dpkg/buildtools.mk` and export `CC` and `CXX`.
- **Unblocks:** `libldac` -> `pipewire` in `t-media-core`.
