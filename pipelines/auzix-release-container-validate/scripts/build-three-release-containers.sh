#!/usr/bin/env bash
set -euo pipefail

RELEASE_ID="${AUZIX_RELEASE_ID:-trixie-consolidated-20260826-r4}"
refresh_terminology=false
refresh_terminal=false
refresh_passwd=false
refresh_sudo=false
inspect_netinstall=false
prove_enlightenment=false
prove_factory=false
audit_dbus=false
source_netinstall=false
source_nginx_one=false
source_base_image=false
source_intake_mode=preflight
aports_efl=false
if [[ "$RELEASE_ID" == apk-alpha-aports-efl ]]; then
  aports_efl=true
  RELEASE_ID=apk-alpha-aports-efl
fi
if [[ "$RELEASE_ID" == apk-alpha-source-audit ]]; then
  audit_dbus=true
  RELEASE_ID=apk-alpha-resume
fi
if [[ "$RELEASE_ID" == apk-alpha-source-netinstall ]]; then
  source_netinstall=true
fi
if [[ "$RELEASE_ID" == apk-alpha-source-nginx-one ]]; then
  source_netinstall=true
  source_nginx_one=true
fi
if [[ "$RELEASE_ID" == apk-alpha-source-nginx-one-build ]]; then
  source_netinstall=true
  source_nginx_one=true
  source_intake_mode=build
fi
if [[ "$RELEASE_ID" == apk-alpha-source-base-image-build ]]; then
  source_netinstall=true
  source_base_image=true
  source_intake_mode=build
fi
if [[ "$RELEASE_ID" == apk-alpha-source-base-image-assemble ]]; then
  source_netinstall=true
  source_base_image=true
  source_intake_mode=assemble
fi
if [[ "$RELEASE_ID" == apk-alpha-prove-factory ]]; then
  prove_factory=true
  RELEASE_ID=apk-alpha-resume
fi
intake_e_adjacent=false
if [[ "$RELEASE_ID" == apk-alpha-intake-e-adjacent ]]; then
  intake_e_adjacent=true
  RELEASE_ID=apk-alpha-intake
fi
if [[ "$RELEASE_ID" == apk-alpha-prove-enlightenment ]]; then
  prove_enlightenment=true
  RELEASE_ID=apk-alpha-resume
fi
if [[ "$RELEASE_ID" == apk-alpha-netinstall ]]; then
  inspect_netinstall=true
  RELEASE_ID=apk-alpha-nginx
fi
if [[ "$RELEASE_ID" == apk-alpha-repair-sudo ]]; then
  refresh_sudo=true
  RELEASE_ID=apk-alpha-resume
fi
if [[ "$RELEASE_ID" == apk-alpha-repair-passwd ]]; then
  refresh_passwd=true
  RELEASE_ID=apk-alpha-resume
fi
if [[ "$RELEASE_ID" == apk-alpha-repair-terminal ]]; then
  refresh_terminal=true
  RELEASE_ID=apk-alpha-resume
fi
if [[ "$RELEASE_ID" == apk-alpha-repair-terminology ]]; then
  refresh_terminology=true
  RELEASE_ID=apk-alpha-resume
fi
RUN_ID="${AUZIX_CONTAINER_RUN_ID:-three-containers-$(date -u +%Y%m%dT%H%M%SZ)}"
BARE_REPO="${AUZIX_BARE_REPO:-/srv/auzix/git-remotes/AuziX.git}"
SOURCE_REF="${AUZIX_SOURCE_REF:?AUZIX_SOURCE_REF must name an immutable AUZiX tag or commit}"
SOURCE_ROOT="${AUZIX_SOURCE_ROOT:-/var/lib/auzix-build/container-sources/${RUN_ID}}"
PREPARED_ROOT="${AUZIX_PREPARED_ROOT:-/var/lib/auzix-build/native-rebase-runs/trixie-base-20260824-r3/src/out/auzix-strict/AuzixRoot}"
RELEASE_ROOT="${AUZIX_RELEASE_ROOT:-/var/lib/auzix-build/releases/${RELEASE_ID}}"

log() { printf '[auzix-three-container-pipeline] %s\n' "$*"; }
fail() { log "FAIL: $*" >&2; exit 1; }

[[ "$(hostname -s)" == "lab-ai-worker" || "$(hostname -s)" == "r730-ai-01" ]] \
  || fail "this stage must execute on R730"
[[ -d "${BARE_REPO}" ]] || fail "missing AUZiX bare repository: ${BARE_REPO}"
if [[ "$aports_efl" == true ]]; then
  bash /var/lib/auzix-build/bkc-scripts/run-alpine-aports-efl-proof.sh 2>&1 | tee "/var/lib/auzix-build/receipts/aports-efl-${RUN_ID}.log"
  exit 0
fi

# The APK alpha lane uses the current package-owned builder. Keep the older
# frozen-release lane available for its recorded runs.
if [[ "${RELEASE_ID}" == apk-alpha || "${RELEASE_ID}" == apk-alpha-preflight || "${RELEASE_ID}" == apk-alpha-nginx || "${RELEASE_ID}" == apk-alpha-intake || "${RELEASE_ID}" == apk-alpha-resume || "${RELEASE_ID}" == apk-alpha-native || "${RELEASE_ID}" == apk-alpha-source-audit || "${RELEASE_ID}" == apk-alpha-source-netinstall || "${RELEASE_ID}" == apk-alpha-source-nginx-one || "${RELEASE_ID}" == apk-alpha-source-nginx-one-build || "${RELEASE_ID}" == apk-alpha-source-base-image-build || "${RELEASE_ID}" == apk-alpha-source-base-image-assemble || "${RELEASE_ID}" == apk-alpha-prove-factory || "${RELEASE_ID}" == apk-alpha-prove-enlightenment ]]; then
  [[ "${SOURCE_REF}" =~ ^[0-9a-f]{40}$ ]] || fail "APK alpha requires a full source commit"
  [[ "${RUN_ID}" =~ ^[A-Za-z0-9._-]+$ ]] || fail "invalid alpha run ID"
  PACKAGE_SOURCE_ROOT="${SOURCE_ROOT}"
  baseline="/var/lib/auzix-build/pre-hdd-apk/$RUN_ID/receipts/producer-source-root"
  if [[ -s "$baseline" ]]; then
    PACKAGE_SOURCE_ROOT=$(cat "$baseline")
    [[ "$PACKAGE_SOURCE_ROOT" == /var/lib/auzix-build/container-sources/* ]]
    test -d "$PACKAGE_SOURCE_ROOT"
  fi
  if [[ "${RELEASE_ID}" == apk-alpha-resume ]]; then
    SOURCE_ROOT="${SOURCE_ROOT}-resume-${SOURCE_REF:0:12}-$(date -u +%Y%m%dT%H%M%SZ)"
  elif [[ "${RELEASE_ID}" == apk-alpha-nginx ]]; then
    SOURCE_ROOT="${SOURCE_ROOT}-nginx-${SOURCE_REF:0:12}-$(date -u +%Y%m%dT%H%M%SZ)"
  fi
  [[ ! -e "${SOURCE_ROOT}" ]] || fail "source snapshot already exists: ${SOURCE_ROOT}"
  commit="$(git --git-dir="${BARE_REPO}" rev-parse "${SOURCE_REF}^{commit}")"
  mkdir -p "${SOURCE_ROOT}"
  git --git-dir="${BARE_REPO}" archive "${commit}" | tar -x -C "${SOURCE_ROOT}"
  mode=run
  [[ "${RELEASE_ID}" != apk-alpha-preflight ]] || mode=preflight
  [[ "${RELEASE_ID}" != apk-alpha-resume ]] || mode=resume-containers
  log "source_commit=${commit} mode=${mode} run=${RUN_ID}"
  mkdir -p /var/lib/auzix-build/receipts
  log_path="/var/lib/auzix-build/receipts/apk-alpha-${RUN_ID}.log"
  [[ "${RELEASE_ID}" != apk-alpha-resume ]] || log_path="/var/lib/auzix-build/receipts/apk-alpha-${RUN_ID}-resume-${SOURCE_REF:0:12}.log"
  if [[ "$source_netinstall" == true ]]; then
    plan_name=netinstall
    plan_path="$SOURCE_ROOT/packages/source-intake/auzix-alpine-netinstall.json"
    if [[ "$source_nginx_one" == true ]]; then
      plan_name=nginx-one
      plan_path="$SOURCE_ROOT/packages/source-intake/auzix-alpine-nginx-one.json"
    fi
    if [[ "$source_base_image" == true ]]; then
      plan_name=base-image
      plan_path="$SOURCE_ROOT/packages/source-intake/auzix-alpine-base-image.json"
    fi
    output="/var/lib/auzix-build/source-intake/${plan_name}-${RUN_ID}-${SOURCE_REF:0:12}"
    [[ ! -e "$output" ]] || fail "source intake output already exists: $output"
    AUZIX_SOURCE_INTAKE_PLAN="$plan_path" \
    AUZIX_SOURCE_INTAKE_OUTPUT="$output" \
    AUZIX_SOURCE_INTAKE_BATCH_SIZE="${AUZIX_SOURCE_INTAKE_BATCH_SIZE:-5}" \
    AUZIX_SOURCE_INTAKE_RUN_ID="$RUN_ID" \
      bash "$SOURCE_ROOT/scripts/run-auzix-source-intake-batches.sh" "${AUZIX_SOURCE_INTAKE_MODE:-$source_intake_mode}" 2>&1 | tee "$log_path"
    test -s "$output/receipt.json"
    log "SOURCE INTAKE BATCH PREFLIGHT plan=$plan_name output=$output receipt=$output/receipt.json"
    exit 0
  fi
  if [[ "$audit_dbus" == true ]]; then
    bash "$SOURCE_ROOT/scripts/audit-dbus-source.sh" \
      "/var/lib/auzix-build/package-proof/AX-012-source-${SOURCE_REF:0:12}" \
      2>&1 | tee "$log_path"
    exit 0
  fi
  if [[ "$prove_factory" == true ]]; then
    bash "$SOURCE_ROOT/scripts/prove-alpha-factory-repackage.sh" \
      "/var/lib/auzix-build/package-proof/AX-012-${SOURCE_REF:0:12}" \
      2>&1 | tee "$log_path"
    exit 0
  fi
  if [[ "$prove_enlightenment" == true ]]; then
    bash "$SOURCE_ROOT/scripts/prove-alpha-enlightenment-apk.sh" \
      "/var/lib/auzix-build/package-proof/AX-001-${SOURCE_REF:0:12}" \
      2>&1 | tee "$log_path"
    exit 0
  fi
  if [[ "${RELEASE_ID}" == apk-alpha-intake ]]; then
    if [[ "$intake_e_adjacent" == true ]]; then
      AUZIX_FACTORY_ARCHIVE_PROFILE="$SOURCE_ROOT/packaging/archive-profiles/alpha-e-adjacent.json" \
      AUZIX_FACTORY_REPOSITORY_INDEX=/var/lib/auzix-build/pre-hdd-apk/20260905-alpha-bkc-r8/repository/x86_64/APKINDEX.tar.gz \
      AUZIX_FACTORY_RESUME_SPOOL=/var/lib/auzix-build/factory-delta/20260904-alpha-runtime-closure-r2/spool \
        bash "$SOURCE_ROOT/scripts/run-auzix-pre-hdd-missing-factory.sh" "$RUN_ID" 2>&1 | tee "$log_path"
      exit 0
    fi
    AUZIX_FACTORY_ARCHIVE_PROFILE="${SOURCE_ROOT}/packaging/archive-profiles/alpha-runtime-closure.json" \
    AUZIX_FACTORY_REPOSITORY_INDEX=/var/lib/auzix-build/pre-hdd-apk/20260904-alpha-bkc-r4/repository/x86_64/APKINDEX.tar.gz \
    AUZIX_FACTORY_RESUME_SPOOL=/var/lib/auzix-build/factory-delta/20260904-alpha-runtime-closure-r1/spool \
      bash "${SOURCE_ROOT}/scripts/run-auzix-pre-hdd-missing-factory.sh" "${RUN_ID}" 2>&1 | tee "${log_path}"
    exit 0
  fi
  if [[ "${RELEASE_ID}" == apk-alpha-nginx ]]; then
    work="/var/lib/auzix-build/pre-hdd-apk/${RUN_ID}"
    [[ -s "${work}/repository/x86_64/APKINDEX.tar.gz" ]] || fail "missing prior repository"
    if [[ "$inspect_netinstall" == true ]]; then
      image="auzix/validation:netinstall-review-${SOURCE_REF:0:12}"
      container="auzix-netinstall-review-${SOURCE_REF:0:12}"
      repo_container="${container}-repo"
      ! docker container inspect "$container" >/dev/null 2>&1 || fail "review container already exists"
      docker build --pull=false \
        --build-arg "BASE_IMAGE=auzix/service:zero-busybox-apk-${RUN_ID}" \
        --build-context "auzix_repository=${work}/repository" \
        --build-context "auzix_repository_tls=${work}/tls" \
        -f "$SOURCE_ROOT/docker/release/one-nginx/Dockerfile" \
        -t "${image}-repo" "$SOURCE_ROOT/docker/release/one-nginx"
      if docker container inspect "$repo_container" >/dev/null 2>&1; then
        [[ "$(docker inspect --format '{{.Image}}' "$repo_container")" == "$(docker image inspect --format '{{.Id}}' "${image}-repo")" ]] || fail "review repository image changed"
        [[ "$(docker inspect --format '{{.State.Running}}' "$repo_container")" == true ]] || docker start "$repo_container"
      else
        docker run -d --name "$repo_container" -p 127.0.0.1:18443:8443 "${image}-repo"
      fi
      # Keep this bounded review's repository online for interactive APK tests.
      curl --fail --silent --show-error --retry 6 --retry-all-errors --retry-delay 2 \
        --cacert "$work/trust/ca.crt" --resolve auzix-repo.test:18443:127.0.0.1 \
        https://auzix-repo.test:18443/x86_64/APKINDEX.tar.gz -o "$SOURCE_ROOT/review-index.tar.gz"
      index_sha=$(sha256sum "$SOURCE_ROOT/review-index.tar.gz" | awk '{print $1}')
      docker build --pull=false --network host --add-host auzix-repo.test:127.0.0.1 \
        --build-arg "BASE_IMAGE=auzix/service:zero-busybox-apk-${RUN_ID}" \
        --build-arg "AUZIX_APK_INDEX_SHA256=$index_sha" \
        --build-arg AUZIX_APK_REPOSITORY=https://auzix-repo.test:18443 \
        --build-context "auzix_repository_trust=$work/trust" \
        -f "$SOURCE_ROOT/docker/release/netinstall-validation/Dockerfile" -t "$image" "$SOURCE_ROOT"
      docker run -d --name "$container" --network host --add-host auzix-repo.test:127.0.0.1 "$image"
      docker exec "$container" /Programs/BusyBox/current/Commands/busybox sh -ec '
        /System/Validation/validate-netinstall
        id
        sudo -n busybox id
      ' 2>&1 | tee "${log_path}.netinstall-proof"
      docker inspect --format '{{.Id}} {{.Image}} {{.State.Status}}' "$container"
      log "NETINSTALL REVIEW container=$container image=$image; no pre-HDD or HDD build requested"
      exit 0
    fi
    image="auzix/service:one-nginx-proof-${SOURCE_REF:0:12}"
    docker build --pull=false \
      --build-arg "BASE_IMAGE=auzix/service:zero-busybox-apk-${RUN_ID}" \
      --build-context "auzix_repository=${work}/repository" \
      --build-context "auzix_repository_tls=${work}/tls" \
      -f "${SOURCE_ROOT}/docker/release/one-nginx/Dockerfile" \
      -t "${image}" "${SOURCE_ROOT}/docker/release/one-nginx"
    docker run --rm "${image}" /Programs/BusyBox/current/Commands/busybox sh -ec \
      'nginx -t -c /System/Settings/Nginx/nginx.conf -p /; curl --version; test -s /System/State/apk/db/installed'
    proof_container="$(docker run -d --network none "${image}")"
    trap 'docker rm -f "${proof_container}" >/dev/null' EXIT
    docker exec "${proof_container}" /Programs/Curl/current/Commands/curl \
      --fail --silent --show-error --retry 5 --retry-connrefused --retry-delay 1 \
      --cacert /System/Settings/Nginx/TLS/server.crt \
      https://127.0.0.1:8443/x86_64/APKINDEX.tar.gz -o /Work/proof-index.tar.gz
    docker exec "${proof_container}" /Programs/BusyBox/current/Commands/busybox \
      cmp /Work/proof-index.tar.gz /Repository/x86_64/APKINDEX.tar.gz
    log "NGINX PACKAGE/CONFIG/HTTPS PASS image=${image}"
    exit 0
  fi
  if [[ "${RELEASE_ID}" == apk-alpha-native ]]; then
    export AUZIX_REUSE_ARCHIVE_WORK=/var/lib/auzix-build/pre-hdd-apk/20260904-alpha-bkc-r6
    export AUZIX_REUSE_ARCHIVE_SOURCE_ROOT=/var/lib/auzix-build/container-sources/20260904-alpha-bkc-r6
  fi
  if [[ "$refresh_terminology" == true ]]; then
    bash "$SOURCE_ROOT/scripts/refresh-auzix-candidate-archive.sh" \
      "/var/lib/auzix-build/pre-hdd-apk/$RUN_ID" TerminologyData \
      /var/lib/auzix-build/package-proof/terminology-r8/spool 2>&1 | tee "${log_path}.package-refresh"
  fi
  if [[ "$refresh_terminal" == true ]]; then
    terminal_stage="$SOURCE_ROOT/out/terminal-package-repair"
    bash "$SOURCE_ROOT/scripts/build-auzix-desktop-integration-package.sh" "$terminal_stage"
    bash "$SOURCE_ROOT/scripts/refresh-auzix-candidate-archive.sh" \
      "/var/lib/auzix-build/pre-hdd-apk/$RUN_ID" AuzixDesktopIntegration "$terminal_stage" native \
      2>&1 | tee "${log_path}.package-refresh"
    # This explicit package refresh advances the producer baseline; other APKs
    # remain retained and the repair records the replaced package and index.
    PACKAGE_SOURCE_ROOT="$SOURCE_ROOT"
    printf '%s\n' "$PACKAGE_SOURCE_ROOT" >"$baseline"
  fi
  if [[ "$refresh_passwd" == true ]]; then
    repair="/var/lib/auzix-build/pre-hdd-apk/$RUN_ID/repairs/Passwd"
    if [[ -s "$repair/receipt" ]]; then
      sha256sum -c "$repair/SHA256SUMS"
    else
      bash "$SOURCE_ROOT/scripts/refresh-auzix-candidate-archive.sh" \
        "/var/lib/auzix-build/pre-hdd-apk/$RUN_ID" Passwd \
        /var/lib/auzix-build/package-proof/passwd-r8/spool 2>&1 | tee "${log_path}.package-refresh"
    fi
    candidate="/var/lib/auzix-build/pre-hdd-apk/$RUN_ID"
    index_sha=$(sha256sum "$candidate/receipts/APKINDEX.tar.gz" | awk '{print $1}')
    docker build --pull=false --network host --add-host auzix-repo.test:127.0.0.1 \
      --build-context "auzix_bootstrap=$candidate/bootstrap" \
      --build-context "auzix_repository_trust=$candidate/trust" \
      --build-arg AUZIX_APK_REPOSITORY=https://auzix-repo.test:18443 \
      --build-arg "AUZIX_APK_INDEX_SHA256=$index_sha" --target apk-tooling \
      -f "$candidate/build-context/Dockerfile" -t "auzix/diagnostic:account-tooling-$RUN_ID" "$candidate/build-context"
    docker run --rm -v "$candidate/repository:/target/Repository:ro" \
      "auzix/diagnostic:account-tooling-$RUN_ID" \
      chroot /target /Programs/BusyBox/current/Commands/busybox sh -ec '
        apk add --allow-untrusted --repositories-file /dev/null /Repository/x86_64/passwd-*.apk
        test -x /usr/sbin/userdel
        adduser --system --no-create-home auzix-account-proof
        deluser auzix-account-proof
        ! grep -q "^auzix-account-proof:" /System/Settings/passwd
        echo account-roundtrip-pass
      ' 2>&1 | tee "${log_path}.account-proof"
    # The preceding native repair used this same producer content; preserve
    # the explicit refreshed baseline for subsequent consumer-only retries.
    PACKAGE_SOURCE_ROOT="$SOURCE_ROOT"
    printf '%s\n' "$PACKAGE_SOURCE_ROOT" >"$baseline"
  fi
  if [[ "$refresh_sudo" == true ]]; then
    repair="/var/lib/auzix-build/pre-hdd-apk/$RUN_ID/repairs/SudoLibraries"
    if [[ -s "$repair/receipt" ]]; then
      sha256sum -c "$repair/SHA256SUMS"
    else
    sudo_stage="$SOURCE_ROOT/out/sudo-package-repair"
    mkdir -p "$sudo_stage/System"
    docker run --rm -v "$SOURCE_ROOT:/workspace:ro" -v "$sudo_stage:/staging" \
      auzix/builder:lab /workspace/scripts/build-auzix-sudo-package.sh /staging
    bash "$SOURCE_ROOT/scripts/refresh-auzix-candidate-archive.sh" \
      "/var/lib/auzix-build/pre-hdd-apk/$RUN_ID" Sudo "$sudo_stage" native SudoLibraries \
      2>&1 | tee "${log_path}.package-refresh"
    fi
    # Elevation is checked in the final running AUZiX container below, not
    # an external tooling chroot lacking the image's runtime environment.
    # Preserve the interactive netinstall repository on 18443.
    export AUZIX_REPOSITORY_PORT=18444
    PACKAGE_SOURCE_ROOT="$SOURCE_ROOT"
    printf '%s\n' "$PACKAGE_SOURCE_ROOT" >"$baseline"
  fi
  AUZIX_PRE_HDD_RUN_ID="${RUN_ID}" \
  AUZIX_REPOSITORY_PORT="${AUZIX_REPOSITORY_PORT:-18444}" \
  AUZIX_PACKAGE_SOURCE_ROOT="${PACKAGE_SOURCE_ROOT}" \
  AUZIX_RUNTIME_SPOOL=/var/lib/auzix-build/factory-delta/20260904-alpha-runtime-closure-r2/spool \
  AUZIX_DELTA_SPOOL=/var/lib/auzix-build/pre-hdd-apk/20260904-alpha-complete-spool \
    bash "${SOURCE_ROOT}/scripts/build-auzix-pre-hdd-apk-image.sh" "${mode}" \
    2>&1 | tee "${log_path}"
  printf 'format=auzix-apk-alpha-pipeline-v1\nrun_id=%s\nsource_commit=%s\nmode=%s\nstatus=pass\nlog=%s\n' \
    "${RUN_ID}" "${commit}" "${mode}" "${log_path}" \
    >"/var/lib/auzix-build/receipts/apk-alpha-${RUN_ID}.receipt"
  exit 0
fi
[[ -s "${RELEASE_ROOT}/repo/index.json" ]] || fail "missing frozen release: ${RELEASE_ID}"
[[ -s "${RELEASE_ROOT}/release-manifest.json" && -s "${RELEASE_ROOT}/SHA256SUMS" ]] \
  || fail "release manifest/hash receipt is incomplete: ${RELEASE_ID}"
(cd "${RELEASE_ROOT}" && sha256sum -c SHA256SUMS >/dev/null) \
  || fail "release hash verification failed: ${RELEASE_ID}"
[[ -x "${PREPARED_ROOT}/System/Libraries/Runtime/glibc/ld-linux-x86-64.so.2" ]] \
  || fail "prepared base lacks canonical glibc loader"
[[ -x "${PREPARED_ROOT}/System/Libraries/Runtime/glibc/libc.so.6" ]] \
  || fail "prepared base lacks canonical libc provider"
[[ -s "${PREPARED_ROOT}/System/Libraries/Runtime/glibc/libgcc_s.so.1" ]] \
  || fail "prepared base lacks canonical libgcc provider"
busybox_target="$(readlink "${PREPARED_ROOT}/Programs/Busybox/current" 2>/dev/null || true)"
busybox_version="${busybox_target##*/}"
[[ -n "${busybox_version}" && -x "${PREPARED_ROOT}/Programs/Busybox/${busybox_version}/Commands/busybox" ]] \
  || fail "prepared root lacks packaged Busybox"
available_kib="$(df -Pk /var/lib/auzix-build | awk 'NR==2 {print $4}')"
(( available_kib >= 25 * 1024 * 1024 )) || fail "R730 build filesystem has less than 25 GiB free"
[[ ! -e "${SOURCE_ROOT}" ]] || fail "source snapshot already exists: ${SOURCE_ROOT}"

python3 "$(dirname "${BASH_SOURCE[0]}")/preflight-release-assembly.py" \
  "${RELEASE_ROOT}/repo/index.json"

mkdir -p "${SOURCE_ROOT}"
commit="$(git --git-dir="${BARE_REPO}" rev-parse "${SOURCE_REF}^{commit}")"
[[ "${SOURCE_REF}" != "main" && "${SOURCE_REF}" != "master" ]] \
  || fail "mutable branch refs are forbidden for release validation: ${SOURCE_REF}"
git --git-dir="${BARE_REPO}" archive "${commit}" | tar -x -C "${SOURCE_ROOT}"
log "source_commit=${commit} release=${RELEASE_ID} prepared_root=${PREPARED_ROOT}"

env \
  AUZIX_RELEASE_ID="${RELEASE_ID}" \
  AUZIX_RELEASE_ROOT="${RELEASE_ROOT}" \
  AUZIX_PREPARED_ROOT="${PREPARED_ROOT}" \
  AUZIX_CONTAINER_RUN_ID="${RUN_ID}" \
  "${SOURCE_ROOT}/scripts/build-auzix-release-containers.sh"

receipt="/var/lib/auzix-build/receipts/three-containers-${RUN_ID}.receipt"
{
  printf 'format=auzix-three-container-pipeline-v1\n'
  printf 'run_id=%s\nrelease_id=%s\nsource_commit=%s\nstatus=pass\n' "${RUN_ID}" "${RELEASE_ID}" "${commit}"
  printf 'work=/var/lib/auzix-build/container-runs/%s\n' "${RUN_ID}"
} >"${receipt}"
log "PASS receipt=${receipt}"
