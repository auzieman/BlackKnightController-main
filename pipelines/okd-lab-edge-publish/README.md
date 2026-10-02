# Server2 OKD lab edge

`okd-lab-edge-publish` is the repeatable access lane. It is also the final stage
of the main OKD standup/finish pipeline. `baremetal-openshift-lab-status` has an
independent `edge-debug` stage on the regular worker queue.

Traffic follows:

```
browser -> sft-console / sft-oauth.lab.auzietek.com:443
        -> edge nginx 192.168.1.15 (Let's Encrypt wildcard)
        -> IPFire RED:10443 (currently 192.168.1.80, discovered each run)
        -> server2 service NIC 192.168.2.241:443
```

IPFire accepts this forward only from edge 192.168.1.15. A green alias
192.168.2.254 and narrowly scoped SNAT ensure return traffic follows IPFire.
Existing management addressing/default routes and Ollama forwarding are preserved.
The firewall hook uses `/etc/sysconfig/firewall.local`; the dedicated executable
and environment file live under `/etc/sysconfig/bkc-okd-forward.*`.

Five stages provide separate receipts: forwarding, bounded lab DNS map,
nginx configuration rollout, native OKD component routes, and verification.
The DNS stage uses the existing ns1 IONOS helper and a three-record subset of
`ops/lab-certs/lab-auzietek-map.json`. It does not change the cluster identity or
publish the internal apps wildcard. Console and OAuth use native custom
component routes, avoiding redirect rewriting. The existing edge wildcard key
is transferred privately to an `openshift-config` TLS secret; rerunning the lane
also synchronizes renewed certificates. Nginx verifies the upstream certificate.

Each run snapshots its payload and stages executable scripts and environment or
Jinja-rendered configuration. Remote artifacts and backups remain in
`/var/lib/bkc/okd-edge-runs/<run-id>`. Nginx is built from the live configuration,
tested before a Docker config swap, and retains the previous config for rollback.
Do not deploy the whole unrelated edge stack to apply this lane.

Environment parameters: `LAB_SSH_IDENTITY`, `LAB_EDGE`, `LAB_IPFIRE`, `LAB_NS1`,
`LAB_OKD_BUILD`, `BKC_EDGE_IP`, `BKC_OKD_SERVICE_IP`,
`BKC_OKD_SERVICE_GATEWAY`, `BKC_OKD_PUBLISH_PORT`. Defaults target this lab.
The IPFire RED lease is discovered each run: after a lease address change,
rerun publication to refresh nginx. A DHCP reservation is preferable long term.

Configuration references:
- https://www.ipfire.org/docs/configuration/firewall/firewall-local
- https://docs.okd.io/4.22/web_console/customizing-the-web-console.html

Use `action=verify` for read-only acceptance after publication; default
`action=publish` reapplies the complete lane. Console custom routes are
verified by admitted hostname: OKD retains the original `console` route as a
redirect and creates `console-custom` for the chosen hostname.
