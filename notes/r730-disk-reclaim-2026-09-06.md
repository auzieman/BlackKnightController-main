# BKC issue — R730 disk reclaim (older than 2 weeks)

September 6, 2026 12:49 PDT. Operator: anything much older than two
weeks is ancient. r730-ai-01 was 98% full (39–40G free on 1.6T).

Kanboard sync pending.

## Keep

- Running: `auzix-one-nginx` (`20260830-r54`), `auzix-pre-hdd` (`20260830-r26`)
- Newest factory tags: `*unlock-r11*`
- Official bases: debian / alpine / python / nginx / busybox / Ollama
- HDD trees (`hdd-*`, `alpha-hdd`) until intake receipts exist
- `/home/auzieman/Projects` (AuziX tree, 59G) and `/srv/auzix` (26G, Aug 30)

## Prune

Lane: `pipelines/r730-disk-reclaim` — status / prune. Cutoff 14 days.

- `/var/lib/auzix-build/published/` + `publish/` ISOs (Aug 16–23, ~19G files)
- Unused Docker whose tag date and CreatedAt are both before 2026-08-24
- Dated residue dirs (archive, assemble, recovery*, iso-*, source-snapshots, …)
- `/var/lib/auzix-build/runs/*` children older than cutoff except `*hdd*`

Did not wipe the whole `runs/` tree (Aug 23 HDD image attempts stay).
Did not start another full-root `du`.

September 6, 2026 13:08 PDT — prune run `b3c5d23e` completed. Root
**447G free / 71%** (was 39G / 98%). Latest source kept:
`container-sources/20260905-alpha-unlock-r11` and
`pre-hdd-apk/20260905-alpha-unlock-r11`. Live nginx still mounts the
older `20260904-e-menu-r30-repo`. Operator: several hundred gigs is
enough; R730 stays build-tasks / build-containers. OpenShift on this
box is mechanics only (sample VM, may never run), not hosting. Stop
reclaiming.
