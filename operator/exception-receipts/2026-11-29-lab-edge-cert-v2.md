# Exception receipt — 2026-11-29 — roll renewed *.lab.auzietek.com cert onto lab-edge

- Approval: user, in session, 2026-11-29 ("refresh lets encrypt *.lab certs").
- Finding: ns1 certbot renews on schedule; the live cert is valid to 2026-12-30 and its key matches.
  lab-edge nginx serves immutable swarm secrets `lab_auzietek_{fullchain,privkey}_v1`
  (created about July 2026, expired 2026-10-30). Nothing promotes the renewed cert to edge.
- Action: create `lab_auzietek_{fullchain,privkey}_v2` from ns1 `/etc/letsencrypt/live/lab.auzietek.com`
  by pipe (the key is never written on the laptop), then `docker service update` lab-edge_nginx
  swapping the secrets only (same targets). Configs are untouched.
- Rollback: `docker service update --secret-rm ..._v2 --secret-add source=..._v1,target=...` (v1 retained).
- Validation: SNI on lab, bkc, grafana, portainer and openwebui shows notAfter 2026-12-30.
- Reconciliation debt: (1) a certbot deploy hook on ns1 that mints `_vN+1` and rolls edge, as a BKC lane
  (finish `lab-auzietek-dns-cert-prepare` spool stage); (2) bump stack.yml to `_v2`; (3) the repo
  `deploy/lab-edge/nginx.conf` lags the live config (live has the `/gitea` route; repo doesn't).
  Capture live → repo before any `stack deploy`, or the deploy will revert routes. (4) kube1:443 serves its own old copy.

## Follow-up (same day): gitea.lab, shortcuts page, admin cert

- kube1 host nginx (Kubernetes Dashboard, kube1.lab.auzietek.com) got the current LE cert via the guest agent.
  The old files are kept as `*.expired-20261030`.
- DNS: `gitea.lab.auzietek.com CNAME swarm1.lab.auzietek.com` created with ns1 `ionos_dns.py ensure-record`, and added to the map.
- Gitea deployment env: ROOT_URL https://gitea.lab.auzietek.com/, DOMAIN gitea.lab.auzietek.com (Recreate
  strategy, PVCs unchanged). SSH_DOMAIN stays 192.168.1.14:30222. The prior spec is kept locally (gitignored) for rollback.
- lab-edge configs lab-edge_nginx_19973242e77bfa9f and lab-edge_catalog_acdcde4aea0bc7e3 replace
  lab-edge_ollama_3665350de737eaee and lab-edge_catalog_c3ed605c008a414f (old ones kept for rollback).
