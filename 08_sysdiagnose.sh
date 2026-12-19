#!/usr/bin/env bash
# T10: Capture a macOS sysdiagnose archive (requires root/sudo) into <out_dir>/sysdiagnose/
# and record lightweight metadata + SHA-256 into <out_dir>/raw/08_sysdiagnose_manifest.txt.
set -uo pipefail

DRY_RUN=0
TARGET_DIR=""
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    -h|--help)
      echo "Usage: $0 [out_dir] [--dry-run]"
      echo "Optional env: SYSDIAGNOSE_ARGS='-Q' (extra flags passed to sysdiagnose)"
      exit 0
      ;;
    *) TARGET_DIR="$arg" ;;
  esac
done

source "$(cd "$(dirname "$0")" && pwd)/config.sh"
init_out_dir "$TARGET_DIR"

SYSDIAG_DIR="${OUT_DIR}/sysdiagnose"
MANIFEST="${RAW_DIR}/08_sysdiagnose_manifest.txt"
ARCHIVE_NAME="sysdiagnose_${RUN_ID}"
mkdir -p "$SYSDIAG_DIR"

if ! command -v sysdiagnose >/dev/null 2>&1; then
  echo "[08_sysdiagnose] sysdiagnose binary not found on this host." >&2
  exit 1
fi

EXTRA_ARGS=()
if [ -n "${SYSDIAGNOSE_ARGS:-}" ]; then
  # shellcheck disable=SC2206
  EXTRA_ARGS=(${SYSDIAGNOSE_ARGS})
fi

CMD=(sysdiagnose -b -u -f "$SYSDIAG_DIR" -A "$ARCHIVE_NAME" "${EXTRA_ARGS[@]}")

if [ "$DRY_RUN" -eq 1 ]; then
  echo "[08_sysdiagnose] dry-run command: sudo ${CMD[*]}"
  exit 0
fi

echo "[08_sysdiagnose] capturing sysdiagnose into ${SYSDIAG_DIR} (requires root; may take 1-3 minutes)..."
if [ "${EUID:-$(id -u)}" -eq 0 ]; then
  "${CMD[@]}"
  rc=$?
else
  sudo "${CMD[@]}"
  rc=$?
fi

if [ -n "${SUDO_USER:-}" ]; then
  chown -R "${SUDO_USER}:$(id -gn "$SUDO_USER")" "$SYSDIAG_DIR" 2>/dev/null || true
fi

ARCHIVE_PATH="$(find "$SYSDIAG_DIR" -maxdepth 1 -type f \( -name "${ARCHIVE_NAME}*" -o -name "sysdiagnose_*" \) | head -n 1 || true)"
{
  echo "TIMESTAMP_ISO=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "EXIT_CODE=${rc}"
  echo "SYSDIAG_DIR=sysdiagnose/"
  if [ -n "$ARCHIVE_PATH" ] && [ -f "$ARCHIVE_PATH" ]; then
    echo "ARCHIVE_FILE=$(basename "$ARCHIVE_PATH")"
    echo "SIZE_BYTES=$(stat -f%z "$ARCHIVE_PATH" 2>/dev/null || wc -c < "$ARCHIVE_PATH" | tr -d ' ')"
    echo "SHA256=$(shasum -a 256 "$ARCHIVE_PATH" | awk '{print $1}')"
  else
    echo "ARCHIVE_FILE=none"
  fi
} > "$MANIFEST"

echo "[08_sysdiagnose] manifest saved -> ${MANIFEST}"
exit "$rc"
