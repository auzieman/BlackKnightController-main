# Tabor Linux (A1222+) content & release publish

Publishes two reviewed articles (`auzietek` and `retro-users` lanes), four verified A1222+ desktop screenshots under `/content-files/assets/tabor/`, and a scoped Tabor Linux release card on `auzix.auzietek.com`.

- Backs up every modified file with a before/after SHA256 manifest under `/srv/archive/backups/tabor-content-<run>`.
- Uses selective `filesystem-sync` (`sync_mode: update`) by exact title; no reset deletion or runtime restart.
- Before triggering, replace `YOUTUBE_URL_PENDING` in both draft posts with the live YouTube video URL and pack `payload.tgz`.
