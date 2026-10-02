# BlackKnight and Auzietek / Lancelot theme rollout

Stages: **prepare → apply → verify**. Targets: primary OpenStack BKC, edge fallback BKC and native OKD BKC. `action=preview` renders the staged templates against each running backend without replacing application files; `action=verify` checks the installed files. Select one target for debugging or `all` for the normal rollout.

The shared payload includes the theme bootstrap, picker, CSS, base/macros, resource-workbench template and brand marks. Each instance retains its own existing resource-graph JavaScript; the pipeline appends only the marked theme hook. No executor or application backend files are replaced.

Prepare snapshots current presentation files privately, stages an executable host script and payload, and uses an isolated Flask test client with an existing admin identity to render seven routes. It changes no account or live authentication settings. Full preview HTML stays in the private run directory, outside pipeline logs.

Swarm deployments use immutable Docker configs, replacing only overlapping UI mounts/configs in one web-service update. Previous configs and the service snapshot are retained; an apply/verification failure rolls back that service. The native instance uses atomic file replacement on the existing code PVC. Its original files are retained in the management-host backup archive. Workers are not rolled out. Matching installations do not restart.

Verify checks all presentation-file hashes inside the running web instance, fetches CSS/JavaScript over the actual public endpoint, checks the login template and renders the seven authenticated routes. Browser contrast and theme-switch checks supplement the pipeline acceptance; they are not a claim of complete site accessibility.

Receipts, manifests, backups and previews: `/var/tmp/bkc-theme/<run-id>/` on each target's management host (OKD uses the AI factory). Container staging is removed after successful verification. Run directories containing preview HTML or service snapshots are private; do not show their contents on OBS.

The canonical source remains `static/` and `html_templates/`. Refresh matching files under this pipeline's `assets/` when changing the theme. The graph-hook asset is applied to each instance's own module, keeping unrelated graph behavior intact.
