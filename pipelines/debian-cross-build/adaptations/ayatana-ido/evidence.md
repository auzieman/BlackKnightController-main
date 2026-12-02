# ayatana-ido cross-build adaptation
- desktop run `76f1e93c`: dep-wait `unsat-conflict: libglx-mesa0:powerpcspe (!= 25.0.7-2+deb13u1)`, depchain `xvfb -> libgl1 -> libglx0`. This is the bamf/libdbusmenu class.
- `xauth`, `xvfb`, and `libgtest-dev` are test-only, so they're marked `<!nocheck>`. `-DENABLE_TESTS` follows `nocheck`, and `override_dh_auto_test` (an unconditional `xvfb-run`) is skipped under `nocheck`.
- Unblocks libayatana-indicator -> libayatana-appindicator -> mate-polkit.
