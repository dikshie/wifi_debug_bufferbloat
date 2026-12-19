#!/usr/bin/env bash
# T5: Capture Apple networkQuality bufferbloat evidence as compact JSON (parallel + sequential).
set -uo pipefail

source "$(cd "$(dirname "$0")" && pwd)/config.sh"
init_out_dir "${1:-}"

PAR_FILE="${RAW_DIR}/04_nq_parallel.json"
SEQ_FILE="${RAW_DIR}/04_nq_sequential.json"

echo "[04_bufferbloat_nq] running parallel networkQuality (-v -c)..."
networkQuality -v -c > "$PAR_FILE" 2> "${RAW_DIR}/04_nq_parallel.err" || true

echo "[04_bufferbloat_nq] running sequential networkQuality (-s -v -c)..."
networkQuality -s -v -c > "$SEQ_FILE" 2> "${RAW_DIR}/04_nq_sequential.err" || true

# Clean empty stderr files to keep evidence folder tidy.
[ ! -s "${RAW_DIR}/04_nq_parallel.err" ] && rm -f "${RAW_DIR}/04_nq_parallel.err"
[ ! -s "${RAW_DIR}/04_nq_sequential.err" ] && rm -f "${RAW_DIR}/04_nq_sequential.err"

echo "[04_bufferbloat_nq] saved -> ${PAR_FILE} & ${SEQ_FILE}"
