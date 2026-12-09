# libixion (2026-12-08)
Python bindings cross-built as re2/pygobject: `python3:native`, `python3-dev:native, libpython3-dev` (host headers and
libpython, Multi-Arch: same). Host python3-dev pulled python3:powerpcspe, which cannot co-install with the cross root's
amd64 python3 (t-apps-net 2201c57e). liborcus (LibreOffice Calc import) Build-Depends libixion-dev.
