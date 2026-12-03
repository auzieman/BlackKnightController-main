# lightdm cross-build adaptation
- Wanted on the A1222 as the display manager for MATE (user request, 2026-12-02). Not in any layer for powerpcspe.
- Debian builds `liblightdm-qt5-3-*` from `qtbase5-dev`. No Qt5 exists for powerpcspe in any layer (lane repo, ready-built, known-good, cumulative). The GTK greeter (`lightdm-gtk-greeter`) uses only `liblightdm-gobject`.
- Change: a build profile `pkg.tabor.noqt5` (set in `proof.source_profiles`) drops `qtbase5-dev` and the two Qt5 binary packages and passes `--disable-liblightdm-qt5`. Without the profile the source builds exactly as Debian's.
- **Completion debt:** remove the profile and rebuild once qtbase-opensource-src is built for powerpcspe (Qt greeters, e.g. lightdm-kde).
