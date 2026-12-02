# libmatekbd 1.26.1-1 cross-build adaptation

- Run `9c210c4b` (`libmatekbd_1.26.1-1+b2_powerpcspe-2026-12-02T03:54:43Z.build`) failed in `make`:
  `(  --prefix=matekbd_keyboard_drawing ./matekbd-keyboard-drawing-marshal.list --header ... )`
  `/bin/bash: line 1: --prefix=matekbd_keyboard_drawing: command not found`
- `GLIB_GENMARSHAL` resolved empty during cross-configure. Passing `GLIB_GENMARSHAL=/usr/bin/glib-genmarshal` (the build-arch tool from `libglib2.0-dev-bin`) fixes marshal generation.
- Unblocks `mate-settings-daemon`.
