# bamf 0.5.6+repack-1.1 cross-build adaptation

- Run `9c210c4b` dep-waited on `python3-lxml:powerpcspe` (not installable).
- `bamf` uses `python3-lxml` as a build-time XSLT/XML code generator on the build host, not a target library. Qualifying `python3-lxml:native` satisfies it from amd64.
- Unblocks `bamf` -> `plank`.

## Wave 7
- Run `b717c345` (canary-w6): dep-wait `unsat-conflict: libglx-mesa0:powerpcspe (!= 25.0.7-2+deb13u1)`; depchain `xvfb -> libgl1 -> libglx0`. `xvfb` is test-only and the lane builds with `nocheck`, so `xvfb <!nocheck>` drops the amd64 Mesa pull without touching the Mesa twin skew.
- Run `05fe598e` (canary-w7): deps resolved (no Mesa skew), then `configure: error: Xvfb and dbus-run-session are needed for headless-tests`. `debian/rules` passes `--enable-headless-tests` unconditionally, so it's now only passed without `nocheck`.
