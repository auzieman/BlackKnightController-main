#!/usr/bin/env bash
set -euo pipefail

export KUBECONFIG="${KUBECONFIG:-/root/.kube/config}"
advertise_addr="${BKC_K8S_ADVERTISE_ADDR:-192.168.1.14}"
api_fqdn="${BKC_K8S_API_FQDN:-kube1.lab.auzietek.com}"
dashboard_node_port="${BKC_K8S_DASHBOARD_NODEPORT:-30443}"

sshd -T | awk '/^permitrootlogin / {exit $2=="yes"?0:1}'
command -v kubeadm kubelet kubectl >/dev/null
test -f /var/lib/bkc/k8s-smoke.kubeconfig
test -s /var/lib/bkc/k8s-dashboard.token
test -f /root/.kube/config
if getent passwd auzieman >/dev/null; then
  test -f /home/auzieman/.kube/config
fi

kubectl get nodes -o json | jq -e '
  any(.items[]; .metadata.name == "kube1.lab.auzietek.com")
  and all(
    .items[]
    | select(.metadata.name == "kube1.lab.auzietek.com")
    | .status.conditions[]
    | select(.type=="Ready")
    | .status=="True"
  )
' >/dev/null
if [[ "${BKC_K8S_EXPECT_WORKERS:-0}" == "1" || "${BKC_K8S_EXPECT_WORKERS:-0}" == "true" ]]; then
  kubectl get nodes -o json | jq -e '
    [.items[].metadata.name]
    | index("kube2.lab.auzietek.com")
    and index("kube3.lab.auzietek.com")
  ' >/dev/null
fi

kubectl get pod -n default bkc-busybox -o json | jq -e '
  .status.phase == "Running"
' >/dev/null

kubectl -n kubernetes-dashboard get svc kubernetes-dashboard -o json | jq -e \
  --argjson port "${dashboard_node_port}" \
  '.spec.type == "NodePort" and (.spec.ports[] | select(.nodePort == $port))' \
  >/dev/null

ip -4 addr show | grep -q "${advertise_addr}"
getent hosts kube1.lab.auzietek.com kube2.lab.auzietek.com kube3.lab.auzietek.com >/dev/null
curl -kfsS -o /dev/null -w 'dashboard=%{http_code}\n' \
  "https://${advertise_addr}:${dashboard_node_port}/" | grep -Eq 'dashboard=200|dashboard=401|dashboard=403'
if [[ -f /etc/ssl/lab.auzietek.com/fullchain.pem ]]; then
  curl -fsS -o /dev/null -w 'ui=%{http_code}\n' \
    --resolve "${api_fqdn}:443:${advertise_addr}" \
    "https://${api_fqdn}/" | grep -Eq 'ui=200|ui=401|ui=403'
fi

jq -e '.cluster_bootstrap == "single-node-smoke" and .slot == "kube1"' \
  /var/lib/bkc/k8s-smoke.json >/dev/null

echo "BKC single-node k8s smoke validation passed."
