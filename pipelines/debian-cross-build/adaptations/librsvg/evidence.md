# librsvg 2.60.0+dfsg-1 on powerpcspe

- mate-panel needs librsvg2-dev. The desktop plan (94750ce5) blocked it: librsvg -> rust-cargo-c -> librust-cbindgen
  "no source". The cause is `cargo-c`, which is `Multi-Arch: allowed` (amd64), so an unqualified build-dep resolves
  for the host. Debian's control lists plain `cargo`, `cargo-c` and `rustc`.
- Adaptation: `cargo:native`, `cargo-c:native`, `rustc:native (>= 1.70)`. These are build-machine tools. rustc-web
  and cargo-web Provide rustc/cargo 1.96. The powerpcspe standard library comes from tabor-rust-web-spe-cross
  (proof.add_depends.librsvg).
- To be proven by a real sbuild in spot test canary-w4.
