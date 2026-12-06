# boost1.83 cross-build adaptation (2026-12-06)
- t-games c30003fd / t-apps-net 813e30a6: boost1.83 dep-wait on mpi-default-dev (openmpi/mpich heavy decision) and
  python3-numpy (-> lapack/blas). boost blocks libreoffice, supertux, filezilla, rubberband (ffmpeg/mpv).
- Lean: drop the mpi, mpi-python, graph-parallel, python and numpy components and their 10 binary packages
  (and their entries in libboost1.83-all-dev); Build-Depends lose mpi-default-dev, dh-python, python3-all-dev,
  python3-numpy (python3 stays as :native for py3versions).
- Cross: Debian's rules have no cross support (`using gcc : : :` = build g++). When DEB_BUILD_GNU_TYPE !=
  DEB_HOST_GNU_TYPE the toolset uses $(DEB_HOST_GNU_TYPE)-g++; b2 is still bootstrapped for the build machine,
  so cross builds ship bcp/inspect/quickbook (host) but not b2/bjam in libboost1.83-tools-dev.
- Debt: Boost.MPI/Python/numpy and graph-parallel once openmpi/numpy decisions are made; b2/bjam for powerpcspe
  (bootstrap with the cross compiler or build natively in the QEMU root).
