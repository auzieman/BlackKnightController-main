# libdbusmenu 18.10.20180917~bzr492+repack1-4 cross-build adaptation

- The handoff listed `libdbusmenu -> plank, mate-polkit` as blocked on the Mesa twin skew (amd64 `libglx-mesa0 25.0.7-2+deb13u1` vs board be6).
- The same class as bamf (run `b717c345`): `valgrind-if-available`, `xauth`, and `xvfb` are test harness only. The lane builds with `nocheck`, so mark them `<!nocheck>` and the amd64 GL stack is never requested.
- This is not a Mesa decision. If libdbusmenu still pulls `libglx-mesa0:amd64` via another chain, the skew decision is still open.
- Run `05fe598e` (canary-w7): deps resolved and the build compiled, then `xvfb-run: not found` at `debian/rules:50 dotest-gtk3`. The upstream `dotest-%` ignores `nocheck`, so it's now skipped under `nocheck`.
