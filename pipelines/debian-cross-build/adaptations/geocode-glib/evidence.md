# geocode-glib (2026-12-08)
geocode-glib-common (Architecture: all: icons/data) gets `Multi-Arch: foreign`. Without it the Multi-Arch: same
libgeocode-glib-2-0:powerpcspe cannot satisfy its `Depends: geocode-glib-common` in a cross root (arch:all without M-A
is treated as the build architecture): libgweather4 dep-wait in t-apps-net 2201c57e. Data-only package, so foreign is
correct. Rebuilt via t-apps-net sync_targets so the lane repo's arch:all copy (same version) carries the field.
libgweather4 -> evolution-data-server -> LibreOffice (libebook1.2-dev).
