# libayatana-appindicator cross-build adaptation
- desktop `4f2186c3`: docs build linked the gtk-doc scanner with the build host `/usr/bin/ld` against target libs (`cannot find -layatana-indicator3 ... -lgtk-3`). The rules force `-DENABLE_GTKDOC=ON`.
- gtk-doc follows `nodoc`. The arch-all `libayatana-appindicator-doc` is `Build-Profiles: <!nodoc>`, its html move is guarded, and its dh_install/dh_missing/dh_link lines are skipped under nodoc. (xvfb: build-world nocheck rule.)
- Unblocks mate-polkit.
