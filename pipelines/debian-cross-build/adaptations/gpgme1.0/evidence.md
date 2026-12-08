# gpgme1.0 cross-build adaptation (2026-12-08)
- t-graphics e3b44e8c (also t-apps-net, t-demo-suite, t-demo-media): gpgme1.0 dep-wait on qt6-base-dev (qgpgme Qt6
  bindings); it also build-depends qtbase5-dev and the Python bindings (python3:powerpcspe not installable). Debian's
  packaging has no no-Qt build profile.
- Blocks poppler (libgpgme-dev, libgpgmepp-dev), and through poppler-glib: atril, evince, gegl -> gimp, libreoffice.
- Evidence for the drop: Uncle Bob (Debian 8 SPE) shipped no gpgme at all and only poppler-glib (no poppler-qt).
- Change: `--enable-languages="cpp"`; drop python3-gpg, libqgpgme15t64, libqgpgmeqt6-15, libqgpgme-dev,
  libqgpgmeqt6-dev and their build-deps (qt6-base-dev, qtbase5-dev, swig, dh-python, python3 dev). Version left at
  Debian's 1.24.2-3 so libgpgme11t64 (Multi-Arch: same) stays co-installable with an amd64 copy.
- Verified: dpkg-source -x -> patch -p1 -F 0 -> dpkg-source -b.
- Debt: re-enable qgpgme once Qt5/Qt6 are ported (debian-ports powerpc builds both); Python bindings once
  python3:powerpcspe is installable for cross builds.
