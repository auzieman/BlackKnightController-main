# libdumb cross-build adaptation (2026-12-06)
- t-games c30003fd: libdumb dep-wait on liballegro4-dev (allegro4.4 fails: cross-tool-missing).
- dsda-doom needs only libdumb1-dev (core). The libaldmb* binaries are the Allegro binding.
- Change: build core libdumb only; drop libaldmb1t64/libaldmb1-dev and liballegro4-dev.
- Debt: restore libaldmb when allegro4.4 cross-builds (incomplete binary set: libaldmb*).
- 2026-12-06 (t-games 4540a470): rules link with bare $(CC) -> host cc made an x86 libdumb.so; dh_strip (powerpc objcopy) failed. Added DPKG_EXPORT_BUILDTOOLS=1 + include buildtools.mk (cross CC for rules and the upstream sub-make).
