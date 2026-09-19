# Edge Gitea

Deploy using `bkc_cli.py trigger-pipeline --pipeline-id edge-gitea`. Stages render/apply,
create the account, publish through the live edge HTTPS proxy, and verify.
The manifest is Jinja-rendered from defaults.json and retained with run receipts
under /var/lib/bkc/edge-gitea/runs on the control and proxy hosts.

Uses existing gitea (96Gi) and gitea-db (16Gi) Retain PVCs. Rootless Gitea,
one replica, Recreate strategy, SQLite on the database volume. Config and keys
persist on the data volume. Backups must capture database, config/keys, Git and
package files consistently; storage persistence alone is not a backup.

Endpoint: https://lab.auzietek.com/gitea/ . Git SSH: 192.168.1.14:30222.
Admin: auzieman. Initial password: gitea namespace, gitea-bootstrap Secret,
password key. Change on first login; this pipeline never resets existing users.
Registration and Actions runners disabled. Repositories private by default.

Gitea's native Alpine registry supplies local APK distribution. Public Auzietek
HTTP publication will use exported signed APKINDEX/APK files plus the matching
public key; no private keys. Publication/export is separate from this deployment.
Upstream pull mirrors stay separate from writable development forks. GitHub
replication must use explicitly selected branches; never push --mirror/--all.

Rollback: restore the retained original nginx Swarm config and scale the Gitea
deployment to zero. Do not delete the PVCs or create a replacement database.

2026-09-19: user authorized installation. Manifest parsed locally, scripts
compiled, image tag verified against registry. Live results recorded separately.

Live acceptance: f912bae2-3efb-43a6-a4c1-8eebde9f3de0 completed all stages.
HTTPS health, authenticated Git push/fresh clone, real zlib APK upload, signed
index/public key and downloaded payload comparison passed. The non-admin bkc
account owns acceptance artifacts, with credentials in gitea-bkc Secret.
This checks the registry, not a desktop build or native APK installation.
The laptop maps lab.auzietek.com to edge locally; public DNS was not changed.
