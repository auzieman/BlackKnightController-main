# lensfun
`debian/rules` hardcodes `-DBUILD_TESTS=ON` and `-DBUILD_DOC=ON` even under `nocheck`/`nodoc`, causing cross-build test link failures (`NOTFOUND`). Respect `nocheck` and `nodoc` in `DEB_BUILD_OPTIONS`.
