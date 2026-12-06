# chocolate-doom cross-build adaptation (2026-12-06)
- python3 / python3-pil are build tools (icon conversion in data/), not target libraries; python3-pil has no
  Multi-Arch, so a cross build-dep resolves it as python3-pil:powerpcspe and dep-waits.
- Change: `python3:native, python3-pil:native` (same class as glibmm2.4 libxml-parser-perl:native).
