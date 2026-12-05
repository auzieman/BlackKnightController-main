# libvidstab cross-build adaptation
- `t-apps-net` failure (`libvidstab_1.1.0-2`): `fatal error: omp.h: No such file or directory` because the `powerpcspe` cross-toolchain does not ship `libgomp` / OpenMP headers.
- Change: Pass `-DUSE_OMP=OFF` to `dh_auto_configure` in `debian/rules`.
- Unblocks `ffmpeg` (`libvidstab-dev`).
