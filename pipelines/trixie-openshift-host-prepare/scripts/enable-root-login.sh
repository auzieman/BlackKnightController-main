#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "This script must run as root." >&2
  exit 1
fi
here="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=refuse-if-build-host.sh
. "${here}/refuse-if-build-host.sh"

password="${BKC_ROOT_PASSWORD:-changeme123}"

install -d -m 0755 /etc/ssh/sshd_config.d /var/lib/bkc
cat >/etc/ssh/sshd_config.d/99-bkc-root-login.conf <<'EOF'
PermitRootLogin yes
PasswordAuthentication yes
PubkeyAuthentication yes
EOF

sshd -t
if systemctl list-unit-files ssh.service >/dev/null 2>&1; then
  systemctl reload ssh
else
  systemctl reload sshd
fi

printf 'root:%s\n' "${password}" | chpasswd
printf 'auzieman:%s\n' "${password}" | chpasswd
passwd -u root >/dev/null || true
passwd -u auzieman >/dev/null || true
usermod -s /bin/bash root
usermod -s /bin/bash auzieman

cat >/var/lib/bkc/root-login.json <<'EOF'
{
  "permit_root_login": "yes",
  "password_authentication": "yes",
  "local_and_remote_root": "enabled",
  "sudo_user": "auzieman",
  "demo_password_reset": "root-and-auzieman"
}
EOF

echo "BKC root login enabled (SSH and local)."
