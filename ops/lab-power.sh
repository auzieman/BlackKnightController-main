#!/usr/bin/env bash
set -euo pipefail

# Small lab ignition/parking wrapper.
#
# Intent:
#   - keep "wake the lab" and "park the noisy bare metal" discoverable;
#   - execute IPMI from ns1, because the BMCs live on the private lab side;
#   - reuse the existing Docker secret mounted in the running BKC container;
#   - avoid committing the lab iDRAC password into git.
#
# Usage:
#   ops/lab-power.sh status
#   ops/lab-power.sh start
#   ops/lab-power.sh park
#   ops/lab-power.sh wait
#   ops/lab-power.sh preflight
#   ops/lab-power.sh check-autostart
#
# Optional overrides:
#   LAB_NS1=root@192.168.1.10
#   LAB_EDGE=root@192.168.1.15
#   LAB_SSH_IDENTITY=...        # optional SSH private key (BKC containers use /app/keys/bkc_id_rsa)
#   LAB_SSH_STRICT=accept-new   # accepts first-seen lab host keys; changed keys still fail
#   LAB_SSH_KNOWN_HOSTS=...     # useful for ephemeral BKC containers
#   LAB_IPMI_USER=root
#   LAB_IPMI_PASSWORD=...      # bypass Docker secret lookup
#   LAB_IPMI_PASSWORD_FILE_NS1=/root/.secrets/lab-ipmi-root-password
#   LAB_IPMI_PASSWORD_FILE_NS1_r730_ai_01=/root/.secrets/lab-ipmi-r730-root-password
#   LAB_IPMI_INTERFACE=lanplus
#   LAB_IPMI_INTERFACE_r730_ai_01=lanplus   # Optional per-host preferred interface
#   LAB_IPMI_SECRET_PATH=/run/secrets/bkc/BMC_R630_OPENSTACK_01_IDRAC.txt
#   LAB_BKC_CONTAINER=blackknight_bkc...  # optional; otherwise auto-detected

LAB_NS1="${LAB_NS1:-root@192.168.1.10}"
LAB_EDGE="${LAB_EDGE:-root@192.168.1.15}"
LAB_SSH_IDENTITY="${LAB_SSH_IDENTITY:-}"
LAB_SSH_STRICT="${LAB_SSH_STRICT:-accept-new}"
LAB_SSH_KNOWN_HOSTS="${LAB_SSH_KNOWN_HOSTS:-${HOME:-/root}/.ssh/known_hosts}"
LAB_IPMI_USER="${LAB_IPMI_USER:-root}"
LAB_IPMI_INTERFACE="${LAB_IPMI_INTERFACE:-lanplus}"
LAB_IPMI_PASSWORD_FILE_NS1="${LAB_IPMI_PASSWORD_FILE_NS1:-/root/.secrets/lab-ipmi-root-password}"
LAB_IPMI_SECRET_PATH="${LAB_IPMI_SECRET_PATH:-/run/secrets/bkc/BMC_R630_OPENSTACK_01_IDRAC.txt}"

declare -A BMC_HOSTS=(
  [server1]=10.20.0.119
  [server2]=10.20.0.102
  [r730-ai-01]=10.20.0.115
)

declare -A BMC_PASSWORD_FILES_NS1=(
  [server1]="${LAB_IPMI_PASSWORD_FILE_NS1}"
  [server2]="${LAB_IPMI_PASSWORD_FILE_NS1}"
  [r730-ai-01]="${LAB_IPMI_PASSWORD_FILE_NS1_r730_ai_01:-/root/.secrets/lab-ipmi-r730-root-password}"
)

declare -A BMC_IPMI_INTERFACES=(
  [server1]="${LAB_IPMI_INTERFACE_server1:-${LAB_IPMI_INTERFACE}}"
  [server2]="${LAB_IPMI_INTERFACE_server2:-${LAB_IPMI_INTERFACE}}"
  # R730 has a dedicated iDRAC/BMC link at 10.20.0.115. If that cable/link is
  # dark, IPMI fails below auth no matter which transport is used. Once linked,
  # the same Dell-style lanplus path reports chassis state. Keep fallback logic,
  # but default to the observed-good transport.
  [r730-ai-01]="${LAB_IPMI_INTERFACE_r730_ai_01:-${LAB_IPMI_INTERFACE}}"
)

LAB_BAREMETAL_ORDER=(server1 server2 r730-ai-01)

declare -A HEALTH_TARGETS=(
  [server1-openstack]=10.20.0.240
  [server2-esxi]=10.20.0.114
  [r730-ai-ollama]=10.20.0.130
  [esxi-swarm-mgr]=10.20.0.121
  [ipfire]=10.20.0.254
  [openwebui-os]=10.20.0.232
)

LAB_HEALTH_ORDER=(ipfire server1-openstack server2-esxi r730-ai-ollama esxi-swarm-mgr openwebui-os)

ssh_lab() {
  local ssh_args=(
    -o BatchMode=yes
    -o ConnectTimeout=8
    -o StrictHostKeyChecking="$LAB_SSH_STRICT"
    -o UserKnownHostsFile="$LAB_SSH_KNOWN_HOSTS"
  )
  if [[ -n "$LAB_SSH_IDENTITY" ]]; then
    ssh_args+=(-i "$LAB_SSH_IDENTITY" -o IdentitiesOnly=yes)
  fi
  ssh "${ssh_args[@]}" "$@"
}

usage() {
  sed -n '1,30p' "$0" | sed 's/^# \{0,1\}//'
}

env_name_for_host() {
  local name="$1"
  printf 'LAB_IPMI_PASSWORD_%s' "$(printf '%s' "$name" | tr '[:lower:]-' '[:upper:]_')"
}

ipmi_password() {
  local name="${1:-}"
  if [[ -n "${LAB_IPMI_PASSWORD:-}" ]]; then
    printf '%s' "$LAB_IPMI_PASSWORD"
    return
  fi
  if [[ -n "$name" ]]; then
    local env_name
    env_name="$(env_name_for_host "$name")"
    if [[ -n "${!env_name:-}" ]]; then
      printf '%s' "${!env_name}"
      return
    fi
    local host_password_file="${BMC_PASSWORD_FILES_NS1[$name]:-${LAB_IPMI_PASSWORD_FILE_NS1}}"
    if ssh_lab "$LAB_NS1" "test -s ${host_password_file@Q}"; then
      ssh_lab "$LAB_NS1" "cat ${host_password_file@Q}"
      return
    fi
  fi
  if ssh_lab "$LAB_NS1" "test -s ${LAB_IPMI_PASSWORD_FILE_NS1@Q}"; then
    ssh_lab "$LAB_NS1" "cat ${LAB_IPMI_PASSWORD_FILE_NS1@Q}"
    return
  fi
  ssh_lab "$LAB_EDGE" "
    set -e
    container=\${LAB_BKC_CONTAINER:-}
    if [ -z \"\$container\" ]; then
      container=\$(docker ps --filter name=blackknight_bkc. --format '{{.ID}}' | head -n1)
    fi
    test -n \"\$container\"
    docker exec \"\$container\" sh -lc 'cat ${LAB_IPMI_SECRET_PATH@Q}'
  "
}

ns1_ipmi() {
  local name="$1"
  local action="$2"
  local bmc="${BMC_HOSTS[$name]}"
  local interface="${BMC_IPMI_INTERFACES[$name]:-${LAB_IPMI_INTERFACE}}"
  local fallback_interface="lanplus"
  if [[ "$interface" == "lanplus" ]]; then
    fallback_interface="lan"
  fi
  local password
  password="$(ipmi_password "$name")"
  ssh_lab "$LAB_NS1" "
    read -r pw
    if ipmitool -I ${interface@Q} -H ${bmc@Q} -U ${LAB_IPMI_USER@Q} -P \"\$pw\" chassis power ${action@Q}; then
      exit 0
    fi
    ipmitool -I ${fallback_interface@Q} -H ${bmc@Q} -U ${LAB_IPMI_USER@Q} -P \"\$pw\" chassis power ${action@Q}
  " <<<"$password"
}

status() {
  echo "BMC power:"
  for name in "${LAB_BAREMETAL_ORDER[@]}"; do
    bmc="${BMC_HOSTS[$name]}"
    printf '  %-12s %-13s ' "$name" "$bmc"
    ns1_ipmi "$name" status || true
  done

  echo
  echo "Private lab reachability from ns1:"
  for name in "${LAB_HEALTH_ORDER[@]}"; do
    ip="${HEALTH_TARGETS[$name]}"
    if ssh_lab "$LAB_NS1" "ping -c1 -W1 ${ip@Q} >/dev/null"; then
      printf '  %-18s %-13s ok\n' "$name" "$ip"
    else
      printf '  %-18s %-13s down\n' "$name" "$ip"
    fi
  done

  echo
  echo "Service smoke from edge/ns1:"
  smoke
}

start() {
  echo "Requesting chassis power on for known bare-metal lab hosts..."
  for name in "${LAB_BAREMETAL_ORDER[@]}"; do
    echo "  $name -> ${BMC_HOSTS[$name]}"
    ns1_ipmi "$name" on || true
  done
  echo
  status
  echo
  echo "Next health gate: run the BKC pipeline 'LAB 00 — Bring Lab Online + Health Gate' from the UI."
}

park() {
  echo "Requesting graceful chassis soft-off for known bare-metal lab hosts..."
  for name in "${LAB_BAREMETAL_ORDER[@]}"; do
    echo "  $name -> ${BMC_HOSTS[$name]}"
    ns1_ipmi "$name" soft || true
  done
  echo
  echo "Soft-off requested. Re-run 'ops/lab-power.sh status' in a minute to confirm."
}

smoke() {
  ssh_lab "$LAB_NS1" '
    check() {
      label="$1"
      url="$2"
      if curl -fsS --max-time 5 "$url" >/dev/null 2>&1; then
        printf "  %-18s ok   %s\n" "$label" "$url"
      else
        printf "  %-18s down %s\n" "$label" "$url"
      fi
    }
    check_tcp() {
      label="$1"
      host="$2"
      port="$3"
      if timeout 5 bash -lc "cat < /dev/null > /dev/tcp/$host/$port" >/dev/null 2>&1; then
        printf "  %-18s ok   %s:%s\n" "$label" "$host" "$port"
      else
        printf "  %-18s down %s:%s\n" "$label" "$host" "$port"
      fi
    }
    check_tcp "r730-ollama" 10.20.0.130 11434
    check "bkc-lab" "https://bkc.lab.auzietek.com/"
    check "openwebui" "https://openwebui.lab.auzietek.com/"
    check "grafana-edge" "http://swarm1.lab.auzietek.com:8085/"
    check "portainer-edge" "http://swarm1.lab.auzietek.com:8086/"
    check "microblog-lab" "http://swarm1.lab.auzietek.com:8091/"
  ' || true
}

wait_ready() {
  local seconds="${LAB_WAIT_SECONDS:-900}"
  local interval="${LAB_WAIT_INTERVAL:-20}"
  local elapsed=0
  echo "Waiting up to ${seconds}s for lab health targets..."
  while (( elapsed <= seconds )); do
    local failed=0
    for name in "${LAB_HEALTH_ORDER[@]}"; do
      ip="${HEALTH_TARGETS[$name]}"
      if ! ssh_lab "$LAB_NS1" "ping -c1 -W1 ${ip@Q} >/dev/null"; then
        failed=1
      fi
    done
    if (( failed == 0 )); then
      echo "Private lab ping targets are reachable."
      smoke
      return 0
    fi
    echo "  not ready yet (${elapsed}s/${seconds}s)"
    sleep "$interval"
    elapsed=$((elapsed + interval))
  done
  echo "Timed out waiting for all lab health targets." >&2
  status
  return 1
}

check_autostart() {
  echo "Proxmox onboot/startup for core lab VMs:"
  ssh_lab root@192.168.1.9 '
    set -e
    for id in 127 128 129 118 124 140; do
      echo "vmid=$id"
      qm config "$id" | awk "/^(name|onboot|startup):/ {print}"
      qm status "$id"
      echo
    done
  '
  echo "Docker Swarm stacks on swarm1:"
  ssh_lab "$LAB_EDGE" 'docker stack ls'
}

preflight() {
  echo "Lab power runner preflight:"
  printf '  cwd: %s\n' "$(pwd)"
  printf '  script: %s\n' "$0"
  printf '  LAB_NS1: %s\n' "$LAB_NS1"
  printf '  LAB_EDGE: %s\n' "$LAB_EDGE"
  printf '  LAB_SSH_STRICT: %s\n' "$LAB_SSH_STRICT"
  printf '  LAB_SSH_KNOWN_HOSTS: %s\n' "$LAB_SSH_KNOWN_HOSTS"
  if git rev-parse --show-toplevel >/dev/null 2>&1; then
    printf '  git_root: %s\n' "$(git rev-parse --show-toplevel)"
    printf '  git_head: %s\n' "$(git rev-parse --short HEAD)"
  else
    echo "  git_root: unavailable"
  fi
  echo
  echo "SSH command bridges:"
  for target in "$LAB_NS1" "$LAB_EDGE" root@192.168.1.9; do
    printf '  %-18s ' "$target"
    if ssh_lab "$target" 'printf ok' >/dev/null 2>&1; then
      echo ok
    else
      echo failed
    fi
  done
  echo
  echo "If this runs inside a BKC container, the container must either be rebuilt"
  echo "from the current repo or bind-mounted to the current checkout, and it must"
  echo "have a usable SSH key plus a writable known_hosts path."
}

command="${1:-}"
case "$command" in
  status) status ;;
  start|up|on) start ;;
  wait|ready) wait_ready ;;
  preflight|doctor) preflight ;;
  park|soft-off|softoff) park ;;
  check-autostart|autostart) check_autostart ;;
  -h|--help|help|"") usage ;;
  *)
    echo "Unknown command: $command" >&2
    usage >&2
    exit 2
    ;;
esac
