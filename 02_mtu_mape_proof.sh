#!/usr/bin/env bash
# T3: Prove WAN Path MTU (1420 vs 1421 DF), OCN MAP-E (ipxg), hop topology, and DNS latency.
set -uo pipefail

source "$(cd "$(dirname "$0")" && pwd)/config.sh"
init_out_dir "${1:-}"

OUT_FILE="${RAW_DIR}/02_mtu_mape_proof.txt"

# Try discovering active googlevideo host dynamically (small timeout), fallback to config default.
DISCOVERED_GGC="$("$CURL_BIN" -4 -s --max-time 6 -A "Mozilla/5.0" "https://www.youtube.com/watch?v=aqz-KE-bpKQ" 2>/dev/null \
  | grep -oE 'rr[0-9]+---sn-[a-z0-9-]+\.googlevideo\.com' | head -n 1 || true)"
if [ -n "$DISCOVERED_GGC" ]; then
  GGC_HOST="$DISCOVERED_GGC"
fi
GGC_V4="$(dig +short +time=2 +tries=1 "$GGC_HOST" A 2>/dev/null | tail -n 1 || true)"

{
  echo "TIMESTAMP_ISO=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "GATEWAY=${GATEWAY}"
  echo "GGC_HOST=${GGC_HOST}"
  echo "GGC_V4=${GGC_V4:-unresolved}"

  echo "=== GOOGLEVIDEO CDN MAPPING (TOP 3 LINES ONLY) ==="
  MAP_LINE="$("$CURL_BIN" -4 -s --max-time 8 https://redirector.googlevideo.com/report_mapping 2>/dev/null | head -n 3 || true)"
  echo "$MAP_LINE"
  PUB_IP="$(echo "$MAP_LINE" | grep -oE '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+' | head -n 1 || true)"
  if [ -n "$PUB_IP" ]; then
    echo "PUBLIC_IP=${PUB_IP}"
    echo "PUBLIC_PTR=$(dig +short +time=2 +tries=1 -x "$PUB_IP" 2>/dev/null | tr '\n' ' ')"
  fi

  echo "=== IPV4 PATH MTU DF PROBE (1.1.1.1) ==="
  for payload in 1472 1393 1392 1372; do
    echo "--- payload=${payload} (IP=$((payload + 28))) ---"
    ping -D -c 3 -i 0.2 -W 1000 -s "$payload" 1.1.1.1 2>&1 || true
  done

  if [ -n "$GGC_V4" ]; then
    echo "=== IPV4 PATH MTU DF PROBE (GGC ${GGC_V4}) ==="
    for payload in 1393 1392; do
      echo "--- payload=${payload} (IP=$((payload + 28))) ---"
      ping -D -c 3 -i 0.2 -W 1000 -s "$payload" "$GGC_V4" 2>&1 || true
    done
  fi

  echo "=== DNS LATENCY (GATEWAY vs 1.1.1.1) ==="
  for h in youtube.com "$GGC_HOST" www.google.com cloudflare.com; do
    t_gw="$(dig +tries=1 +time=2 @"$GATEWAY" "$h" A 2>/dev/null | awk '/Query time:/{print $4" ms"}')"
    t_cf="$(dig +tries=1 +time=2 @1.1.1.1 "$h" A 2>/dev/null | awk '/Query time:/{print $4" ms"}')"
    echo "  ${h}: gw=${t_gw:-TIMEOUT} cf=${t_cf:-TIMEOUT}"
  done

  echo "=== TRACEROUTE TO 1.1.1.1 (IPv4) ==="
  traceroute -n -w 2 -q 1 -m 12 1.1.1.1 2>&1 || true

  if [ -n "$GGC_V4" ]; then
    echo "=== TRACEROUTE TO GGC (${GGC_V4}) ==="
    TR_OUT="$(traceroute -n -w 2 -q 1 -m 12 "$GGC_V4" 2>&1 || true)"
    echo "$TR_OUT"
    echo "=== HOP REVERSE DNS ==="
    echo "$TR_OUT" | awk 'NR>1 {print $2}' | grep -E '^[0-9]+\.' | while read -r ip; do
      ptr="$(dig +short +time=2 +tries=1 -x "$ip" 2>/dev/null | tr '\n' ' ')"
      echo "  ${ip} -> ${ptr:-(no PTR)}"
    done
  fi
} > "$OUT_FILE"

echo "[02_mtu_mape_proof] saved -> ${OUT_FILE}"
