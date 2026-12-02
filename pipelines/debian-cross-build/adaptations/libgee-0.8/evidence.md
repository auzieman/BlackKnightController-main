# libgee-0.8 0.20.8-1 cross-build adaptation

- Run `9c210c4b` (`libgee-0.8_0.20.8-1_powerpcspe-2026-12-02T03:54:30Z.build`) failed in `configure`:
  `checking for vala bindings` -> `Package gobject-2.0 was not found in the pkg-config search path.`
- `valac` invokes plain `pkg-config` rather than `$(DEB_HOST_GNU_TYPE)-pkg-config`. Exporting `PKG_CONFIG_PATH=/usr/lib/$(DEB_HOST_MULTIARCH)/pkgconfig:/usr/share/pkgconfig` via `dpkg/architecture.mk` exposes the target `.pc` files to `valac` during cross-configure.
- Unblocks `plank`.
