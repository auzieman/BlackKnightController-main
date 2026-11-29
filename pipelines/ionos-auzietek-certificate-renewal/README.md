# IONOS auzietek.com certificate renewal — 2026-10-26

User-authorized renewal of the apex and wildcard certificate on 74.208.45.165.
The signed leaf and chain were downloaded from IONOS through Opera. The
certificate expires 2027-04-24 and its public key matches the downloaded
wildcard private key. Private material is runtime-only, never in this pipeline.

The input directory on IONOS is /var/lib/bkc/ionos-auzietek-certificate-renewal/20261026,
mode 0700, containing the validated PEM chain, 0600 key, and preflight plan.
The dispatcher verifies the remote script hash before execution.

Only nginx configuration files referencing the auzietek 2025/2026 certificate
paths are changed. Existing config bytes are hashed and checked before mutation.
Dated replacement files are installed; originals and old certificate files are retained.
After nginx -t, nginx is gracefully reloaded and every affected hostname is
checked via SNI, hostname validation, system CA trust, and expected fingerprint.
Validation failure restores the saved configuration and reloads the prior setup.

The receipt and backups live alongside the runtime inputs. This deployment is
intentionally pinned to the reviewed certificate and preflight plan. Rerunning
a successful deployment requires a new dated input and reviewed configuration.

## Deployment evidence

BKC run `3c395179-ad93-4aa6-8917-5c3d33a66087` completed at
2026-10-26 15:31 UTC. nginx configuration validation, graceful reload, and
server-side verification passed. Independent workstation checks verified the
CA chain, hostname, and SHA-256 leaf fingerprint for all 16 hosts.

Fingerprint: `921db3ed25773afa9b29dec9cdbc330bd787b6eb22d5d4cf6549be9884d55487`.
Expiry: 2027-04-24 23:59:59 UTC.

The HTTP checks returned 200 or redirects on the main sites. `clu` and
`clu-api` returned HTTP 502 despite valid TLS; their upstream services need
separate investigation. `prom1` rejected HEAD with HTTP 405.

Workstation evidence: `/home/auzieman/certificate-renewal-20261026/public-verification.json`.
Remote receipt: `/var/lib/bkc/ionos-auzietek-certificate-renewal/20261026/receipt.json`.
The enabled directory contains older `.bak.` configuration copies that nginx
also loads; their matching certificate references were updated, preserving routing.
