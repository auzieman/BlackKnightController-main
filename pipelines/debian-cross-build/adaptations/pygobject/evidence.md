# pygobject
Replace `python3-all-dev` with `python3-all-dev:native, libpython3-all-dev` so cross-builds do not try to install the host-arch `python3:powerpcspe` interpreter alongside `python3:amd64`. Unblocks `pygobject` -> `gexiv2` -> `gegl` -> `gimp` and `t-games`.
