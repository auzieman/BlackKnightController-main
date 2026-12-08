# gexiv2
`python3-gi` -> `python3-gi:native`. meson uses Python only to find a python3 that has the `gi` module and install
the pure-Python override `GExiv2.py` (meson.build:117-118, `gir1.2-gexiv2-0.10.install` `usr/lib/python*`). The build
machine's python3-gi does that; the host-arch python3-gi pulled `python3:powerpcspe (>= 3.13~, < 3.14)`, which can't
co-install in the sbuild root (t-graphics 2026-12-08: dep-wait on every pass). No feature dropped: the override
file is architecture-independent. Same class as pygobject (python3-all-dev:native). Unblocks gexiv2 -> gegl/gimp.
