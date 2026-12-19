#!/usr/bin/env bash
# T9: Master orchestrator — runs all office_wifi evidence collectors into a timestamped folder.
# Pass --with-sysdiagnose (or WITH_SYSDIAGNOSE=1) to also capture a root sysdiagnose archive.
set -uo pipefail

WITH_SYSDIAGNOSE="${WITH_SYSDIAGNOSE:-0}"
TARGET_DIR=""
for arg in "$@"; do
  case "$arg" in
    --with-sysdiagnose) WITH_SYSDIAGNOSE=1 ;;
    -h|--help)
      echo "Usage: $0 [out_dir] [--with-sysdiagnose]"
      exit 0
      ;;
    *) TARGET_DIR="$arg" ;;
  esac
done

source "$(cd "$(dirname "$0")" && pwd)/config.sh"
init_out_dir "$TARGET_DIR"

STATUS_FILE="${RAW_DIR}/run_status.txt"
: > "$STATUS_FILE"

run_step() {
  local label="$1"
  shift
  echo "==> Running ${label}..."
  if "$@"; then
    echo "${label}=OK(0)" >> "$STATUS_FILE"
  else
    local rc=$?
    echo "${label}=FAIL(${rc})" >> "$STATUS_FILE"
    echo "    [warn] ${label} exited with code ${rc}; continuing."
  fi
}

run_step "01_wifi_baseline"          "${SCRIPT_DIR}/01_wifi_baseline.sh" "$OUT_DIR"
run_step "02_mtu_mape_proof"         "${SCRIPT_DIR}/02_mtu_mape_proof.sh" "$OUT_DIR"
run_step "03_multihop_loss"          "$PYTHON_BIN" "${SCRIPT_DIR}/03_multihop_loss.py" "$OUT_DIR"
run_step "04_bufferbloat_nq"         "${SCRIPT_DIR}/04_bufferbloat_nq.sh" "$OUT_DIR"
run_step "05_h2_vs_h3_probe"         "${SCRIPT_DIR}/05_h2_vs_h3_probe.sh" "$OUT_DIR"
run_step "06_macos_stall_correlation" "$PYTHON_BIN" "${SCRIPT_DIR}/06_macos_stall_correlation.py" "$OUT_DIR"
run_step "09_netepochs_nw_sysconfig" "$PYTHON_BIN" "${SCRIPT_DIR}/09_netepochs_nw_sysconfig.py" "$OUT_DIR"

if [ "$WITH_SYSDIAGNOSE" -eq 1 ]; then
  run_step "08_sysdiagnose"          "${SCRIPT_DIR}/08_sysdiagnose.sh" "$OUT_DIR"
fi

echo "==> Running 07_build_report..."
"$PYTHON_BIN" "${SCRIPT_DIR}/07_build_report.py" "$OUT_DIR"

if [ -n "${SUDO_USER:-}" ]; then
  chown -R "${SUDO_USER}:$(id -gn "$SUDO_USER")" "$OUT_DIR" 2>/dev/null || true
fi

ln -sfn "$OUT_DIR" "${EVIDENCE_ROOT}/latest"

echo ""
echo "Evidence bundle complete:"
echo "  Folder : ${OUT_DIR}"
echo "  Report : ${OUT_DIR}/EVIDENCE_REPORT.md"
echo "  Verify : (cd \"${OUT_DIR}\" && shasum -a 256 -c SHA256SUMS.txt)"
