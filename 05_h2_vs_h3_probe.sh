#!/usr/bin/env bash
# T6: Lightweight IPv4 HTTP/2 vs HTTP/3 probe (bounded 10 MB payload, strict timeouts).
set -uo pipefail

source "$(cd "$(dirname "$0")" && pwd)/config.sh"
init_out_dir "${1:-}"

OUT_CSV="${RAW_DIR}/05_h2_vs_h3.csv"
GOOGLE_URL="https://dl.google.com/chrome/mac/universal/stable/GGRO/googlechrome.dmg"
CF_URL="https://speed.cloudflare.com/__down?bytes=10485760"
RUNS="${RUNS:-2}"

echo "timestamp_utc,target,proto,run,exit_code,http_code,size_bytes,speed_bps,dns_s,connect_s,tls_s,ttfb_s,total_s" > "$OUT_CSV"

probe_one() {
  local target="$1" proto="$2" run="$3" url="$4" range_arg="$5"
  local flag="--http2"
  [ "$proto" = "h3" ] && flag="--http3-only"

  local ts metrics rc
  ts="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  if [ -n "$range_arg" ]; then
    metrics="$("$CURL_BIN" -4 "$flag" -r "$range_arg" -o /dev/null -s --max-time 20 \
      -w "%{http_code},%{size_download},%{speed_download},%{time_namelookup},%{time_connect},%{time_appconnect},%{time_starttransfer},%{time_total}" \
      "$url")"
    rc=$?
  else
    metrics="$("$CURL_BIN" -4 "$flag" -o /dev/null -s --max-time 20 \
      -w "%{http_code},%{size_download},%{speed_download},%{time_namelookup},%{time_connect},%{time_appconnect},%{time_starttransfer},%{time_total}" \
      "$url")"
    rc=$?
  fi
  echo "${ts},${target},${proto},${run},${rc},${metrics}" >> "$OUT_CSV"
}

for r in $(seq 1 "$RUNS"); do
  probe_one "google_dl" "h2" "$r" "$GOOGLE_URL" "0-10485759"
  probe_one "google_dl" "h3" "$r" "$GOOGLE_URL" "0-10485759"
  probe_one "cloudflare" "h2" "$r" "$CF_URL" ""
done

echo "[05_h2_vs_h3_probe] saved -> ${OUT_CSV} (curl=${CURL_BIN})"
