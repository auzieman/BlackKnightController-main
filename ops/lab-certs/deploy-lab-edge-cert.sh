#!/usr/bin/env bash
# Certbot deploy hook (ns1): roll a renewed *.lab.auzietek.com certificate onto lab-edge.
#
# Swarm secrets are immutable, so each renewal becomes a new pair of secrets named
# lab_auzietek_{fullchain,privkey}_<tag>. The lab-edge nginx service is switched to
# that pair (same in-container targets). Edge must then serve the new certificate.
# If it does not, the service is switched back to the previous pair.
#
# Install: deploy-to-ns1.sh copies this to /opt/bkc-lab-certs and links it into
# /etc/letsencrypt/renewal-hooks/deploy/. Manual run (re-rolls the current cert):
#   LAB_CERT_FORCE=1 RENEWED_LINEAGE=/etc/letsencrypt/live/lab.auzietek.com /opt/bkc-lab-certs/deploy-lab-edge-cert.sh
set -euo pipefail

lineage="${RENEWED_LINEAGE:-}"
edge="${LAB_EDGE_SSH:-root@192.168.1.15}"
service="${LAB_EDGE_SERVICE:-lab-edge_nginx}"
edge_ip="${LAB_EDGE_IP:-192.168.1.15}"
check_hosts="${LAB_CERT_CHECK_HOSTS:-lab.auzietek.com bkc.lab.auzietek.com grafana.lab.auzietek.com}"
log="${LAB_CERT_LOG:-/var/log/bkc-lab-cert-deploy.log}"

[ "$(basename "${lineage:-none}")" = "lab.auzietek.com" ] || exit 0   # other lineages: not ours

exec >>"$log" 2>&1
echo "== $(date -Is) deploy $lineage"

chain="$lineage/fullchain.pem" key="$lineage/privkey.pem"
want=$(openssl x509 -in "$chain" -noout -fingerprint -sha256 | cut -d= -f2)
[ "$(openssl x509 -in "$chain" -noout -pubkey | sha256sum)" = "$(openssl pkey -in "$key" -pubout | sha256sum)" ] \
  || { echo "key does not match certificate; refusing"; exit 1; }

tag=$(date -u +%Y%m%d%H%M)-$(echo "$want" | tr -d : | cut -c1-8 | tr A-F a-f)
new_chain="lab_auzietek_fullchain_$tag" new_key="lab_auzietek_privkey_$tag"

on_edge() { ssh -o BatchMode=yes "$edge" "$@"; }
cur=$(on_edge "docker service inspect $service --format '{{range .Spec.TaskTemplate.ContainerSpec.Secrets}}{{.SecretName}} {{end}}'")
old_chain=$(tr ' ' '\n' <<<"$cur" | grep '^lab_auzietek_fullchain_' || true)
old_key=$(tr ' ' '\n' <<<"$cur" | grep '^lab_auzietek_privkey_' || true)
[ -n "$old_chain" ] && [ -n "$old_key" ] || { echo "cannot find current secrets on $service"; exit 1; }

served() { echo | timeout 8 openssl s_client -connect "$edge_ip:443" -servername "$1" 2>/dev/null \
             | openssl x509 -noout -fingerprint -sha256 2>/dev/null | cut -d= -f2; }
# Edge kube nodes run host nginx (trixie-openshift-host-prepare) with the cert in
# /etc/ssl/lab.auzietek.com. Delivery is best effort per node and never rolls back edge.
# Host keys are pinned in nodes_known_hosts: refresh it only from verified node identities,
# because old VMs 118/124/120 once held the same IPs.
nodes="${LAB_CERT_NODES:-kube1.lab.auzietek.com=192.168.1.14 kube2.lab.auzietek.com=192.168.1.59 kube3.lab.auzietek.com=192.168.1.239}"
nodes_known_hosts="${LAB_CERT_NODES_KNOWN_HOSTS:-/opt/bkc-lab-certs/kube-nodes.known_hosts}"
deliver_nodes() {
  [ -s "$nodes_known_hosts" ] || { echo "nodes: no pinned host keys in $nodes_known_hosts; skipped"; return 0; }
  local entry name ip failed=0
  for entry in $nodes; do
    name=${entry%%=*} ip=${entry#*=}
    node() { ssh -o BatchMode=yes -o ConnectTimeout=8 -o UserKnownHostsFile="$nodes_known_hosts" \
                 -o StrictHostKeyChecking=yes "root@$ip" "$@"; }
    if node "d=/etc/ssl/lab.auzietek.com; install -d -m 0755 \$d && cat > \$d/fullchain.pem.new" <"$chain" \
       && node "d=/etc/ssl/lab.auzietek.com; umask 077; cat > \$d/privkey.pem.new" <"$key" \
       && node "d=/etc/ssl/lab.auzietek.com; mv \$d/fullchain.pem.new \$d/fullchain.pem && mv \$d/privkey.pem.new \$d/privkey.pem \
                && nginx -t -q && systemctl reload nginx" \
       && [ "$(echo | timeout 8 openssl s_client -connect "$ip:443" -servername "$name" 2>/dev/null \
                 | openssl x509 -noout -fingerprint -sha256 2>/dev/null | cut -d= -f2)" = "$want" ]; then
      echo "node $name serves $want"
    else
      echo "node $name: delivery or verification failed"; failed=1
    fi
  done
  return $failed
}

if [ "${LAB_CERT_FORCE:-}" != 1 ] && [ "$(served lab.auzietek.com)" = "$want" ]; then
  echo "edge already serves $want"; deliver_nodes; exit $?
fi

on_edge "docker secret create $new_chain -" <"$chain" >/dev/null
on_edge "docker secret create $new_key -" <"$key" >/dev/null

swap() {  # swap <from_chain> <from_key> <to_chain> <to_key>
  on_edge "docker service update --quiet --detach=false \
    --secret-rm $1 --secret-rm $2 \
    --secret-add source=$3,target=lab_auzietek_fullchain.pem,mode=0444 \
    --secret-add source=$4,target=lab_auzietek_privkey.pem,mode=0444 $service" >/dev/null
}
swap "$old_chain" "$old_key" "$new_chain" "$new_key"

for h in $check_hosts; do
  if [ "$(served "$h")" != "$want" ]; then
    echo "$h does not serve the new certificate; rolling back to $old_chain"
    swap "$new_chain" "$new_key" "$old_chain" "$old_key"
    exit 1
  fi
done

# Record the live tag for `docker stack deploy` (stack.yml reads LAB_TLS_TAG), then
# keep only the live and previous pairs; secrets still in use cannot be removed anyway.
on_edge "install -d -m 0755 /srv/lab-edge && echo LAB_TLS_TAG=$tag > /srv/lab-edge/tls.env"
keep="$new_chain $new_key $old_chain $old_key"
for s in $(on_edge "docker secret ls --format '{{.Name}}'" | grep -E '^lab_auzietek_(fullchain|privkey)_'); do
  case " $keep " in *" $s "*) ;; *) on_edge "docker secret rm $s" >/dev/null 2>&1 && echo "pruned $s" || true ;; esac
done
echo "edge serves $want as $tag (previous $old_chain kept for rollback)"
deliver_nodes
