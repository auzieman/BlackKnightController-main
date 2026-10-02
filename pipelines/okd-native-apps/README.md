# Native OKD: BlackKnight and rx-demo

Deploys BKC and rx-demo to server2's existing OKD cluster through primary BKC.
The original BKC at bkc.lab stays available. New endpoints are bkc-okd.lab,
rx-okd.lab and rx-api-okd.lab under auzietek.com.

## Stages and content

`prepare -> storage -> registry -> images -> bkc -> rx-demo -> routes -> expose -> topology -> verify`

The dispatcher renders Jinja payloads, stages executable scripts/configuration,
executes through the factory and records stage logs in BKC. Sources are bundled
under assets with Git commit, dirty status and SHA-256 recorded in sources.json.
BKC includes the current reviewed working-tree source; rx-demo is built from its
recorded checkout. Private runtime data and credentials are not in source bundles.

The prepare stage takes an online SQLite backup from the executing primary BKC
and copies its dictionaries, templates, pipeline files and keys to a private
runtime seed. Other dictionary JSON files are a best-effort point-in-time copy,
not a transaction across every file. Existing Redis jobs are not transferred.
The seed is copied only when the destination PVC has not been initialized.
Subsequent applies preserve that initialized source/state instead of overwriting
live edits or user data. Source cutover/synchronization is separate work.

## Storage and runtime

Explicit static `bkc-app-local` PVs use node affinity and Retain on the existing
/var/hpvolumes filesystem: registry 40GiB, BKC data/code 100GiB, BKC Redis 8GiB,
SQL Server 20GiB, RabbitMQ 8GiB, rx-demo Redis 4GiB. These are capacity reservations,
not hard per-directory filesystem quotas. This avoids the VM provisioner's
whole-filesystem capacity reporting inside quota-controlled application projects.
All volumes remain on the single server2 host; persistence is not replication.

The OKD image registry is enabled with a persistent RWO claim, one replica and
Recreate strategy. The factory trusts the ingress CA for pushes. A scoped image
publisher service account supplies short-lived push credentials. Final app
manifests use registry digests. The existing edge registry supplies the BKC base
image; it is not deleted or replaced.

BKC runs one web pod, one normal worker, one slow worker and Redis. Code and
runtime state are PVC-backed. Flask's reloader is enabled without the interactive
debugger; Python web edits can reload, while worker code needs a coordinated
worker restart. This is the explicitly requested editable lab setup. A future
Gitea checkout/hook and NFS mapper integration are not represented as installed.
BKC pods use fsGroupChangePolicy OnRootMismatch and enforce private SSH key
permissions at startup, preventing a PVC mount from widening keys to 0660.
BKC credentials and encryption material are carried privately from the source
runtime, so the existing user database is retained.

rx-demo reuses the repository's application/config/collector manifests, adapting
namespace, images, resources and security settings. SQL Server uses its own
service account with nonroot-v2 SCC and UID10001, dropping all capabilities
and adding only NET_BIND_SERVICE required by the sqlservr file capability. Other workloads use the default
restricted admission. Redis, RabbitMQ and SQL have persistent data volumes.
Telemetry goes to the currently running edge Loki/Tempo endpoints; monitoring
migration and a new Prometheus scrape target remain separate work.

## Routes and acceptance

Application routes use the existing lab wildcard TLS certificate, transferred
privately. DNS is applied through the existing lab map helper. Edge nginx uses
the already-provisioned IPFire-to-OKD ingress forwarding path. A candidate nginx
configuration is tested before Swarm rollout, with the previous config retained
and automatic rollback on update failure.

Verification checks BKC /ready, rx UI/API readiness and a synthetic prescription
approval passing through RabbitMQ, SQL processing and the projected Redis read
model. It also triggers edge-storage-status in native BKC and waits for the
native worker to complete its SSH-backed pipeline. It records both runs and PVC status. Only synthetic demo data is
created. `action=verify` skips provisioning/deployment but runs that transaction.

Receipts/build sources: factory /var/lib/bkc/okd/native-apps. Run-specific payloads
and receipts live under runs/<run-id>. Private temporary seed/TLS/auth payloads
are removed after success; persistent runtime credentials remain in the intended
PVC/Secret and private factory state. Failed run payloads remain for debugging.
This pipeline does not retire old BKC, migrate SuiteCRM/Kanboard or create a VM.

## Execution

Use `action=apply` with `start_at=prepare` for the full flow. Resume at a named
stage after correcting a failure; prepare still stages a fresh run snapshot.
`action=verify` checks the deployed apps and executes the synthetic transaction
and native worker proof. Factory image builds use host networking because its
Podman bridge DNS could not resolve NuGet; successful images are reused on resume.

Accepted 2026-09-07 at 21:59 UTC:

- [Primary BKC run](https://bkc.lab.auzietek.com/pipelines/5ede25bb-ffb4-47cc-b3ab-7d69c5f3ad00): complete, resumed at bkc.
- [Native BKC](https://bkc-okd.lab.auzietek.com/): readiness passed; existing user database retained.
- [rx-demo](https://rx-okd.lab.auzietek.com/): browser rendered and prescription bkc-okd-5ede25bb reached Approved.
- [rx API](https://rx-api-okd.lab.auzietek.com/readyz): Redis/RabbitMQ readiness passed.
- Native worker run 44678b20-11f0-41d7-8be1-7bf5078debe3 completed edge-storage-status.
- All five application PVCs Bound; four BKC and eight rx pods Ready.

Receipt: factory runs/5ede25bb-ffb4-47cc-b3ab-7d69c5f3ad00/verified.json.
Earlier failed builds and acceptance runs remain in BKC for debugging history.

## Console grouping

The topology stage sets app.kubernetes.io/part-of to blackknight or rx-demo,
adds component/manager labels and connects-to annotations. It patches workload
metadata without changing selectors or restarting pods. Accepted run:
1d05cc28-444b-45ba-af09-7b450c9ea85e, complete 2026-09-07 23:32 UTC.
