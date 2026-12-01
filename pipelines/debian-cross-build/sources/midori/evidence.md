# midori 9.0-0tabor1 (source package assembled for the browser lane)

What it is, from material already in the X5000 mirror (`/srv/data3/x5000-mirror/reference/midori`):

- **Upstream**: `midori-v9.0.tar.gz` is used as `midori_9.0.orig.tar.gz` (sha256 913a7cba...).
- **Port**: `0001-webkit2gtk-4.1-libsoup3.patch` moves Midori from webkit2gtk-4.0/libsoup2 to webkit2gtk-4.1/libsoup3,
  which is what trixie ships (2.52.6). It covers CMake, the vala sources and the vapis. It applies cleanly to v9.0
  and is the delta between `v9/` and `port/` in the mirror. It does not apply to 7.0: `web/activatable.vala` is rejected.
- **Packaging**: Debian's `midori 7.0-2.1` `debian/`, with these changes:
  - its two 7.0 patches (fix-appdata-location, fix-proxy-preferences) do not apply to 9.0 and are dropped;
  - the quilt series is the port patch;
  - Build-Depends use libwebkit2gtk-4.1-dev, libjavascriptcoregtk-4.1-dev and libsoup-3.0-dev (>= 3.0);
  - a changelog entry is added.
  The full delta is in `debian-delta-from-7.0-2.1.patch`.
- **Result**: `reference/midori/tabor/midori_9.0-0tabor1.dsc`, sha1 bf04ea9613fa7d8fe9ac37275da843ff0089263f
  (debian.tar.xz sha256 d43a5d96...). `dpkg-source -b` succeeded.

Every Build-Depend after the port is in trixie: webkit2gtk-4.1 and javascriptcoregtk-4.1 2.52.6, libsoup-3.0,
gcr-3, libpeas, zeitgeist, sqlite3, libnotify and libxss. Debian's 7.0 install files may not match 9.0's layout;
the build will say so (dh_install), and the fix goes here.
