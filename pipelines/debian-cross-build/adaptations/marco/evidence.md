# marco 1.26.2 cross-build adaptation
- desktop `76f1e93c`: `unsat-conflict: libcolord2:powerpcspe (!= 1.4.7-3)`, depchain `zenity:amd64 4.1.90 -> libgtk-4-1 -> libcolord2:amd64` vs our ready-built `1.4.7-3+spe1~bootstrap1`.
- marco only needs zenity's path at configure time (`configure.ac:422 AC_PATH_PROG(ZENITY, zenity, no)`). The runtime `Depends: zenity` stays (our GTK3 zenity 3.44). Drop the build-dep and pass `ZENITY=/usr/bin/zenity`.
