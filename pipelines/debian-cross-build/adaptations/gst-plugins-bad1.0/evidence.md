# gst-plugins-bad1.0 cross-build adaptation
- `desktop` dep-wait: Debian's full `gst-plugins-bad1.0` enables `-Dauto_features=enabled` and requires 15+ optional third-party libraries (`libde265`, `libfluidsynth`, `libkate`, `libldacbt`, `liblrdf`, `libmjpegtools`, `libopenexr`, `opencv`, `wpe`, etc.) not built for `powerpcspe`.
- Change: Switch to `-Dauto_features=auto` with `-Dva=enabled` (Polaris11 HW UVD `vah264dec`/`vahevcdec`), `-Dfaad=enabled` (AAC), `-Dvideoparsers=enabled` (`h264parse`/`vp9parse`), `-Dhls=enabled`, `-Ddash=enabled`, `-Dintrospection=disabled`, `-Dtests=disabled`, `-Dexamples=disabled`, trim `debian/control` to core available `powerpcspe` Build-Depends and the 3 core binary packages, and glob built plugins/libs in `.install`.
- Unblocks Polaris11 hardware UVD H.264 YouTube/MSE playback in Midori / WebKitGTK.
- 2026-12-06 rebase (t-media-core df31387b): the control hunk was written against an older revision and was
  REJECTED (control.rej) against 1.26.2-3+deb13u3, so the lane planned the full Build-Depends and the target waited
  on fluidsynth/de265/kate/ldac/lrdf/openexr/spandsp/zbar. Rebased onto deb13u3: lean Build-Depends applied;
  opencv/wpe/gir binary stanzas removed (features disabled); the hard-coded per-plugin `execute_after_dh_install`
  block removed (the .install globs cover what's built); opencv dh_makeshlibs removed.
- BKC note: a rejected hunk does not fail the adaptation step (it should); check for *.rej in adapted trees.
