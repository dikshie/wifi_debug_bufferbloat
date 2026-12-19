#!/usr/bin/env bash
# T9: Master orchestrator — runs all office_wifi evidence collectors into a timestamped folder.
set -uo pipefail

source "$(cd "$(dirname "$0")" && pwd)/config.sh"
init_out_dir "${1:-}"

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

echo "==> Running 07_build_report..."
"$PYTHON_BIN" "${SCRIPT_DIR}/07_build_report.py" "$OUT_DIR"

ln -sfn "$OUT_DIR" "${EVIDENCE_ROOT}/latest"

echo ""
echo "Evidence bundle complete:"
echo "  Folder : ${OUT_DIR}"
echo "  Report : ${OUT_DIR}/EVIDENCE_REPORT.md"
echo "  Verify : (cd \"${OUT_DIR}\" && shasum -a 256 -c SHA256SUMS.txt)"
