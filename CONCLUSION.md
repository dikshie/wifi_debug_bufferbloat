# Root-Cause Conclusion: YouTube Buffering & Network Stalls

**Verdict:** Local Wi-Fi is **not** the cause. Across five independent captures (Thursday peak + four Saturday morning runs, including `netepochs`, `com.apple.network:connection`, and `sysdiagnose`), the root cause is a combination of **severe WAN uplink bufferbloat (`698.9–1,024.4 ms`)**, **upstream OCN IPv4 (MAP-E) packet loss / TCP reordering**, and **IPv4-only MAP-E + MTU `1420` overhead** beyond the UniFi gateway (`192.168.130.1`).

---

## Measured Evidence Across Runs

| Metric | Thu Peak (Dec 17 16:45) | Sat Run 1 (10:08) | Sat Run 2 (10:25) | Sat Run 3 (11:29) | Sat Run 4 (11:54) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Wi-Fi Hop 1 (`192.168.130.1`) Loss** | 0.0% (2.7 ms p50) | 0.0% (2.8 ms p50) | 0.0% (2.6–2.8 ms p50) | 0.0% (2.7 ms p50) | 0.0% (2.6 ms p50) |
| **Wi-Fi L2 `txFail` (`airportd` LQM)** | `0` (2,154 samples) | `0` (187 samples) | `0` (353 samples) | `0` (354 samples) | `0` (358 samples) |
| **WAN Hop 2+ ICMP Loss** | **0.7%–2.0%** | 0.0% | **1.0%** (`hop5_isp_core`) | **1.0%** (`hop2_isp` & CF) | 0.0% (26.6–30.5 ms spikes) |
| **Sequential Downlink (`-s`)** | 98.63 Mbps / 48.7 ms | 265.74 Mbps / 40.4 ms | 191.45 Mbps / 40.9 ms | 396.02 Mbps / 61.6 ms | 284.01 Mbps / 40.7 ms |
| **Sequential Uplink (`-s`)** | 272.64 Mbps / **529.7 ms** | 279.12 Mbps / **450.9 ms** | 293.84 Mbps / **611.1 ms** | 254.54 Mbps / **195.5 ms** | 286.64 Mbps / **426.8 ms** |
| **Parallel UL+DL** | 54.99 Mbps / **945.4 ms** | 69.70 Mbps / **839.2 ms** | 90.80 Mbps / **1,024.4 ms** | 80.87 Mbps / **698.9 ms** | 147.25 Mbps / **843.1 ms** |
| **Downlink Collapse Under Load** | **-44%** | **-74%** | **-53%** | **-80%** | **-48%** |
| **TCP Out-of-Order (`rxooo` max)** | **69.0%** | **62.75%** | **62.75%** | **52.49%** | **54.81%** |
| **`netepochs` / `nw:connection`** | `data-stalls 4.00` | — | `data_stall=1`, `ratio=0.12` | `children_stall=7` | `children_stall=32`, `unsatisfied=2` |
| **WAN Enforced IPv4 MTU / IPv6** | MTU **1420** / No IPv6 | MTU **1420** / No IPv6 | MTU **1420** / No IPv6 | MTU **1420** / No IPv6 | MTU **1420** / No IPv6 |

- **Run 1:** [evidences/20261219_100842/EVIDENCE_REPORT.md](evidences/20261219_100842/EVIDENCE_REPORT.md)
- **Run 2:** [evidences/20261219_102527/EVIDENCE_REPORT.md](evidences/20261219_102527/EVIDENCE_REPORT.md)
- **Run 3:** [evidences/20261219_112925/EVIDENCE_REPORT.md](evidences/20261219_112925/EVIDENCE_REPORT.md)
- **Run 4 (+ `sysdiagnose` manifest):** [evidences/20261219_115451/EVIDENCE_REPORT.md](evidences/20261219_115451/EVIDENCE_REPORT.md) | [08_sysdiagnose_manifest.txt](evidences/20261219_115451/raw/08_sysdiagnose_manifest.txt)

---

## Key Findings

1. **Local Wi-Fi Is Consistently Healthy (`0.0%` Hop 1 loss, `txFail = 0`, `noroam`):**
   - Across `3,406` combined `airportd` LQM samples (`en0`, 802.11ax Ch 40 / 80 MHz, median RSSI `-39` to `-44 dBm`, `1200–1201 Mbps` active PHY rate), there were **zero transmit failures (`txFail = 0`)**, **0.0% ICMP loss** to `192.168.130.1` in every run, and `symptomsd:netepochs` explicitly logged `noroam` (no Wi-Fi roaming).
2. **Severe, Reproducible Uplink Bufferbloat (`699–1,024 ms`) Collapses Downlink by 44%–80%:**
   - Downlink alone is fast and low-latency (`191–396 Mbps`, `40.4–61.6 ms` / `974–1,485 RPM`), whereas uplink alone bloats to **`195.5–611.1 ms`**.
   - Whenever upload and download overlap, loaded latency explodes to **`698.9–1,024.4 ms`** (`58.6–85.8 RPM`), cutting downlink capacity by **44%–80%** and starving YouTube TCP/QUIC ACKs.
3. **Upstream ISP Loss, Heavy TCP Reordering (`52%–69%`), and Resolver/Socket Stalls:**
   - Packet loss starts **beyond** the UniFi gateway: **0.7%–2.0%** at Hop 2+ on Thursday, **1.0%** at `hop5_isp_core` (`118.23.168.145`) in Run 2, and **1.0%** at `hop2_isp` (`153.153.227.240`, `p95 = 18.95 ms`, `max = 29.28 ms`) + `1.1.1.1` even at idle in Run 3.
   - `symptomsd` recorded **52.5%–69.0% max TCP out-of-order bytes** in every capture; `com.apple.network:connection` logged **`resolver:children_stall` (`7` in Run 3, `32` in Run 4)**; and Run 4's Google probe showed initial **513.6–580.0 ms TTFB stalls** on both HTTP/3 and HTTP/2 before recovering on Run 2 (`70.2–92.1 ms`).
4. **IPv4-Only MAP-E (`ipxg`) + Enforced MTU `1420`:**
   - `scutil --nwi` reports `No IPv6` on the Wi-Fi VLAN, and `192.168.130.1` enforces **IPv4 MTU `1420`** (`frag needed and DF set (MTU 1420)`), forcing 100% of YouTube traffic over OCN's shared IPv4 MAP-E gateway (`153.134.219.38` / `p12459038-ipxg45201marunouchi.tokyo.ocn.ne.jp`).

---

## Recommended Fixes (Low / Zero Router CPU)

1. **Skip Wi-Fi AP/channel tuning** — Hop 1 Wi-Fi is verified clean (`0.0%` loss, `txFail = 0`, `noroam`).
2. **Eliminate Uplink Bufferbloat (Low CPU):**
   - Enable **upload-only shaping** on the UniFi gateway (Smart Queues with **Download = `0` / disabled** and **Upload = `~220–240 Mbps`**), or set a **per-client Wi-Fi upload limit** (`50–100 Mbps`) so background uploads stop collapsing downlink by 44%–80%.
3. **Bypass OCN IPv4 MAP-E Congestion & MTU `1420` Overhead (Zero CPU):**
   - Verify WAN port / ONU counters, IDS/IPS CPU load, and WAN MTU / MSS clamping (`1420` / `1380` vs OCN standard MAP-E `1460`).
   - Enable **native IPv6 (IPoE)** on the Wi-Fi VLAN if possible so YouTube (`youtube.com` / `googlevideo.com`) bypasses OCN's shared IPv4 MAP-E relay.
