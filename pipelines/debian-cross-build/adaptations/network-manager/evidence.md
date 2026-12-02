# network-manager cross-build adaptation
- desktop plan `76f1e93c`: producers `modemmanager`, `pygobject`. `python3-gi` is a build-host tool here (`export PYTHON=/usr/bin/python3` drives the meson generators), so it's `:native`.
- Watch item: `-Ddocs=true` generates settings docs by loading the freshly built libnm through GI. Under cross that needs the target library, so expect a docs-stage failure if it is not guarded.
- Needed for `libnm-dev` -> libproxy -> glib-networking -> libmateweather -> mate-panel. Also the desktop's network stack.
- desktop `4f2186c3`: as predicted, `FAILED: src/libnm-client-impl/nm-settings-docs-gir-nmcli.xml`. The docs generator loads the freshly built target libnm through GI. Upstream's `docs` option defaults to `false` and Debian forces `-Ddocs=true`, so it now follows `nodoc`. The man and gtk-doc install lines are dropped. nmcli uses its shipped settings-docs fallback. Completion debt: man pages for nmcli/NetworkManager.
