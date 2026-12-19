#!/usr/bin/env bash
# Shared configuration & run-directory helper for office_wifi evidence scripts.
# Sourced by 01_..05_ and run_all_evidence.sh.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EVIDENCE_ROOT="${EVIDENCE_ROOT:-${SCRIPT_DIR}/evidences}"
RUN_ID="${RUN_ID:-$(date +%Y%m%d_%H%M%S)}"

# Prefer active virtualenv, then local venv, then system python3.
if [ -n "${VIRTUAL_ENV:-}" ] && [ -x "${VIRTUAL_ENV}/bin/python3" ]; then
  PYTHON_BIN="${VIRTUAL_ENV}/bin/python3"
elif [ -x "${SCRIPT_DIR}/.venv/bin/python3" ]; then
  PYTHON_BIN="${SCRIPT_DIR}/.venv/bin/python3"
elif [ -x "${SCRIPT_DIR}/bin/python3" ]; then
  PYTHON_BIN="${SCRIPT_DIR}/bin/python3"
else
  PYTHON_BIN="$(command -v python3)"
fi

# Prefer MacPorts curl (HTTP/3 ngtcp2/nghttp3 enabled) if present.
if [ -n "${CURL_BIN:-}" ] && [ -x "${CURL_BIN}" ]; then
  :
elif [ -x "/opt/local/bin/curl" ]; then
  CURL_BIN="/opt/local/bin/curl"
else
  CURL_BIN="$(command -v curl)"
fi

GATEWAY="${GATEWAY:-$(route -n get default 2>/dev/null | awk '/gateway:/{print $2}' || true)}"
GATEWAY="${GATEWAY:-192.168.130.1}"
GGC_HOST="${GGC_HOST:-rr4---sn-oguelnsr.googlevideo.com}"

init_out_dir() {
  local target="${1:-${EVIDENCE_ROOT}/${RUN_ID}}"
  OUT_DIR="$target"
  RAW_DIR="${OUT_DIR}/raw"
  mkdir -p "$RAW_DIR"
  export OUT_DIR RAW_DIR PYTHON_BIN CURL_BIN GATEWAY GGC_HOST RUN_ID EVIDENCE_ROOT
}
