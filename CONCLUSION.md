# Root-Cause Conclusion: YouTube Buffering & Network Stalls

**Verdict:** Local Wi-Fi is **not** the cause. Across all captures (peak weekday and off-peak Saturday runs), the root cause is a combination of **severe WAN uplink bufferbloat (`611–1,024 ms`)** and **OCN IPv4 (MAP-E) upstream packet loss / TCP reordering** beyond the UniFi gateway (`192.168.130.1`).

---

## Measured Evidence Across Runs

| Metric | Thu Peak (2026-12-17 16:45) | Sat Run 1 (2026-12-19 10:08) | Sat Run 2 (2026-12-19 10:25) |
| :--- | :---: | :---: | :---: |
| **Wi-Fi Link (`en0` -> `192.168.130.1`)** | 0.0% loss, 2.7 ms p50 | 0.0% loss, 2.75–2.85 ms p50 | 0.0% loss, 2.59–2.78 ms p50 |
| **Wi-Fi L2 `txFail` (`airportd` LQM)** | `0` (2,154 samples) | `0` (187 samples) | `0` (353 samples) |
| **WAN Hop 2+ ICMP Loss** | **0.7% – 2.0%** (Hop 2, Hop 5, GGC, CF) | 0.0% (idle & loaded) | **1.0%** (`hop5_isp_core` loaded) |
| **Sequential Downlink (`networkQuality -s`)** | 98.63 Mbps / 48.7 ms (1231 RPM) | 265.74 Mbps / 40.4 ms (1485 RPM) | 191.45 Mbps / 40.9 ms (1468 RPM) |
| **Sequential Uplink (`networkQuality -s`)** | 272.64 Mbps / **529.7 ms** (113 RPM) | 279.12 Mbps / **450.9 ms** (133 RPM) | 293.84 Mbps / **611.1 ms** (98.2 RPM) |
| **Parallel UL+DL (`networkQuality`)** | 54.99 Mbps DL / **945.4 ms** (63 RPM) | 69.70 Mbps DL / **839.2 ms** (71.5 RPM) | 90.80 Mbps DL / **1,024.4 ms** (58.6 RPM) |
| **Downlink Collapse Under Load** | **-44%** (98.6 -> 55.0 Mbps) | **-74%** (265.7 -> 69.7 Mbps) | **-53%** (191.5 -> 90.8 Mbps) |
| **TCP Out-of-Order (`symptomsd` `rxooo`)** | Up to **69.0%** | Up to **62.75%** | Up to **62.75%** (50.86% under load) |
| **WAN Enforced IPv4 MTU / IPv6** | MTU **1420** / No IPv6 | MTU **1420** / No IPv6 | MTU **1420** / No IPv6 |

- **Run 1 report:** [evidences/20261219_100842/EVIDENCE_REPORT.md](evidences/20261219_100842/EVIDENCE_REPORT.md)
- **Run 2 report:** [evidences/20261219_102527/EVIDENCE_REPORT.md](evidences/20261219_102527/EVIDENCE_REPORT.md)

---

## Key Findings

1. **Local Wi-Fi Is Healthy (`txFail = 0`):**
   - `en0` (802.11ax, Ch 40 / 80 MHz, median RSSI `-39` to `-44 dBm`, `1201 Mbps` active PHY rate) showed **0.0% packet loss** to `192.168.130.1` across all idle and loaded probes, and **zero** transmit failures across all `airportd` LQM intervals.
2. **Severe, Reproducible Uplink Bufferbloat (> 1 Second Under Simultaneous Load):**
   - Downlink alone is fast and responsive (`40.4–48.7 ms` / `1,231–1,485 RPM`), whereas uplink alone bloats to **`450.9–611.1 ms`**.
   - When upload and download overlap (e.g., cloud backups, sync, video calls, or git pushes while streaming), loaded latency explodes to **`839.2–1,024.4 ms`** (`58.6–71.5 RPM`), collapsing downlink throughput by **53%–74%** and starving YouTube TCP/QUIC ACKs.
3. **Upstream ISP Loss & Massive TCP Reordering While Wi-Fi Stays Clean:**
   - Peak weekday testing saw **0.7%–2.0%** packet loss starting immediately at OCN Hop 2 (`153.153.227.240`).
   - Run 2 reproduced **1.0%** loaded packet loss at `hop5_isp_core` (`118.23.168.145`) with `0.0%` loss at `hop1_gw_wifi`, alongside **41.5%–50.86% TCP out-of-order bytes**, **1.58 MB** retransmissions (`10:26:45`), `max problem ratio = 0.12`, and **`1` `SYMPTOM_LIBNETCORE_DATA_STALL`** (`networkQuality` at `10:26:44`) — all while Wi-Fi remained at `1201 Mbps` with `txFail = 0`.
4. **IPv4-Only MAP-E (`ipxg`) + Enforced MTU `1420`:**
   - With `No IPv6` on the Wi-Fi VLAN and `unifi.localdomain` enforcing **IPv4 MTU `1420`** (`frag needed and DF set (MTU 1420)`), 100% of YouTube traffic is forced through OCN's shared IPv4 MAP-E relay (`153.134.219.38` / `p12459038-ipxg45201marunouchi.tokyo.ocn.ne.jp`).

---

## Recommended Fixes (Low / Zero Router CPU)

1. **Do not spend time tuning Wi-Fi APs/channels** — Hop 1 Wi-Fi is verified clean.
2. **Eliminate Uplink Bufferbloat (Low CPU):**
   - Enable **upload-only shaping** on the UniFi gateway (Smart Queues with **Download = `0` / disabled** and **Upload = `~220–240 Mbps`**), or apply a **per-client Wi-Fi upload limit** (`50–100 Mbps`) so no single client saturates the WAN uplink queue.
3. **Bypass OCN IPv4 MAP-E Congestion & Lower MTU (Zero CPU):**
   - Verify WAN MTU / MSS clamping (`1420` / `1380` vs OCN standard MAP-E `1460`) and check WAN port/IDS load.
   - Enable **native IPv6 (IPoE)** on the Wi-Fi VLAN if feasible so YouTube (`youtube.com` / `googlevideo.com`) bypasses OCN's shared IPv4 MAP-E relay completely.
