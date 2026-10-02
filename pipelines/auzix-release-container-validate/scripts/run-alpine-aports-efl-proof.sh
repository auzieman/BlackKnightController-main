#!/usr/bin/env bash
set -euo pipefail

run_id="${AUZIX_CONTAINER_RUN_ID:-efl-aports-$(date -u +%Y%m%dT%H%M%SZ)}"
base="${AUZIX_APORTS_EFL_WORKDIR:-/var/lib/auzix-build/alpine-aports-e}"
container="${AUZIX_APORTS_EFL_CONTAINER:-auzix-alpine-aports-e-shell}"
log_dir="$base/logs"
log="$log_dir/efl-abuild-keep.log"
receipt_dir="/var/lib/auzix-build/receipts"
receipt="$receipt_dir/aports-efl-${run_id}.receipt"

log_msg() { printf '[auzix-aports-efl] %s\n' "$*"; }
fail() { log_msg "FAIL: $*" >&2; exit 1; }

[[ "$(hostname -s)" == "lab-ai-worker" || "$(hostname -s)" == "r730-ai-01" ]] || fail "must run on R730"
command -v docker >/dev/null || fail "docker missing"
mkdir -p "$base" "$log_dir" "$base/packages/testing/x86_64" "$base/packages/main/x86_64" "$base/distfiles" "$receipt_dir"

if ! docker ps -a --format '{{.Names}}' | grep -qx "$container"; then
  docker run -d --name "$container" -v "$base:/work" -w /work alpine:edge tail -f /dev/null >/dev/null
fi
if ! docker ps --format '{{.Names}}' | grep -qx "$container"; then
  docker start "$container" >/dev/null
fi

docker exec -u root "$container" sh -lc '
set -eu
cat > /etc/apk/repositories <<REPOS
https://dl-cdn.alpinelinux.org/alpine/edge/main
https://dl-cdn.alpinelinux.org/alpine/edge/community
https://dl-cdn.alpinelinux.org/alpine/edge/testing
REPOS
apk update >/dev/null
apk add --no-cache alpine-sdk abuild git bash curl ca-certificates shadow sudo doas openssl meson ninja samurai pkgconf python3 >/dev/null
addgroup builder abuild 2>/dev/null || true
adduser -D -G abuild builder 2>/dev/null || true
mkdir -p /home/builder/.abuild /work/logs /work/packages/testing/x86_64 /work/packages/main/x86_64 /work/distfiles /etc/apk/keys
chown -R builder:abuild /home/builder /work
if ! ls /home/builder/.abuild/*.rsa >/dev/null 2>&1; then su builder -c "abuild-keygen -a -n" >/dev/null; fi
cp /home/builder/.abuild/*.rsa.pub /etc/apk/keys/
key=$(ls /home/builder/.abuild/*.rsa | grep -v pub | head -1)
cat > /home/builder/.abuild/abuild.conf <<CONF
PACKAGER_PRIVKEY="$key"
REPODEST="/work/packages"
SRCDEST="/work/distfiles"
CONF
chown builder:abuild /home/builder/.abuild/abuild.conf
if [ ! -d /work/aports/.git ]; then
  su builder -c "git clone --depth=1 https://gitlab.alpinelinux.org/alpine/aports.git /work/aports" >/dev/null
else
  git config --global --add safe.directory /work/aports || true
  cd /work/aports && git fetch origin master --depth=1 >/dev/null && git checkout -B auzix-edge FETCH_HEAD >/dev/null
fi
chown -R builder:abuild /work/aports
'

docker exec -u root "$container" sh -lc '
set -eu
cd /work/aports/testing/efl
python3 - <<"PY"
from pathlib import Path
p=Path("APKBUILD")
s=p.read_text()
start=s.find("prepare()")
if start != -1:
    end=s.find("\nbuild()", start)
    s=s[:start]+s[end+1:]
marker="build() {\n"
prepare="""prepare() {
	default_prepare
	python3 - <<'PATCH_MESON'
from pathlib import Path
p = Path('meson.build')
s = p.read_text()
old = "['exactness'        ,[]                    , false,  false,  true,"
new = "['exactness'        ,[]                    , false,  false,  false,"
if old not in s:
    raise SystemExit('exactness build toggle not found')
p.write_text(s.replace(old, new, 1))
PATCH_MESON
	grep -F "['exactness'" meson.build
}

"""
if marker not in s:
    raise SystemExit("build marker not found in APKBUILD")
p.write_text(s.replace(marker, prepare+marker, 1))
PY
rm -f /work/logs/efl-abuild-keep.log
su builder -c "cd /work/aports/testing/efl && abuild clean" >/dev/null 2>&1 || true
su builder -c "cd /work/aports/testing/efl && abuild -K -r" > /work/logs/efl-abuild-keep.log 2>&1
'

test -s "$log"
find "$base/packages" -type f -name 'efl*.apk' -print | sort > "$base/logs/efl-apks-${run_id}.txt"
apk_count=$(wc -l < "$base/logs/efl-apks-${run_id}.txt" | tr -d ' ')
(( apk_count > 0 )) || fail "no efl APKs produced"
{
  printf 'format=auzix-aports-efl-proof-v1\n'
  printf 'run_id=%s\n' "$run_id"
  printf 'status=pass\n'
  printf 'workspace=%s\n' "$base"
  printf 'log=%s\n' "$log"
  printf 'apk_count=%s\n' "$apk_count"
  printf 'apk_list=%s\n' "$base/logs/efl-apks-${run_id}.txt"
} > "$receipt"
log_msg "PASS run=${run_id} apk_count=${apk_count} receipt=${receipt} log=${log}"
