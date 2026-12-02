# bamf 0.5.6+repack-1.1 cross-build adaptation

- Run `9c210c4b` dep-waited on `python3-lxml:powerpcspe` (not installable).
- `bamf` uses `python3-lxml` as a build-time XSLT/XML code generator on the build host, not a target library. Qualifying `python3-lxml:native` satisfies it from amd64.
- Unblocks `bamf` -> `plank`.
