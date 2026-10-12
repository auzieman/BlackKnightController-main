# Companion APK feed and article publication

Consumes hash-verified public output from alpine-apps-build. The two stages:

1. Promote an immutable snapshot under /alpine/repo/apps/releases/<run>, atomically
   point apps/v3.24 at it, verify every APK/index/key SHA256 over HTTPS, then run a
   fresh Alpine client to check trusted signed indexes and package resolution.
2. Back up and update only the two homepages, one new release article, two related
   discussion articles and two approved screenshots. Each filesystem import uses
   its exact title filter with update mode; no reset deletion or runtime restart.

payload.json pins the publication bundle. The bundle stays on edge outside Git;
only public artifacts/content are sent to the public server. The existing AlpinE
base feed and signing identity are retained. Companion public-key instructions
are in AlpinEifyd/docs/companion-apks.md; no allow-untrusted bypass is used.

Repository byte-check failure restores the previous pointer. The content backup
contains a before/after hash manifest and existing file copies; new-file entries
have a null before hash. Restore those files/remove new ones and repeat the same
three selective imports for content rollback. Release snapshots remain immutable.

Accepted publication: cc54ba45-4cdb-4c97-9c05-4400a4e34984.
