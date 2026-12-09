# gimp (2026-12-09)
t-graphics dep-wait root (besides libgegl-dev -> suitesparse): `libqoi-dev:powerpcspe but it is not installable`.
libqoi-dev 0+git20220615+ds-4 is Architecture: all without Multi-Arch: foreign, so apt treats it as amd64 and it can
never satisfy a host-arch build-dep. It ships only the single arch-independent header qoi.h; gimp's meson.build does
`have_qoi = cc.has_header('qoi.h')` (line 834), and /usr/include/qoi.h is visible to the cross compiler.
-> `libqoi-dev:native` (QOI support stays on).
