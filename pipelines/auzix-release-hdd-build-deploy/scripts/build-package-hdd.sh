#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-preflight}"
HDD_ID="${AUZIX_HDD_ID:-desktop-main-20260828-r8}"
SOURCE_REF="${AUZIX_SOURCE_REF:-auzix-alpha-package-profile-hdd-20260828-r4}"
# Current APK alpha route: retain the historic profile lane below for its
# recorded runs. The suffix identifies the exact validated container run.
if [[ "$HDD_ID" == alpha-apk-* ]]; then
  [[ "$(hostname -s)" == r730-ai-01 || "$(hostname -s)" == lab-ai-worker ]]
  [[ "$HDD_ID" =~ ^[A-Za-z0-9._-]+$ && "$SOURCE_REF" =~ ^[0-9a-f]{40}$ ]]
  [[ "$MODE" == preflight || "$MODE" == build ]]
  container_run="${HDD_ID#alpha-apk-}"
  receipt="/var/lib/auzix-build/pre-hdd-apk/${container_run}/receipts/pre-hdd.receipt"
  pipeline_receipt="/var/lib/auzix-build/receipts/apk-alpha-${container_run}.receipt"
  grep -qx status=pass "$receipt"
  grep -Eq '^mode=(run|resume-containers)$' "$pipeline_receipt"
  grep -qx status=pass "$pipeline_receipt"
  image="$(sed -n 's/^image=//p' "$receipt")"
  image_id="$(sed -n 's/^image_id=//p' "$receipt")"
  test "$(docker image inspect --format '{{.Id}}' "$image")" = "$image_id"
  bare=/srv/auzix/git-remotes/AuziX.git
  test "$(git --git-dir="$bare" rev-parse "$SOURCE_REF^{commit}")" = "$SOURCE_REF"
  anchor=/mnt/ns1/AuziX/src/artifacts/auzix/auzix-live-theme-app-candidate.iso
  test -s "$anchor"
  target_vmid="${AUZIX_ALPHA_TARGET_VMID:-}"
  if [[ -n "$target_vmid" ]]; then
    [[ "$target_vmid" =~ ^[0-9]+$ ]] && (( target_vmid >= 143 ))
    if (( target_vmid <= 145 )); then
      ssh -o BatchMode=yes root@192.168.1.9 "qm config $target_vmid; qm status $target_vmid | grep -qx 'status: stopped'"
    else
    ssh -o BatchMode=yes root@192.168.1.9 \
      "test ! -e /etc/pve/qemu-server/$target_vmid.conf && test ! -e /etc/pve/lxc/$target_vmid.conf"
    fi
  fi
  work="/var/lib/auzix-build/hdd-runs/$HDD_ID"
  test ! -e "$work"
  printf 'APK alpha HDD input proof passed: image=%s digest=%s source=%s\n' "$image" "$image_id" "$SOURCE_REF"
  [[ "$MODE" == build ]] || exit 0
  mkdir -p "$work/source"
  git --git-dir="$bare" archive "$SOURCE_REF" | tar -x -C "$work/source"
  # Lab candidate only: preserve the SSH lifeline without embedding a private
  # key. Public promotion must use an image without lab authorized keys.
  public_key="${AUZIX_ALPHA_AUTHORIZED_KEY_FILE:-/root/.ssh/id_ed25519.pub}"
  test -s "$public_key"
  AUZIX_ALPHA_AUTHORIZED_KEY_FILE="$public_key" \
  AUZIX_ALPHA_IMAGE="$image_id" AUZIX_ALPHA_ANCHOR_ISO="$anchor" \
    bash "$work/source/scripts/build-auzix-alpha-hdd-image.sh" "$HDD_ID" \
    2>&1 | tee "$work/build.log"
  artifact="$work/source/artifacts/auzix/auzix-alpha-$HDD_ID.img"
  test -s "$artifact"
  sha256sum "$artifact" >"$work/image.sha256"
  printf 'format=auzix-apk-alpha-hdd-v1\nstatus=built\nsource_commit=%s\ncontainer_image_id=%s\nimage=%s\n' \
    "$SOURCE_REF" "$image_id" "$artifact" \
    >"/var/lib/auzix-build/receipts/release-hdd-$HDD_ID.receipt"
  if [[ -n "$target_vmid" ]]; then
    bash "$work/source/scripts/boot-auzix-alpha-pve.sh" "$artifact" "$target_vmid" \
      2>&1 | tee "$work/vm-start.log"
  fi
  exit 0
fi
BUILD_ROOT="${AUZIX_BUILD_ROOT:-/var/lib/auzix-build}"
PIPELINE_ROOT="${AUZIX_PIPELINE_ROOT:-/srv/nfs/swarm/blackknightcontroller/runtime/pipelines/auzix-release-hdd-build-deploy}"
WORK="${BUILD_ROOT}/hdd-runs/${HDD_ID}"
OUT="${BUILD_ROOT}/hdd-images/${HDD_ID}"
IMAGE="${OUT}/auzix-${HDD_ID}.img"
RECEIPT="${BUILD_ROOT}/receipts/release-hdd-${HDD_ID}.receipt"
STATUS="${BUILD_ROOT}/receipts/hdd-${HDD_ID}.status"
PROFILE="${PIPELINE_ROOT}/profiles/desktop-main.packages"
PLAN_TOOL="${PIPELINE_ROOT}/scripts/resolve-hdd-install-plan.py"
UNPACK_TOOL="${PIPELINE_ROOT}/scripts/prove-hdd-bootstrap-root.sh"
CONFIGURE_TOOL="${PIPELINE_ROOT}/scripts/configure-hdd-proof-root.sh"
BARE_REPO="/srv/auzix/git-remotes/AuziX.git"
BOOT_SOURCE="${BUILD_ROOT}/runs/strict-tty-spice-r4-20260823T005327Z/src/out/auzix-iso/iso/boot"
RUNTIME_RELEASE_ID="${AUZIX_RUNTIME_RELEASE_ID:-three-containers-r11-real}"
RUNTIME_SOURCE="${AUZIX_RUNTIME_SOURCE:-${BUILD_ROOT}/container-runs/${RUNTIME_RELEASE_ID}/pre-hdd/root/System/Libraries/Runtime/glibc}"
EXPECTED_LOADER_SHA256="${AUZIX_EXPECTED_LOADER_SHA256:-438c546d8e8cc48496bf3a95f753051afd9db66a629a74e31a9ded71586b56e0}"
EXPECTED_LIBC_SHA256="${AUZIX_EXPECTED_LIBC_SHA256:-fa430b8f298f817a266046af84a77533185ad6fc4406c7d3787b5a0a0c207826}"
EXPECTED_LIBM_SHA256="${AUZIX_EXPECTED_LIBM_SHA256:-6d567d53e895273ca14a1f9dc164fc6c8d39aed2f60aa46a733c2784228915f3}"
EXPECTED_PACKAGE_COUNT="${AUZIX_EXPECTED_PACKAGE_COUNT:-642}"
EXPECTED_PLAN_HASH="${AUZIX_EXPECTED_PLAN_HASH:-31a6dbf8a88976fbff0c16787d413e26aff15e6c6b1c0488e78e509f818e7bf6}"
LOOP_DEV="" TARGET="" STAGE=preflight

log() { printf '[auzix-hdd] %s\n' "$*"; }
status() { mkdir -p "$(dirname "${STATUS}")"; printf 'hdd_id=%s\nstate=%s\nstage=%s\nupdated_at=%s\n' "${HDD_ID}" "$1" "$2" "$(date -u +%FT%TZ)" >"${STATUS}"; }
cleanup() {
  rc=$?; set +e
  for path in "${TARGET}/Work" "${TARGET}/Home" "${TARGET}"; do [[ -n "${TARGET}" ]] && mountpoint -q "${path}" && umount "${path}"; done
  [[ -n "${LOOP_DEV}" ]] && losetup -d "${LOOP_DEV}" 2>/dev/null
  if (( rc != 0 )); then status failed "${STAGE}:exit=${rc}"; fi
  return "${rc}"
}

preflight() {
  for cmd in python3 jq tar sha256sum truncate losetup parted partprobe partx mkfs.ext4 mount umount grub-install git; do command -v "${cmd}" >/dev/null || { log "FAIL missing ${cmd}"; exit 1; }; done
  [[ -x "${PLAN_TOOL}" && -x "${UNPACK_TOOL}" && -x "${CONFIGURE_TOOL}" ]] || { log 'FAIL transaction tools missing'; exit 1; }
  [[ -s "${BOOT_SOURCE}/vmlinuz" && -s "${BOOT_SOURCE}/initramfs.cpio.gz" ]] || { log 'FAIL boot payload missing'; exit 1; }
  printf '%s  %s\n' \
    "${EXPECTED_LOADER_SHA256}" "${RUNTIME_SOURCE}/ld-linux-x86-64.so.2" \
    "${EXPECTED_LIBC_SHA256}" "${RUNTIME_SOURCE}/libc.so.6" \
    "${EXPECTED_LIBM_SHA256}" "${RUNTIME_SOURCE}/libm.so.6" | sha256sum -c - \
    || { log "FAIL validated runtime identity mismatch: ${RUNTIME_SOURCE}"; exit 1; }
  git --git-dir="${BARE_REPO}" rev-parse "${SOURCE_REF}^{commit}" >/dev/null || { log 'FAIL immutable source missing'; exit 1; }
  [[ ! -e "${WORK}" && ! -e "${OUT}" ]] || { log "FAIL run ID already exists: ${HDD_ID}"; exit 1; }
  plan="$(mktemp)"
  "${PLAN_TOOL}" --r5 "${BUILD_ROOT}/releases/trixie-consolidated-20260828-r5/repo" \
    --composite "${BUILD_ROOT}/native-rebase-runs/trixie-base-20260824-r3/src/artifacts/auzix/repo-trixie-composite-proof" \
    --native "${BUILD_ROOT}/runs/strict-r8-busybox-xorg-dns-20260823T174356Z/src/artifacts/auzix/repo" \
    --writer "${BUILD_ROOT}/package-finalizations/libreoffice-writer-finalize-20260828-r2/spool" \
    --profile "${PROFILE}" --output "${plan}"
  package_count="$(jq -r .package_count "${plan}")"
  plan_hash="$(jq -r .plan_content_sha256 "${plan}")"
  [[ "${package_count}" =~ ^[0-9]+$ ]] && (( package_count > 0 )) || { log 'FAIL empty install plan'; exit 1; }
  if [[ "${package_count}" != "${EXPECTED_PACKAGE_COUNT}" || "${plan_hash}" != "${EXPECTED_PLAN_HASH}" ]]; then
    log "WARN install plan drift expected_packages=${EXPECTED_PACKAGE_COUNT} actual_packages=${package_count} expected_hash=${EXPECTED_PLAN_HASH} actual_hash=${plan_hash}"
  fi
  rm -f "${plan}"
  log "PASS preflight packages=${package_count} plan=${plan_hash}"
}

build() {
  preflight
  mkdir -p "${WORK}/source" "${WORK}/transaction" "${OUT}"
  status running source
  commit="$(git --git-dir="${BARE_REPO}" rev-parse "${SOURCE_REF}^{commit}")"
  git --git-dir="${BARE_REPO}" archive "${commit}" | tar -x -C "${WORK}/source"
  truncate -s 8G "${IMAGE}"
  TARGET="${WORK}/target"; mkdir -p "${TARGET}"; trap cleanup EXIT
  STAGE=partition; status running "${STAGE}"
  LOOP_DEV="$(losetup --find --show --partscan "${IMAGE}")"
  parted -s "${LOOP_DEV}" mklabel msdos
  parted -s "${LOOP_DEV}" mkpart primary ext4 1MiB 60%
  parted -s "${LOOP_DEV}" mkpart primary ext4 60% 80%
  parted -s "${LOOP_DEV}" mkpart primary ext4 80% 100%
  parted -s "${LOOP_DEV}" set 1 boot on
  partprobe "${LOOP_DEV}" 2>/dev/null || true; partx -u "${LOOP_DEV}" 2>/dev/null || true
  for _ in $(seq 1 50); do [[ -b "${LOOP_DEV}p3" ]] && break; sleep .1; done
  [[ -b "${LOOP_DEV}p1" && -b "${LOOP_DEV}p2" && -b "${LOOP_DEV}p3" ]]
  mkfs.ext4 -q -F -L AUZIXROOT "${LOOP_DEV}p1"; mkfs.ext4 -q -F -L AUZIXHOME "${LOOP_DEV}p2"; mkfs.ext4 -q -F -L AUZIXWORK "${LOOP_DEV}p3"
  mount "${LOOP_DEV}p1" "${TARGET}"; mkdir -p "${TARGET}/Home" "${TARGET}/Work"; mount "${LOOP_DEV}p2" "${TARGET}/Home"; mount "${LOOP_DEV}p3" "${TARGET}/Work"

  STAGE=packages; status running "${STAGE}"
  package_count="$(jq -r .package_count "${WORK}/transaction/install-plan.json" 2>/dev/null || true)"
  if [[ ! "${package_count}" =~ ^[0-9]+$ ]] || (( package_count == 0 )); then
    plan="$(mktemp)"
    "${PLAN_TOOL}" --r5 "${BUILD_ROOT}/releases/trixie-consolidated-20260828-r5/repo" \
      --composite "${BUILD_ROOT}/native-rebase-runs/trixie-base-20260824-r3/src/artifacts/auzix/repo-trixie-composite-proof" \
      --native "${BUILD_ROOT}/runs/strict-r8-busybox-xorg-dns-20260823T174356Z/src/artifacts/auzix/repo" \
      --writer "${BUILD_ROOT}/package-finalizations/libreoffice-writer-finalize-20260828-r2/spool" \
      --profile "${PROFILE}" --output "${plan}"
    package_count="$(jq -r .package_count "${plan}")"
    rm -f "${plan}"
  fi
  AUZIX_TRANSACTION_DIR="${WORK}/transaction" AUZIX_TARGET_ROOT="${TARGET}" AUZIX_SOURCE_ROOT="${WORK}/source" "${UNPACK_TOOL}" "${HDD_ID}" "${package_count}"
  STAGE=configure; status running "${STAGE}"
  AUZIX_TRANSACTION_DIR="${WORK}/transaction" \
    AUZIX_TARGET_ROOT="${TARGET}" \
    AUZIX_SOURCE_ROOT="${WORK}/source" \
    AUZIX_RUNTIME_SOURCE="${RUNTIME_SOURCE}" \
    AUZIX_EXPECTED_LOADER_SHA256="${EXPECTED_LOADER_SHA256}" \
    AUZIX_EXPECTED_LIBC_SHA256="${EXPECTED_LIBC_SHA256}" \
    AUZIX_EXPECTED_LIBM_SHA256="${EXPECTED_LIBM_SHA256}" \
    "${CONFIGURE_TOOL}" "${HDD_ID}"

  STAGE=boot; status running "${STAGE}"
  mkdir -p "${TARGET}/boot/grub" "${TARGET}/System/Settings"
  cp -p "${BOOT_SOURCE}/vmlinuz" "${BOOT_SOURCE}/initramfs.cpio.gz" "${TARGET}/boot/"
  uuid="$(blkid -s UUID -o value "${LOOP_DEV}p1")"
  printf 'LABEL=AUZIXROOT / ext4 defaults 0 1\nLABEL=AUZIXHOME /Home ext4 defaults 0 2\nLABEL=AUZIXWORK /Work ext4 defaults 0 2\n' >"${TARGET}/System/Settings/fstab"
  printf 'set timeout=3\nset default=0\nmenuentry "AUZiX" {\n linux /boot/vmlinuz root=UUID=%s auzix.root=/dev/sda1 auzix.links=compat init=/init rw console=tty0 console=ttyS0,115200\n initrd /boot/initramfs.cpio.gz\n}\n' "${uuid}" >"${TARGET}/boot/grub/grub.cfg"
  grub-install --target=i386-pc --boot-directory="${TARGET}/boot" "${LOOP_DEV}"
  sync; cleanup; trap - EXIT
  losetup -a | grep -Fq "${IMAGE}" && { log 'FAIL loop still attached'; status failed cleanup; exit 1; }
  sha256sum "${IMAGE}" >"${IMAGE}.sha256"
  allocated="$(du -B1 "${IMAGE}" | awk '{print $1}')"
  plan_hash="$(jq -r .plan_content_sha256 "${WORK}/transaction/install-plan.json")"
  printf 'format=auzix-package-profile-hdd-v2\nhdd_id=%s\nsource_ref=%s\nsource_commit=%s\ninstall_plan_sha256=%s\nselected_packages=%s\nimage=%s\nimage_allocated_bytes=%s\nstatus=built\ncompleted_at=%s\n' "${HDD_ID}" "${SOURCE_REF}" "${commit}" "${plan_hash}" "${package_count}" "${IMAGE}" "${allocated}" "$(date -u +%FT%TZ)" >"${RECEIPT}"
  status built complete; log "PASS image=${IMAGE} allocated=${allocated}"
}

case "${MODE}" in preflight) preflight ;; build) build ;; *) exit 2 ;; esac
