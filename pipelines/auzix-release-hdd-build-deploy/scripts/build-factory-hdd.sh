#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-preflight}"
HDD_ID="${AUZIX_HDD_ID:-factory-hdd-$(date -u +%Y%m%dT%H%M%SZ)}"
BUILD_ROOT="${AUZIX_BUILD_ROOT:-/var/lib/auzix-build}"
AUZIX_SOURCE_ROOT="${AUZIX_SOURCE_ROOT:-/home/auzieman/Projects/AuziX/auzix_rethink}"
CONFIG_LIST="${AUZIX_FACTORY_CONFIG_LIST:-packages/source-intake/grouped-source-build.json}"
SOURCE_COMMIT="${AUZIX_SOURCE_COMMIT:-}"
CACHE_ROOT="${BUILD_ROOT}/cache/alpine-3.22"
WORK="${BUILD_ROOT}/hdd-runs/${HDD_ID}"
PLAN="${WORK}/factory-plan"
REPO="${WORK}/repository"
RECEIPT="${BUILD_ROOT}/receipts/factory-hdd-${HDD_ID}.json"
IMAGE_TAG="${AUZIX_FACTORY_BUILDER_IMAGE:-auzix-review-builder:hdd-factory}"
CONTAINER="auzix-factory-hdd-${HDD_ID}"

log() { printf '[factory-hdd] %s\n' "$*"; }
json_string() { python3 -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$1"; }
write_receipt() {
  mkdir -p "$(dirname "$RECEIPT")"
  python3 - "$RECEIPT" "$@" <<'PY'
import json, pathlib, sys, time
path = pathlib.Path(sys.argv[1])
updates = dict(arg.split('=', 1) for arg in sys.argv[2:])
if path.exists():
    data = json.loads(path.read_text())
else:
    data = {"format": "auzix-factory-hdd-run-v1"}
data.update(updates)
data["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
path.write_text(json.dumps(data, indent=2) + "\n")
PY
}

require_safe_id() {
  [[ "$HDD_ID" =~ ^[A-Za-z0-9._-]+$ ]] || { log "FAIL unsafe hdd id: $HDD_ID"; exit 2; }
}

read_configs() {
  python3 "$AUZIX_SOURCE_ROOT/scripts/factory-runner.py" list-configs "$CONFIG_LIST"
}

preflight() {
  require_safe_id
  if [[ -n "$SOURCE_COMMIT" ]]; then
    [[ "$SOURCE_COMMIT" =~ ^[0-9a-f]{40}$ ]] || { log 'FAIL invalid source commit'; exit 2; }
    AUZIX_SOURCE_ROOT="${BUILD_ROOT}/container-sources/rethink-${SOURCE_COMMIT}"
    if [[ ! -d "$AUZIX_SOURCE_ROOT" ]]; then
      mkdir -p "${AUZIX_SOURCE_ROOT}.staging"
      git --git-dir=/srv/auzix/git-remotes/AuziX.git archive "$SOURCE_COMMIT" auzix_rethink |
        tar -x --strip-components=1 -C "${AUZIX_SOURCE_ROOT}.staging"
      mv "${AUZIX_SOURCE_ROOT}.staging" "$AUZIX_SOURCE_ROOT"
    fi
  fi
  if [[ "$CONFIG_LIST" != /* ]]; then
    CONFIG_LIST="${AUZIX_SOURCE_ROOT}/${CONFIG_LIST}"
  fi
  command -v docker >/dev/null || { log 'FAIL missing docker'; exit 1; }
  [[ -d "$AUZIX_SOURCE_ROOT" ]] || { log "FAIL source root missing: $AUZIX_SOURCE_ROOT"; exit 1; }
  [[ -s "$CONFIG_LIST" ]] || { log "FAIL config list missing: $CONFIG_LIST"; exit 1; }
  local configs
  configs="$(read_configs)"
  while IFS= read -r config; do
    [[ -s "$AUZIX_SOURCE_ROOT/$config" ]] || { log "FAIL missing package config: $config"; exit 1; }
  done <<< "$configs"
  log "PASS preflight source=$AUZIX_SOURCE_ROOT configs=$CONFIG_LIST"
}

ensure_builder() {
  docker image inspect "$IMAGE_TAG" >/dev/null 2>&1 && return 0
  docker build --pull=false -t "$IMAGE_TAG" -f "$AUZIX_SOURCE_ROOT/docker/source-intake/review-builder/Dockerfile" "$AUZIX_SOURCE_ROOT"
}

start_container() {
  docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
  mkdir -p "$PLAN/workspace/cache/sources" "$PLAN/workspace/cache/apk" "$PLAN/plan" "$REPO/x86_64"
  mkdir -p "$CACHE_ROOT/sources" "$CACHE_ROOT/apk"
  docker run -d --name "$CONTAINER" --user 0 \
    -v "$PLAN/workspace:/workspace" \
    -v "$PLAN/plan:/auzix-plan" \
    -v "$AUZIX_SOURCE_ROOT:/auzix-kit:ro" \
    -v "$CACHE_ROOT/sources:/workspace/cache/sources" \
    -v "$CACHE_ROOT/apk:/workspace/cache/apk" \
    -v /var/lib/auzix-build/alpine-aports-nginx/aports:/aports:ro \
    -e AUZIX_APORTS_TREE=/aports \
    -w /auzix-kit \
    "$IMAGE_TAG" sleep infinity >/dev/null
}

run_factory_list() {
  local container_config_list="$CONFIG_LIST"
  case "$container_config_list" in
    "$AUZIX_SOURCE_ROOT"/*) container_config_list="/auzix-kit/${container_config_list#"$AUZIX_SOURCE_ROOT"/}" ;;
  esac
  docker exec "$CONTAINER" python3 -u /auzix-kit/scripts/factory-runner.py run-list     "$container_config_list" --work /auzix-plan/factory     >"$WORK/logs/factory-runner.log" 2>&1
}

compose_strict_root() {
  [[ "$HDD_ID" == netinstall-strict-* ]] || return 0
  python3 "$AUZIX_SOURCE_ROOT/scripts/compose-strict-root.py" \
    "$REPO" "$WORK/strict-root" "$IMAGE_TAG" "$AUZIX_SOURCE_ROOT" \
    >"$WORK/logs/strict-root.log" 2>&1
}

publish_repository() {
  if [[ -d "$PLAN/plan/factory/repository" ]]; then
    mkdir -p "$REPO"
    cp -a "$PLAN/plan/factory/repository/." "$REPO/"
  fi
}

build_factory_repo() {
  preflight
  [[ ! -e "$WORK" ]] || { log "FAIL run already exists: $WORK"; exit 1; }
  mkdir -p "$WORK/logs" "$(dirname "$RECEIPT")"
  ln -sfn "$WORK/logs/factory-runner.log" "${BUILD_ROOT}/receipts/auzix-factory-current.log"
  write_receipt hdd_id="$HDD_ID" status=running source_root="$AUZIX_SOURCE_ROOT" config_list="$CONFIG_LIST" work="$WORK"
  ensure_builder
  start_container
  run_factory_list
  publish_repository
  if [[ -f "$PLAN/plan/factory/repository-receipt.json" && ! -f "$PLAN/plan/factory/factory-receipt.json" ]]; then
    cp "$PLAN/plan/factory/repository-receipt.json" "$PLAN/plan/factory/factory-receipt.json"
  fi
  python3 - "$PLAN/plan/factory/factory-receipt.json" "$REPO" "$RECEIPT" <<'PY'
import json, pathlib, sys, time
source, repo, receipt = map(pathlib.Path, sys.argv[1:4])
data = json.loads(source.read_text()) if source.exists() else {"format":"auzix-review-package-list-v1","status":"missing-review-receipt","packages":{},"apks":[],"apk_count":0,"hdd_ready":False}
apks = list(pathlib.Path(repo).glob("*.apk")) + list((pathlib.Path(repo) / "x86_64").glob("*.apk"))
if data.get("status") != "passed" or not apks:
    raise SystemExit("factory receipt is not passed with APKs")
data.update({"format":"auzix-factory-hdd-run-v1", "repository": str(repo), "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
receipt.write_text(json.dumps(data, indent=2) + "\n")
print(json.dumps(data, indent=2))
PY
  log "REPO $REPO"
  log "RECEIPT $RECEIPT"
  compose_strict_root
}

case "$MODE" in
  preflight) preflight ;;
  build|factory) build_factory_repo ;;
  *) log "usage: $0 [preflight|build]"; exit 2 ;;
esac
