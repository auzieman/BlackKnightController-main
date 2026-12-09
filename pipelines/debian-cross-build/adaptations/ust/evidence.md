# ust (2026-12-08)
Python extension module cross-built the way re2 and pygobject are (python3-re2, python3-gi in the lane repo): the
build machine's interpreter (`python3-all-dev:native`; ust: `python3-all:native`, pure-Python agent) builds,
the host `libpython3-all-dev` (Multi-Arch: same) supplies headers and libpython. Host-arch python3 cannot co-install with
the cross root's amd64 python3 (dep-wait "python3-all:powerpcspe : Depends: python3:powerpcspe"). A native QEMU build was
tried first (native-fortran-20261208-001 chain2): it needs a powerpcspe tool tail (cython3, swig, chrpath, ruby, perl XS)
the cross root does not. Board runs python3 3.13.5 powerpcspe.
