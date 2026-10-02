#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "This script must run as root." >&2
  exit 1
fi
here="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=refuse-if-build-host.sh
. "${here}/refuse-if-build-host.sh"

export DEBIAN_FRONTEND=noninteractive
advertise_addr="${BKC_K8S_ADVERTISE_ADDR:-192.168.1.14}"
api_fqdn="${BKC_K8S_API_FQDN:-kube1.lab.auzietek.com}"
k8s_minor="${BKC_K8S_MINOR:-v1.32}"
pod_cidr="${BKC_K8S_POD_CIDR:-10.244.0.0/16}"
dashboard_node_port="${BKC_K8S_DASHBOARD_NODEPORT:-30443}"
tls_dir="${BKC_LAB_TLS_DIR:-/etc/ssl/lab.auzietek.com}"
install -d -m 0755 /etc/apt/keyrings /var/lib/bkc /root/.kube /etc/nginx/sites-available /etc/nginx/sites-enabled

apt-get update
apt-get install -y --no-install-recommends gnupg curl ca-certificates apt-transport-https nginx

if [[ ! -f /etc/apt/keyrings/kubernetes-apt-keyring.gpg ]]; then
  curl -fsSL "https://pkgs.k8s.io/core:/stable:/${k8s_minor}/deb/Release.key" \
    | gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg
fi
printf 'deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/%s/deb/ /\n' \
  "${k8s_minor}" >/etc/apt/sources.list.d/kubernetes.list

apt-get update
apt-get install -y --no-install-recommends kubelet kubeadm cri-tools
apt-mark hold kubelet kubeadm >/dev/null

if ! grep -q 'SystemdCgroup = true' /etc/containerd/config.toml 2>/dev/null; then
  containerd config default >/etc/containerd/config.toml
  sed -i 's/SystemdCgroup = false/SystemdCgroup = true/' /etc/containerd/config.toml
fi
if grep -q 'bin_dir = "/usr/lib/cni"' /etc/containerd/config.toml; then
  sed -i 's|bin_dir = "/usr/lib/cni"|bin_dir = "/opt/cni/bin"|' /etc/containerd/config.toml
fi
systemctl restart containerd
systemctl enable --now containerd kubelet

if ! [[ -f /etc/kubernetes/admin.conf ]]; then
  cat >/var/lib/bkc/kubeadm-init.yaml <<EOF
apiVersion: kubeadm.k8s.io/v1beta4
kind: InitConfiguration
localAPIEndpoint:
  advertiseAddress: ${advertise_addr}
nodeRegistration:
  criSocket: unix:///run/containerd/containerd.sock
  name: kube1.lab.auzietek.com
---
apiVersion: kubeadm.k8s.io/v1beta4
kind: ClusterConfiguration
kubernetesVersion: v1.32.3
controlPlaneEndpoint: ${api_fqdn}:6443
networking:
  podSubnet: ${pod_cidr}
apiServer:
  certSANs:
    - ${api_fqdn}
    - kube1.lab.auzietek.com
    - kube2.lab.auzietek.com
    - kube3.lab.auzietek.com
    - kube1
    - kube2
    - kube3
    - ${advertise_addr}
    - 192.168.1.14
    - 192.168.1.59
    - 192.168.1.239
    - 10.20.0.114
EOF
  kubeadm init --config /var/lib/bkc/kubeadm-init.yaml
fi

install -m 0600 /etc/kubernetes/admin.conf /root/.kube/config
export KUBECONFIG=/root/.kube/config
if getent passwd auzieman >/dev/null; then
  install -d -m 0700 -o auzieman -g auzieman /home/auzieman/.kube
  install -m 0600 -o auzieman -g auzieman /etc/kubernetes/admin.conf \
    /home/auzieman/.kube/config
fi
install -m 0600 /etc/kubernetes/admin.conf /var/lib/bkc/k8s-smoke.kubeconfig

# Single-node smoke: schedule workloads on the lead.
kubectl taint nodes --all node-role.kubernetes.io/control-plane- 2>/dev/null || true

if ! kubectl get ds -n kube-flannel kube-flannel-ds >/dev/null 2>&1; then
  kubectl apply -f https://github.com/flannel-io/flannel/releases/latest/download/kube-flannel.yml
fi
# Debian containerd looks in /usr/lib/cni; flannel installs to /opt/cni/bin.
install -d -m 0755 /usr/lib/cni /opt/cni/bin
if [[ -x /opt/cni/bin/flannel ]]; then
  ln -sfn /opt/cni/bin/flannel /usr/lib/cni/flannel
fi
lan_if="${BKC_KUBE_LAN_IF:-ens19}"
if ! kubectl -n kube-flannel get ds kube-flannel-ds -o yaml | grep -q -- "--iface=${lan_if}"; then
  kubectl -n kube-flannel patch ds kube-flannel-ds --type='json' \
    -p="[{\"op\":\"add\",\"path\":\"/spec/template/spec/containers/0/args/-\",\"value\":\"--iface=${lan_if}\"}]"
fi

kubectl wait --for=condition=Ready node --all --timeout=240s

if ! kubectl get ns kubernetes-dashboard >/dev/null 2>&1; then
  kubectl apply -f https://raw.githubusercontent.com/kubernetes/dashboard/v2.7.0/aio/deploy/recommended.yaml
fi
cat <<'EOF' | kubectl apply -f -
apiVersion: v1
kind: ServiceAccount
metadata:
  name: bkc-dashboard-admin
  namespace: kubernetes-dashboard
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: bkc-dashboard-admin
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: cluster-admin
subjects:
  - kind: ServiceAccount
    name: bkc-dashboard-admin
    namespace: kubernetes-dashboard
EOF
kubectl -n kubernetes-dashboard patch svc kubernetes-dashboard --type=merge \
  -p "{\"spec\":{\"type\":\"NodePort\",\"ports\":[{\"name\":\"https\",\"port\":443,\"protocol\":\"TCP\",\"targetPort\":8443,\"nodePort\":${dashboard_node_port}}]}}"
# LAN-side UI: talk to the advertised API, not ClusterIP 10.96.0.1, while keeping the in-cluster CA.
kubectl -n kubernetes-dashboard set env deploy/kubernetes-dashboard \
  KUBERNETES_SERVICE_HOST="${advertise_addr}" \
  KUBERNETES_SERVICE_PORT=6443
kubectl -n kubernetes-dashboard create token bkc-dashboard-admin --duration=8760h \
  >/var/lib/bkc/k8s-dashboard.token
chmod 0600 /var/lib/bkc/k8s-dashboard.token

if [[ -f "${tls_dir}/fullchain.pem" && -f "${tls_dir}/privkey.pem" ]]; then
  cat >/etc/nginx/sites-available/kube-dashboard <<EOF
server {
    listen 443 ssl;
    listen [::]:443 ssl;
    server_name kube1.lab.auzietek.com kube2.lab.auzietek.com kube3.lab.auzietek.com;
    ssl_certificate ${tls_dir}/fullchain.pem;
    ssl_certificate_key ${tls_dir}/privkey.pem;
    location / {
        proxy_pass https://127.0.0.1:${dashboard_node_port};
        proxy_ssl_verify off;
        proxy_set_header Host \$host;
        proxy_set_header Authorization \$http_authorization;
    }
}
EOF
  ln -sfn /etc/nginx/sites-available/kube-dashboard /etc/nginx/sites-enabled/kube-dashboard
  rm -f /etc/nginx/sites-enabled/default
  nginx -t
  systemctl enable --now nginx
  systemctl reload nginx
fi

if ! kubectl get pod -n default bkc-busybox >/dev/null 2>&1; then
  cat <<'EOF' | kubectl apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: bkc-busybox
  namespace: default
spec:
  restartPolicy: Always
  containers:
    - name: busybox
      image: busybox:1.36
      command: ["sleep", "infinity"]
EOF
fi
kubectl wait --for=condition=Ready pod/bkc-busybox -n default --timeout=180s

cat >/var/lib/bkc/k8s-smoke.json <<EOF
{
  "mode": "single-node-kubeadm",
  "slot": "kube1",
  "advertise_addr": "${advertise_addr}",
  "api_url": "https://${api_fqdn}:6443",
  "dashboard_url": "https://${api_fqdn}/",
  "kubernetes_minor": "${k8s_minor}",
  "kubeconfig": "/var/lib/bkc/k8s-smoke.kubeconfig",
  "dashboard_token": "/var/lib/bkc/k8s-dashboard.token",
  "busybox_pod": "default/bkc-busybox",
  "cluster_bootstrap": "single-node-smoke",
  "lets_encrypt": "lab.auzietek.com-wildcard",
  "eats_kube1": "slot-claimed-source-offline"
}
EOF

echo "BKC single-node k8s smoke is up on the kube1 slot."
echo "API: https://${api_fqdn}:6443"
echo "Dashboard: https://${api_fqdn}/"
echo "Kubeconfig: /root/.kube/config and /home/auzieman/.kube/config"
