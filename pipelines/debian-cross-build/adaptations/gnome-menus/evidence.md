# gnome-menus 3.36.0-3 cross-build adaptation

- Run `9c210c4b` dep-waited on `python3:powerpcspe (>= 3.1)`.
- `gnome-menus` uses Python only via `dh-python` / build tooling; qualifying `python3:any (>= 3.1)` matches Debian's cross-build idiom.
