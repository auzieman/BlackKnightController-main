#!/bin/sh
set -eu
# Parameters are supplied by the staged pipeline configuration, including on reload.
. /etc/sysconfig/bkc-okd-forward.env
rule() {
    table=$1; chain=$2; shift 2
    if [ "$action" = start ]; then
        iptables -t "$table" -C "$chain" "$@" 2>/dev/null || iptables -t "$table" -A "$chain" "$@"
    else
        if iptables -t "$table" -C "$chain" "$@" 2>/dev/null; then iptables -t "$table" -D "$chain" "$@"; fi
    fi
}
action=${1:-start}
case "$action" in start|stop) ;; *) exit 2;; esac
if [ "$action" = start ]; then
    ip addr show dev green0 | grep -q "inet $SERVICE_GATEWAY/24 " || ip addr add "$SERVICE_GATEWAY/24" dev green0
fi
rule nat CUSTOMPREROUTING -i red0 -s "$EDGE_IP/32" -m addrtype --dst-type LOCAL -p tcp --dport "$PUBLISH_PORT" -j DNAT --to-destination "$SERVICE_IP:443"
rule filter CUSTOMFORWARD -i red0 -o green0 -s "$EDGE_IP/32" -d "$SERVICE_IP/32" -p tcp --dport 443 -m conntrack --ctstate NEW,ESTABLISHED,RELATED -j ACCEPT
rule filter CUSTOMFORWARD -i green0 -o red0 -s "$SERVICE_IP/32" -d "$EDGE_IP/32" -p tcp --sport 443 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
rule nat CUSTOMPOSTROUTING -o green0 -s "$EDGE_IP/32" -d "$SERVICE_IP/32" -p tcp --dport 443 -j SNAT --to-source "$SERVICE_GATEWAY"
# Keep the alias on stop: stopping firewall rules must not disrupt other users.
