#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
printf 'Acquire::ForceIPv4 "true";\n' > /etc/apt/apt.conf.d/99-bkc-ipv4
apt-get update
apt-get install -y qemu-guest-agent docker.io curl ca-certificates zstd python3 ubuntu-drivers-common linux-headers-generic
systemctl enable --now qemu-guest-agent docker
if ! dpkg-query -W -f='${db:Status-Status}\n' 'nvidia-headless-no-dkms-*' 2>/dev/null | grep -qx installed; then
 ubuntu-drivers install --gpgpu
fi
# The headless driver does not include nvidia-smi; match its utilities branch.
utils=$(dpkg-query -W -f='${Package} ${db:Status-Status}\n' 'nvidia-headless-no-dkms-*' | awk '$2 == "installed" {sub(/^nvidia-headless-no-dkms-/, "nvidia-utils-", $1); sub(/-open$/, "", $1); print $1}')
test -n "$utils"
apt-get install -y $utils
install -d -m 0755 /srv/llm
if ! grep -q '05759edb-1825-4dda-8d6a-ff3da2ba615a' /etc/fstab; then
 echo 'UUID=05759edb-1825-4dda-8d6a-ff3da2ba615a /srv/llm ext4 defaults 0 2' >> /etc/fstab
fi
mountpoint -q /srv/llm || mount /srv/llm
test -d /srv/llm/ollama/models/manifests
id ollama >/dev/null 2>&1 || useradd --system --home-dir /usr/share/ollama --create-home --shell /usr/sbin/nologin ollama
usermod -aG video,render ollama
chown -R ollama:ollama /srv/llm/ollama
if [ ! -e /usr/share/ollama/.ollama ]; then ln -s /srv/llm/ollama /usr/share/ollama/.ollama; fi
install -d -m 0700 /var/lib/bkc-ai-setup
cd /var/lib/bkc-ai-setup
release=https://github.com/ollama/ollama/releases/download/v0.35.1
curl -4 -fL --retry 3 "$release/sha256sum.txt" -o sha256sum.txt
curl -4 -fL --retry 3 "$release/ollama-linux-amd64.tar.zst" -o ollama-linux-amd64.tar.zst
grep -E ' [*]?(\./)?ollama-linux-amd64\.tar\.zst$' sha256sum.txt > selected.sha256
test -s selected.sha256
sha256sum -c selected.sha256
tar --zstd -xf ollama-linux-amd64.tar.zst -C /usr
cat > /etc/systemd/system/ollama.service <<'EOF'
[Unit]
Description=Ollama with preserved model storage
After=network-online.target
Wants=network-online.target
RequiresMountsFor=/srv/llm
[Service]
ExecStart=/usr/bin/ollama serve
User=ollama
Group=ollama
Environment=OLLAMA_HOST=0.0.0.0:11434
Environment=OLLAMA_MODELS=/srv/llm/ollama/models
Restart=always
RestartSec=5
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now ollama
python3 - <<'PY'
import os,secrets
from pathlib import Path
p=Path('/root/openwebui-initial.env')
if not p.exists():
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:
  f.write('WEBUI_ADMIN_EMAIL=admin@lab.auzietek.com\nWEBUI_ADMIN_PASSWORD='+secrets.token_urlsafe(24)+'\nWEBUI_SECRET_KEY='+secrets.token_hex(32)+'\nENABLE_SIGNUP=False\nOLLAMA_BASE_URL=http://127.0.0.1:11434\nWEBUI_URL=https://openwebui.lab.auzietek.com\n')
PY
install -d -m 0750 /var/lib/openwebui
docker pull ghcr.io/open-webui/open-webui:v0.11.4
if ! docker inspect open-webui >/dev/null 2>&1; then
 docker run -d --name open-webui --restart unless-stopped --network host --env-file /root/openwebui-initial.env -v /var/lib/openwebui:/app/backend/data ghcr.io/open-webui/open-webui:v0.11.4
fi
touch /var/lib/bkc-ai-setup/complete
