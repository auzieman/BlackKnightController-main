# libgweather4 (2026-12-08)
`python3-gi` -> `python3-gi:native`: meson.build:50 `find_installation('python3', modules: ['gi'])` only locates a
python3 with gi to install the pure-Python GI override. Same class as gexiv2 (built in t-graphics cd4bf09c with this).
The host-arch python3-gi pulled python3:powerpcspe (cannot co-install with the cross root's amd64 python3).
