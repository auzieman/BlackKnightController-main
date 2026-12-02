# libmatekbd 1.26.1-1 cross-build adaptation

- Run `9c210c4b` (`libmatekbd_1.26.1-1+b2_powerpcspe-2026-12-02T03:54:43Z.build`) failed in `make`:
  `(  --prefix=matekbd_keyboard_drawing ./matekbd-keyboard-drawing-marshal.list --header ... )`
  `/bin/bash: line 1: --prefix=matekbd_keyboard_drawing: command not found`
- `GLIB_GENMARSHAL` resolved empty during cross-configure. Passing `GLIB_GENMARSHAL=/usr/bin/glib-genmarshal` (the build-arch tool from `libglib2.0-dev-bin`) fixes marshal generation.
- Unblocks `mate-settings-daemon`.

## Wave 7
- Run `b717c345`: the configure-arg `GLIB_GENMARSHAL` had no effect. `libmatekbd/Makefile.am:106` hardcodes `GLIB_GENMARSHAL = $(shell pkg-config --variable=glib_genmarshal glib-2.0)`, which is empty under cross, so make ran `./matekbd-indicator-marshal.list` (Error 126) and `--prefix=...` (command not found).
- A make command-line variable overrides the Makefile assignment, so the adaptation now passes it through `override_dh_auto_build`.
