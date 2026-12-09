# libunity (2026-12-08)
`python3`, `python3-gi` -> `:native`: configure uses them to install the pure-Python bindings (bindings/python); no
extension module is compiled. Same class as gexiv2. Host-arch python3 cannot co-install with the cross root's amd64 python3.
