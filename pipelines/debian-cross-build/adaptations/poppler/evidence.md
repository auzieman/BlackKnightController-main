# poppler cross-build adaptation (2026-12-08)
- t-graphics e3b44e8c (also t-apps-net, t-demo-media): poppler dep-wait on qtbase5-dev (and libgpgme-dev,
  libgpgmepp-dev: see adaptations/gpgme1.0). poppler-glib blocks atril, evince, gegl -> gimp and LibreOffice's PDF
  import.
- Evidence: Uncle Bob (Debian 8 SPE) shipped libpoppler46 + libpoppler-glib8 only, no poppler-qt. Qt6 is already
  off for powerpcspe (qt6-base-dev and libpoppler-qt6-* are arch-restricted in Debian's control).
- Change: `-DENABLE_QT5=OFF`, drop qtbase5-dev and libpoppler-qt5-1t64/libpoppler-qt5-dev. glib, cpp, utils stay.
- Verified: dpkg-source -x -> patch -p1 -F 0 -> dpkg-source -b.
- Debt: re-enable the Qt5 frontend once qtbase-opensource-src is ported (Uncle Bob shipped Qt5; ports builds it).
- 2026-12-08b (t-graphics d84e846a): everything compiled; glib/reference (gtk-doc) failed: gtkdoc.py's pkg-config
  call does not work cross. debian/rules enables gtk-doc iff libpoppler-glib-doc is in dh_listpackages, and that
  arch-all package ignored the nodoc profile the lanes pass. Change: `Build-Profiles: <!nodoc>` on
  libpoppler-glib-doc (Debian's arch-all copy still serves it), so gtk-doc is off.
