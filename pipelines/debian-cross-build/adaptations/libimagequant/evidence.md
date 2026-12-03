# libimagequant cross-build adaptation
- Producer for libgd2. t-mate-files `819ae4ee`: `OpenMP: error ... not supported by compiler` (configure, `--with-openmp`).
- The SPE toolchain has no libgomp: nothing in the shared SDK (`find .../tabor-spe-toolchain -name 'libgomp*' -o -name omp.h` is empty) and no libgomp1 in any known-good repo. The factory's gcc 14 runtime is libgcc-s1, libstdc++6 and libatomic1 only.
- Change: `--with-openmp` only off powerpcspe. libimagequant is single-threaded here; the board has two cores.
- **Completion debt:** rebuild with OpenMP once libgomp1 exists for powerpcspe (comes with the native gcc-14 build that `cpp` also needs).
