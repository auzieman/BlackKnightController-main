# librsvg 2.60.0+dfsg-1 on powerpcspe

- mate-panel needs librsvg2-dev. The desktop plan (94750ce5) blocked it: librsvg -> rust-cargo-c -> librust-cbindgen
  "no source". The cause is `cargo-c`, which is `Multi-Arch: allowed` (amd64), so an unqualified build-dep resolves
  for the host. Debian's control lists plain `cargo`, `cargo-c` and `rustc`.
- Adaptation: `cargo:native`, `cargo-c:native`, `rustc:native (>= 1.70)`. These are build-machine tools. rustc-web
  and cargo-web Provide rustc/cargo 1.96. The powerpcspe standard library comes from tabor-rust-web-spe-cross
  (proof.add_depends.librsvg).
- To be proven by a real sbuild in spot test canary-w4.

## Wave 7
- Run `b717c345`: `meson.build:122: ERROR: Program 'rst2man rst2man.py' not found`. The lane's `nodoc` profile drops `python3-docutils <!nodoc>`, but meson requires rst2man unconditionally. It's a build-host tool, so `python3-docutils:native`.
- Run `05fe598e` (canary-w7): `dpkg-checkbuilddeps: unmet build dependencies: python3-docutils:native`. python3-docutils is `Architecture: all`, so `:native` can never be satisfied. Drop `<!nodoc>` and keep it unqualified (arch-all installs fine in a cross chroot).
- Run `a2b03cbb` (canary-w10): deps resolved, then `meson.build:131: Dependency "vapigen" not found`. The amd64 `valac` ships `vapigen.pc` only in `/usr/lib/x86_64-linux-gnu/pkgconfig`, which the cross pkg-config never searches. Expose just that file via `debian/build-pc` on `PKG_CONFIG_PATH`. Its paths (`/usr/bin/vapigen`, `/usr/share/vala*`) are arch-neutral, and no amd64 library .pc leaks in.
- desktop `4f2186c3`: configure OK (exe_wrapper), then link failed: `librsvg_2.a(...rcgu.o): Relocations in generic ELF (EM: 62)`. Cargo built the Rust staticlib for x86-64. meson's `triplet` option passes `--target` to cargo/rustc. `-Dtriplet=powerpc-unknown-linux-gnuspe` on powerpcspe matches the std shipped by `tabor-rust-web-spe-cross` (`rustlib/powerpc-unknown-linux-gnuspe/`, 1.96.0+spe1, same as rustc-web 1.96).
- desktop `69bbcbd5`: Rust objects are now powerpcspe, then `error: linking with cc failed ... cc: error: unrecognized command-line option '-mspe'`. That's the `rsvg-convert` Rust binary for the target (clap), and cargo's default target linker is the build host `cc`. Export `CARGO_TARGET_POWERPC_UNKNOWN_LINUX_GNUSPE_LINKER = $(DEB_HOST_GNU_TYPE)-gcc`.
