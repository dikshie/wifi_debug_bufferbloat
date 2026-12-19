#!/usr/bin/env bash
# T2: Collect local Wi-Fi radio, interface, DNS, proxy, and IPv4-only baseline evidence.
set -uo pipefail

source "$(cd "$(dirname "$0")" && pwd)/config.sh"
init_out_dir "${1:-}"

OUT_FILE="${RAW_DIR}/01_wifi_baseline.txt"

{
  echo "TIMESTAMP_ISO=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "TIMESTAMP_LOCAL=$(date '+%Y-%m-%d %H:%M:%S %z')"
  echo "MACOS_VERSION=$(sw_vers -productVersion 2>/dev/null || echo unknown) ($(sw_vers -buildVersion 2>/dev/null || echo unknown))"
  echo "GATEWAY=${GATEWAY}"

  echo "=== DEFAULT ROUTE ==="
  route -n get default 2>&1 || true

  echo "=== EN0 INTERFACE ==="
  ifconfig en0 2>&1 || true

  echo "=== WIFI CURRENT NETWORK (TRIMMED) ==="
  system_profiler SPAirPortDataType 2>/dev/null | awk '
    /Interfaces:/ { p=1 }
    /Other Local Wi-Fi Networks:/ { exit }
    p { print }
  ' || true

  echo "=== NETWORK REACHABILITY (IPv4 vs IPv6) ==="
  scutil --nwi 2>&1 || true

  echo "=== PROXY & VPN ==="
  scutil --proxy 2>&1 || true
  scutil --nc list 2>&1 || true

  echo "=== DNS CONFIGURATION (TOP 35) ==="
  scutil --dns 2>&1 | head -n 35 || true

  echo "=== INTERFACE COUNTERS (en0) ==="
  netstat -i -b -n 2>&1 | grep -E "^(Name|en0)" || true

  echo "=== SYSTEM EXTENSIONS ==="
  systemextensionsctl list 2>&1 || true
} > "$OUT_FILE"

echo "[01_wifi_baseline] saved -> ${OUT_FILE}"
