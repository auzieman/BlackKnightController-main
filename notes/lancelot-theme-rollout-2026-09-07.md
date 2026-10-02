# BlackKnight and Auzietek / Lancelot — all lab BKC instances

Accepted pipeline run: `4cf3019f-bec7-44ff-83ba-5fe8ebb8d95f`, `bkc-theme-refresh`, action apply / target all.

- Primary OpenStack: https://bkc.lab.auzietek.com
- Native OKD: https://bkc-okd.lab.auzietek.com
- Edge fallback: http://192.168.1.15:5000

The resource workbench now consumes the same persisted theme choice as the main shell. Theme initialization runs before styles load. Its own picker changes both component surfaces and graph edge/compound-label styling without a reload. Cross-tab changes synchronize within each origin. Stored legacy theme names retain their aliases; `auzietek-light` is labelled Auzietek · Lancelot. Light mode uses readable surface/text pairs, semantic status colors and visible focus rings; terminal/code and colored graph nodes retain compatible foregrounds.

The pipeline stages an executable host script, previews templates against each existing backend, snapshots presentation files and applies persistent UI artifacts. Swarm web services use versioned Docker configs; the native web uses its existing code PVC. Graph modules differ between deployments: each retained its original code with only the marked theme hook appended. No executor/backend replacement or worker rollout occurred.

Validation: 10 presentation files verified inside each web instance; CSS and JavaScript fetched through each actual URL matched the staged hashes. Isolated Flask rendering returned HTTP 200 for pipelines, inventory, resources, settings, jobs, integrations and login on all three backends. Chromium using primary backend-rendered HTML and the new assets found no JavaScript errors or axe color-contrast violations across those seven pages in both themes, after fixing the six layer-control labels. The resource theme picker switched successfully in both directions. This is scoped visual/contrast evidence, not a whole-site accessibility certification or a live authenticated browser session.

Private manifests, previews, original-file archives, service snapshots and receipts reside at `/var/tmp/bkc-theme/4cf3019f-bec7-44ff-83ba-5fe8ebb8d95f/` on each management host; OKD's management host is the AI factory. Container staging was removed after verification. The initial preview run `7d1e00e5-52df-41ec-9354-726f9f5e1db9` failed before mutation on an SSH ProxyCommand percent-expansion issue; the corrected apply run completed.
