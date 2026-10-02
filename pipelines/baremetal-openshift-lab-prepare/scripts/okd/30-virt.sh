#!/usr/bin/env bash
set -euo pipefail
# Factory-side OLM deployment of community HCO, using the cluster's catalog.
dest="${BKC_OKD_DIR:-/var/lib/bkc/okd}"
export KUBECONFIG="${dest}/cluster/auth/kubeconfig"
oc="${dest}/bin/oc"
namespace="${BKC_OKD_HCO_NAMESPACE:-kubevirt-hyperconverged}"
package=community-kubevirt-hyperconverged
test -s "$KUBECONFIG"
test -x "$oc"
manifest="$($oc get packagemanifest "$package" -n openshift-marketplace -o json)"
channel="${BKC_OKD_HCO_CHANNEL:-$(jq -r '.status.defaultChannel' <<<"$manifest")}"
source="$(jq -r '.status.catalogSource' <<<"$manifest")"
source_namespace="$(jq -r '.status.catalogSourceNamespace' <<<"$manifest")"
[[ -n "$channel" && "$channel" != null && "$source" != null ]]
echo "okd_hco_catalog=${source} package=${package} channel=${channel}"
cat <<EOF | "$oc" apply -f -
apiVersion: v1
kind: Namespace
metadata:
  name: ${namespace}
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: kubevirt-hyperconverged-group
  namespace: ${namespace}
spec: {}
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: hco-operatorhub
  namespace: ${namespace}
spec:
  source: ${source}
  sourceNamespace: ${source_namespace}
  name: ${package}
  channel: ${channel}
  installPlanApproval: Automatic
EOF
deadline=$((SECONDS + 1200))
while :; do
  csv="$($oc -n "$namespace" get subscription hco-operatorhub -o jsonpath='{.status.installedCSV}')"
  if [[ -n "$csv" ]] && [[ "$($oc -n "$namespace" get csv "$csv" -o jsonpath='{.status.phase}')" == Succeeded ]]; then break; fi
  (( SECONDS < deadline )) || { "$oc" -n "$namespace" get subscription,csv,installplan; exit 3; }
  sleep 15
done
cat <<EOF | "$oc" apply -f -
apiVersion: hco.kubevirt.io/v1beta1
kind: HyperConverged
metadata:
  name: kubevirt-hyperconverged
  namespace: ${namespace}
spec: {}
EOF
"$oc" -n "$namespace" wait --for=condition=Available hyperconverged.hco.kubevirt.io/kubevirt-hyperconverged --timeout=1800s
"$oc" get consoleplugin kubevirt-plugin
plugins="$($oc get console.operator.openshift.io cluster -o json | jq -c '{spec:{plugins:((.spec.plugins // []) + ["kubevirt-plugin"] | unique)}}')"
"$oc" patch console.operator.openshift.io cluster --type=merge -p "$plugins"
"$oc" -n "$namespace" get hyperconverged,kubevirt
printf 'okd_virt=available namespace=%s csv=%s plugin=kubevirt-plugin\n' "$namespace" "$csv"
