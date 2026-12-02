# jpeg-xl 0.11.2-0.1~deb13u3 cross-build adaptation

- webkit2gtk needs `libjxl-dev`. jpeg-xl needs `libopenexr-dev`, which pulls openexr -> imath -> `libboost-python-dev` (boost-defaults). That chain is beyond the planner's depth limit (canary-w8 `bf88362b`).
- Debian's own `debian/rules` already builds with `ENABLE_OPENEXR=OFF` when the vendor derives from Ubuntu, using the same install lists. So this configuration is supported by the packaging, not invented here.
- OpenEXR only affects the EXR input path of the extras/devtools. libjxl (what WebKit links) is unchanged.
- Completion debt: ports built openexr/imath for powerpc. Re-enable once boost (python) is built in a base pass.
