# piglit cross-build adaptation

## Why piglit (2026-12-04)
- The A1222 has no GL test tools (no glxinfo, glxgears, glmark2, piglit). Big-endian radeonsi bugs were found one
  at a time from browser symptoms (dril visuals be7, VGT index swap be8, threaded-context constants be9).
  piglit runs per-feature GL/GLSL tests on the board, so failures can be grouped by BE contract boundary
  (texture transfers, app UBO/SSBO decode, vertex fetch, TBO/image buffers, atomics, clears, queries) and fixed as
  families. Lane t-gltest, with mesa-demos (glxinfo/eglinfo/glxgears) and glmark2.

## Symptom
- closure-check (run dir t-native-tools c9a08c1a, --add-target mesa-demos piglit glmark2): 10 sources,
  1 missing: `piglit: binutils-powerpc-linux-gnuspe:powerpcspe (= 2.44-3+spe1)`.

## Cause
- `Build-Depends: binutils (>> 2.18)` has no arch qualifier, so the cross build resolves it for the host:
  binutils:powerpcspe -> binutils-powerpc-linux-gnuspe:powerpcspe, which isn't published (the factory provides the
  build-arch cross binutils). piglit only runs binutils at build time.

## Fix
- `debian/control`: `binutils:native (>> 2.18)`.

## Run cefd29b0 (2026-12-04): every source dep-waited
- vulkan-loader: bare `python3` build-dep installed python3.13-minimal:powerpcspe in the build root; its postinst
  died with SIGILL (exit 132). glmark2, waffle: apt `python3:powerpcspe but it is not installable` (dose said ok).
  Class fix in templates/probe.py.j2: a bare `python3` is always annotated `:native` (python3 is Multi-Arch:
  allowed, so the probe used to skip it; host extension builds use python3-dev, not python3).
- piglit planned producers numpy -> lapack -> gfortran-14-for-host (gcc-14 heavy stop) for `python3-numpy`
  (also M-A allowed). piglit only uses numpy in its build-time test generators: `python3-numpy:native` here.
