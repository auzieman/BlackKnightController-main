#!/usr/bin/env bash
set -euo pipefail
# Validate from the factory with the cluster's own kubeconfig.
dest="${BKC_OKD_DIR:-/var/lib/bkc/okd}"
export KUBECONFIG="${dest}/cluster/auth/kubeconfig"
oc="${dest}/bin/oc"
namespace="${BKC_OKD_HCO_NAMESPACE:-kubevirt-hyperconverged}"
lease="${BKC_OKD_RENDEZVOUS_IP:-10.20.0.241}"
test -s "$KUBECONFIG"
"$oc" wait --for=condition=Available clusteroperator/console --timeout=300s
host="$("$oc" get route -n openshift-console console -o jsonpath='{.spec.host}')"
[[ -n "$host" ]]
code="$(curl -k -sS -o /dev/null -w '%{http_code}' --resolve "${host}:443:${lease}" --max-time 30 "https://${host}/")"
[[ "$code" == 200 || "$code" == 302 || "$code" == 303 ]]
"$oc" -n "$namespace" wait --for=condition=Available hyperconverged.hco.kubevirt.io/kubevirt-hyperconverged --timeout=60s
"$oc" get consoleplugin kubevirt-plugin
"$oc" get console.operator.openshift.io cluster -o json | jq -e '.spec.plugins | index("kubevirt-plugin") != null' >/dev/null
jq -n --arg console "https://${host}" --arg code "$code" --arg namespace "$namespace" \
  '{provider:"okd",console:$console,http_code:$code,virtualization_namespace:$namespace,virtualization_available:true,plugin:"kubevirt-plugin"}' >"${dest}/console-verified.json"
cat "${dest}/console-verified.json"
