# midori cross-build adaptation
- t-midori `e4316184`: `CMake Error ... The following required packages were not found: json-glib-1.0, libarchive` (configure).
- Midori 9.0's `CMakeLists.txt` `pkg_check_modules(DEPS_GTK REQUIRED ...)` lists gtk+-3.0, webkit2gtk (4.1 after the port patch), gcr-ui-3, libpeas-gtk-1.0, **json-glib-1.0 >= 0.12**, **libarchive**. The Build-Depends came from Debian's 7.0-2.1 packaging, which predates the last two.
- Change: Build-Depends gain `libjson-glib-dev (>= 0.12)` and `libarchive-dev`. Every other pkg_check_modules entry was already covered (gtk3 via libwebkit2gtk-4.1-dev, libpeas-gtk via libpeas-dev).
- Belongs upstream in `sources/midori` (the 0tabor1 source package) at its next revision.
