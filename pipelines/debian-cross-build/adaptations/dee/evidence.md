# dee cross-build adaptation
- Closure check (desktop `ae619968` + midori, needed by Midori 9.0's `libzeitgeist-2.0-dev`): python3 requested for both arches (host-tool-both-arches). python3/python3-gi run on the build host, so they are `:native`.
- Verified offline: closure 33/33 OK, 0 conflicts. Ports built libzeitgeist-2.0-0 for powerpc.
- desktop `9f47cd76`: `configure: error: Package requirements (glib-2.0 >= 2.32 ...)` at `debian/rules:30`. `override_dh_install` re-runs a bare `./configure --prefix=/usr` to install the Python bindings, which is a native configure in a cross build. It now passes `--build=$(DEB_BUILD_GNU_TYPE) --host=$(DEB_HOST_GNU_TYPE)` (architecture.mk).
