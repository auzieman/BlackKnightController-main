# roc-toolkit cross-build adaptation (2026-12-06)

- **Blocker:** `scons` ran without `--host=$(DEB_HOST_GNU_TYPE)`, so it invoked host `pkg-config` and failed with `error: libuv >= 1.5 not found`.
- **Fix:** Include `architecture.mk` + `buildtools.mk`, pass `--host=$(DEB_HOST_GNU_TYPE)` to SCons, and gate `--enable-tests` on `!nocheck`.
- **Unblocks:** `roc-toolkit` -> `pipewire` in `t-media-core`.
