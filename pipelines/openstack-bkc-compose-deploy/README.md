# OpenStack BKC Compose Deploy

This is the “eat our own dogfood” deployment lane for BKC.

Current known-good lab state: the primary lab BKC lives on the OpenStack Docker
Swarm as the existing `bkc-alt` stack. `bkc.lab.auzietek.com` proxies through
lab-edge to `10.20.0.232:5000`. Do not create a second stack that publishes port
5000 unless the old `bkc-alt` stack has intentionally been removed or renamed.

It intentionally mimics what a regular operator would do:

1. SSH to a Debian VM in OpenStack.
2. Scan the import/source library so stale or surprising data is visible.
3. Prepare a new target-local BKC runtime folder.
4. Optionally mount ns1’s shared pipeline library as a read-only import source.
5. Clone/update the BKC source checkout.
6. Copy a local `.env` file that is never committed to Git.
7. Render a normal Docker Compose file.
8. Run `docker compose up -d --build`.
9. Validate `/ready`.
10. Publish the edge pointer for the new controller.

The original first hop used single-VM Docker Compose on purpose. The promoted
lab path is now OpenStack Docker Swarm, with this pipeline kept as the captured
operator pattern and migration record.

## Required run inputs

- `target_host`: OpenStack VM IP or DNS name reachable from BKC/inside lab.
- `bkc_secret_key`: generated with `openssl rand -hex 32`.
- `bootstrap_admin_password`: first-login password; remove it from the target
  `.env` after the admin account exists.

## Secret boundary

The committed defaults and templates describe the shape. The actual rendered
`/srv/bkc/.env` lives only on the target VM and should not be copied back into
Git.

## Runtime and imports

The new controller gets its own native runtime under:

```text
/srv/bkc/runtime
```

Imported pipelines should arrive through a second read-only folder:

```text
/srv/bkc/imports/pipelines
```

That keeps the new controller from treating the old controller’s whole runtime
as its own database. Pipeline import/promotion can be deliberate instead of
accidental.

## Edge pointer

The promoted edge mode is:

```text
bkc.lab.auzietek.com
  -> lab-edge nginx
  -> 10.20.0.232:5000
  -> OpenStack Neutron floating/service IP
  -> bkc-alt_bkc on the OpenStack Docker Swarm
```

Default label:

```text
BlackKnightController — OpenStack Primary
```

Legacy/fallback controller:

```text
192.168.1.15:5000
```

Guardrail:

```text
Do not mistake .9/.15 edge utility services for the primary controller target.
```

`.9` is the edge/utility server going forward: IPFire, ns1, NFS, Grafana/edge
helpers, and low-power wake/control duties. OpenStack/server1 is the main
BlackKnightController home.
