# pidgin cross-build adaptation

## Symptom (2026-12-04)
- closure-check for the app set (htop, glances, pidgin, filezilla, libreoffice): `multiarch-skew pidgin:
  libxml-parser-perl:powerpcspe 2.47-2~deb13u1+spe1 vs libxml-parser-perl:amd64 2.47-2~deb13u1 via pidgin`.

## Cause
- pidgin's Build-Depends lists `libxml-parser-perl` bare (beside `intltool`). It is arch any with no Multi-Arch,
  so a cross build resolves it for the host, and the host perl module can't load in the build machine's perl.
  pidgin only uses it at build time, through intltool's XML merging (intltool itself is arch all, M-A foreign,
  and resolves its own libxml-parser-perl dependency natively).

## Fix
- `debian/control`: `libxml-parser-perl:native`.
