# modemmanager cross-build adaptation
- desktop run `76f1e93c`: dep-wait `python3-gi:powerpcspe`, which would require cross-building pygobject (a meson Python extension).
- `python3-gi` and `python3-dbus` run on the build host only (generator and test scripts), so they're `:native`. pygobject leaves the plan.
