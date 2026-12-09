# libunity (2026-12-08)
`python3`, `python3-gi` -> `:native`: configure uses them to install the pure-Python bindings (bindings/python); no
extension module is compiled. Same class as gexiv2. Host-arch python3 cannot co-install with the cross root's amd64 python3.

2026-12-09 (t-demo-suite c10a5711): override_dh_install re-runs a bare `./configure --prefix=/usr` (no --host) only to
regenerate bindings/python with PYTHON=python3; in a cross build that is a build-arch configure and fails on
glib-2.0 not found. Re-run through dh_auto_configure (same args as the real configure), so host/triplet pkg-config apply.
