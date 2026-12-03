# gvfs cross-build adaptation
- Needed at runtime by `caja` (and `mate-desktop-environment-core` through `gvfs-backends`). Found by apt install simulation on the A1222, 2026-12-02.
- Build-deps missing for powerpcspe (checked against the t-lightdm extra repo + lane repo): libgoa-1.0-dev, libgdata-dev, libmsgraph-dev (GNOME Online Accounts stack: gtk4/webkit/rest/...), libsmbclient-dev (samba: the 60-source gvfs-backends closure), plus libgcr-4-dev, libgphoto2-dev, libnfs-dev (small; built as producers).
- Change, using Debian's own patterns: powerpcspe gets i386's `-Dgoa=false -Dgoogle=false -Donedrive=false` and Hurd's `-Dsmb=false`; the matching Build-Depends get `!powerpcspe` and the install lines `[... !powerpcspe]` (dh-exec). AFC stays on (libimobiledevice is built).
- **Completion debt:** SMB backend (samba), Google/OneDrive/GOA backends (gnome-online-accounts, libgdata, msgraph).
