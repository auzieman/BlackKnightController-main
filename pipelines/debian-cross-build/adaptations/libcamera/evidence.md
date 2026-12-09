# libcamera (2026-12-08)
`python3-yaml` -> `python3-yaml:native`: the build runs it as a code generator (IPA/controls YAML). The host-arch C
extension pulled python3:powerpcspe, which cannot co-install with the cross root's amd64 python3 (t-media-core,
t-apps-net, t-demo-media dep-waits). python3-libcamera bindings unchanged (libpython3-dev host, pybind11).
