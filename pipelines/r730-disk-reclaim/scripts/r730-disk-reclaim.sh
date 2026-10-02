#!/usr/bin/env bash
set -euo pipefail

# Runs on r730-ai-01. Drops factory residue older than 14 days.
# Does not touch running containers, unlock-r11, official bases,
# HDD trees, /home, /srv, Ollama, or kubeadm.

action="${1:-status}"
cutoff_days="${R730_RECLAIM_DAYS:-14}"
cutoff_epoch="$(date -d "${cutoff_days} days ago" +%s)"
cutoff_ymd="$(date -d "${cutoff_days} days ago" +%Y%m%d)"
cutoff_iso="$(date -d "${cutoff_days} days ago" +%Y-%m-%d)"

ISO_DIRS=(
  /var/lib/auzix-build/published
  /var/lib/auzix-build/publish
)

RESIDUE_DIRS=(
  /var/lib/auzix-build/archive
  /var/lib/auzix-build/assemble
  /var/lib/auzix-build/ca-compare-20260822
  /var/lib/auzix-build/iso-audit
  /var/lib/auzix-build/iso-compare-20260822
  /var/lib/auzix-build/iso-dirdiff
  /var/lib/auzix-build/iso-work
  /var/lib/auzix-build/imports
  /var/lib/auzix-build/legacy-alias-audit-20260822
  /var/lib/auzix-build/midori-preseed-check-20260822
  /var/lib/auzix-build/pipeline-smoke
  /var/lib/auzix-build/qemu-smoke
  /var/lib/auzix-build/qemu-smoke-20260822
  /var/lib/auzix-build/raw-iso-access
  /var/lib/auzix-build/recovery
  /var/lib/auzix-build/recovery-audit
  /var/lib/auzix-build/recovery-vm134
  /var/lib/auzix-build/review
  /var/lib/auzix-build/root-snapshots
  /var/lib/auzix-build/small-moon-audit
  /var/lib/auzix-build/small-moon-ca-audit
  /var/lib/auzix-build/source-snapshots
  /var/lib/auzix-build/tiny
  /var/lib/auzix-build/efl-preflight-2684eac
  /var/lib/auzix-build/installer-efl
  /var/lib/auzix-build/package-intake
  /var/lib/auzix-build/dpkg-reference
  /var/lib/auzix-build/jobs
)

KEEP_REPOS='^(docker.io/library/)?(nginx|alpine|busybox|debian|python|ollama)(:|$)|^ollama/'

older_than_cutoff() {
  local path="$1"
  [[ -e "$path" ]] || return 1
  local mtime
  mtime="$(stat -c %Y "$path")"
  (( mtime < cutoff_epoch ))
}

iso_candidates() {
  local dir file
  for dir in "${ISO_DIRS[@]}"; do
    [[ -d "$dir" ]] || continue
    shopt -s nullglob
    for file in "$dir"/*.iso "$dir"/*.iso.sha256; do
      if older_than_cutoff "$file"; then
        printf '%s\n' "$file"
      fi
    done
    shopt -u nullglob
  done
}

residue_candidates() {
  local dir child
  for dir in "${RESIDUE_DIRS[@]}"; do
    if [[ -d "$dir" ]] && older_than_cutoff "$dir"; then
      printf '%s\n' "$dir"
    fi
  done
  if [[ -d /var/lib/auzix-build/runs ]]; then
    shopt -s nullglob
    for child in /var/lib/auzix-build/runs/*; do
      [[ -d "$child" ]] || continue
      case "$child" in
        *hdd*|*HDD*) continue ;;
      esac
      if older_than_cutoff "$child"; then
        printf '%s\n' "$child"
      fi
    done
    shopt -u nullglob
  fi
}

tag_ymd() {
  local ref="$1"
  if [[ "$ref" =~ (20[0-9]{6}) ]]; then
    printf '%s\n' "${BASH_REMATCH[1]}"
  fi
}

keep_repo() {
  local repo="$1"
  [[ "$repo" =~ $KEEP_REPOS ]]
}

running_ids() {
  local ids
  ids="$(docker ps -q)"
  if [[ -z "$ids" ]]; then
    return
  fi
  docker inspect --format '{{.Image}}' $ids | sed 's/^sha256://'
}

docker_candidates() {
  local running created repo tag id ref ymd created_ymd
  running="$(running_ids | tr '\n' ' ')"
  docker images --no-trunc --format '{{.CreatedAt}}|{{.Repository}}|{{.Tag}}|{{.ID}}' | while IFS='|' read -r created repo tag id; do
    id="${id#sha256:}"
    [[ -n "$id" ]] || continue
    ref="${repo}:${tag}"
    if [[ " $running " == *" $id "* ]]; then
      continue
    fi
    if keep_repo "$repo"; then
      continue
    fi
    if [[ "$ref" == *unlock-r11* ]]; then
      continue
    fi
    ymd="$(tag_ymd "$ref")"
    if [[ -n "$ymd" && "$ymd" -ge "$cutoff_ymd" ]]; then
      continue
    fi
    created_ymd="$(date -d "${created%% +*}" +%Y%m%d 2>/dev/null || true)"
    if [[ -n "$created_ymd" && "$created_ymd" -ge "$cutoff_ymd" ]]; then
      continue
    fi
    printf '%s %s %s\n' "$created_ymd" "$id" "$ref"
  done
}

show_status() {
  echo "host: $(hostname)"
  echo "cutoff: older than ${cutoff_days}d (${cutoff_iso} / ${cutoff_ymd})"
  echo
  df -h /
  echo
  echo "running (keep):"
  docker ps --format '  {{.Names}} {{.Image}}' || true
  echo
  echo "ISO candidates:"
  iso_candidates | sed 's/^/  /' || true
  echo
  echo "residue-dir candidates:"
  residue_candidates | sed 's/^/  /' || true
  echo
  echo "unused docker candidates:"
  docker_candidates | sed 's/^/  /' || true
  echo
  echo "leave alone: /home /srv/auzix hdd-* alpha-hdd Ollama unlock-r11 official bases"
}

prune_isos() {
  local file
  while IFS= read -r file; do
    [[ -n "$file" ]] || continue
    echo "rm ISO $file"
    rm -f -- "$file"
  done < <(iso_candidates)
}

prune_residue() {
  local dir
  while IFS= read -r dir; do
    [[ -n "$dir" ]] || continue
    case "$dir" in
      *hdd*|*alpha-hdd*|/home/*|/srv/*)
        echo "refuse residue path: $dir" >&2
        exit 2
        ;;
    esac
    echo "rm -rf $dir"
    rm -rf -- "$dir"
  done < <(residue_candidates)
}

prune_docker() {
  local created id ref
  while read -r created id ref; do
    [[ -n "$id" ]] || continue
    echo "docker rmi $ref ($id $created)"
    docker rmi -- "$ref" || docker rmi -- "$id" || true
  done < <(docker_candidates)
  docker image prune -f || true
}

prune() {
  echo "pruning residue older than ${cutoff_iso}"
  prune_isos
  prune_residue
  prune_docker
  echo
  echo "after:"
  df -h /
  echo
  docker ps --format '  still-running {{.Names}} {{.Image}}'
}

case "$action" in
  status) show_status ;;
  prune) prune ;;
  *)
    echo "unknown action: $action" >&2
    exit 2
    ;;
esac
