# wxwidgets3.2 (2026-12-09)
t-demo-suite 8ae11d54: full build (gtk3, webview via webkit2gtk-4.1, gstreamer media) succeeded, then dh_install failed:
`usr/lib/*/wx/config/gtk3*` / `wx/include/gtk3*` missing, because configure prefixes host_alias when cross compiling
(powerpc-linux-gnuspe-gtk3-unicode-3.2) and also suffixes the library names (HOST_SUFFIX), which would change sonames
vs. Debian. Quilt patch: skip HOST_PREFIX/HOST_SUFFIX when DEB_HOST_MULTIARCH is set (dpkg-buildpackage exports it), so
names, sonames and the wx-config alternative match a native (debian-ports powerpc) build. Unblocks filezilla.
