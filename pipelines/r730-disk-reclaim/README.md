# R730 — disk reclaim

r730-ai-01 was at 98% full. Anything older than **14 days** is factory
residue unless it is on the keep list.

```text
status   list ISO / unused Docker / dated-dir candidates
prune    delete those candidates
```

Keeps running containers, `*unlock-r11*` tags, official bases
(debian/alpine/python/nginx/busybox/ollama), HDD trees, `/home`, and
`/srv/auzix`.
