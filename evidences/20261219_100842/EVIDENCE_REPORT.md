# Office Wi-Fi & WAN Diagnostic Evidence Report

- **Generated (UTC):** `2026-12-19T01:15:48.802660+00:00`
- **Local Time:** `2026-12-19 10:08:42 +0900` | **macOS:** `27.3 (26C62)`
- **Client / Gateway:** `192.168.130.27` -> `192.168.130.1` (`No IPv6`)
- **Wi-Fi Radio:** `802.11ax`, Ch `40 (5GHz, 80MHz)`, Signal/Noise `-47 dBm / -89 dBm`, TX `1200 Mbps`
- **Public IP / ISP PTR:** `153.134.219.38` (`p12459038-ipxg45201marunouchi.tokyo.ocn.ne.jp.`)
- **WAN Enforced MTU:** `1420` (1420B DF pass: `True`)

## 1. Multi-Hop Packet Loss & Latency (Wi-Fi Hop 1 vs ISP Hop 2+)

| Phase | Hop | IP | RX/TX | Loss % | Min ms | p50 ms | p95 ms | Max ms |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| idle | `hop1_gw_wifi` | `192.168.130.1` | 100/100 | **0.0%** | 1.88 | 2.85 | 3.59 | 4.1 |
| idle | `hop2_isp` | `153.153.227.240` | 100/100 | **0.0%** | 3.57 | 4.73 | 5.48 | 7.7 |
| idle | `hop5_isp_core` | `122.28.104.53` | 100/100 | **0.0%** | 5.03 | 6.21 | 7.22 | 10.3 |
| idle | `ggc_youtube` | `142.251.80.229` | 100/100 | **0.0%** | 5.21 | 6.5 | 7.29 | 10.01 |
| idle | `cloudflare` | `1.1.1.1` | 100/100 | **0.0%** | 5.99 | 7.08 | 8.15 | 10.4 |
| loaded | `hop1_gw_wifi` | `192.168.130.1` | 100/100 | **0.0%** | 1.78 | 2.75 | 3.73 | 5.82 |
| loaded | `hop2_isp` | `153.153.227.240` | 100/100 | **0.0%** | 3.63 | 4.72 | 5.84 | 12.89 |
| loaded | `hop5_isp_core` | `122.28.104.53` | 100/100 | **0.0%** | 4.97 | 6.22 | 7.49 | 13.19 |
| loaded | `ggc_youtube` | `142.251.80.229` | 100/100 | **0.0%** | 5.14 | 6.41 | 7.15 | 12.85 |
| loaded | `cloudflare` | `1.1.1.1` | 100/100 | **0.0%** | 5.83 | 6.94 | 7.75 | 12.55 |

![Multi-Hop Loss and Latency](charts/multihop_rtt_loss.png)

## 2. Bufferbloat (`networkQuality` Parallel vs Sequential)

| Mode | Downlink Mbps | Uplink Mbps | Base RTT ms | Loaded Responsiveness (RPM / ms) |
| :--- | :---: | :---: | :---: | :---: |
| Parallel (UL+DL) | 69.7 | 219.67 | 15.37 | **71.5 RPM (839.2 ms)** |
| Sequential (DL / UL) | 265.74 | 279.12 | 18.31 | DL: 1485.0 RPM (40.4 ms) / UL: **133.1 RPM (450.9 ms)** |

![Bufferbloat Throughput Collapse and Loaded Latency](charts/bufferbloat_rpm.png)

## 3. HTTP/2 vs HTTP/3 Probe (10 MB Bounded IPv4)

| Target | Proto | Run | HTTP | Speed Mbps | TTFB ms | Total s |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| google_dl | h2 | 1 | 206 | 114.82 | 280.6 | 0.73 |
| google_dl | h3 | 1 | 206 | 182.37 | 72.7 | 0.46 |
| cloudflare | h2 | 1 | 200 | 192.38 | 76.2 | 0.44 |
| google_dl | h2 | 2 | 206 | 191.16 | 79.0 | 0.44 |
| google_dl | h3 | 2 | 206 | 183.24 | 77.7 | 0.46 |
| cloudflare | h2 | 2 | 200 | 216.92 | 88.5 | 0.39 |

## 4. macOS TCP Stall/OOO vs Wi-Fi L2 LQM Correlation

- **Window (`30m`):** Wi-Fi LQM samples=`187`, total `txFail=0`, median RSSI=`-39 dBm` | TCP max OOO=`62.75%`, max problem ratio=`0.01`, data stalls=`0`.

| Timestamp | TCP RX MB | TCP OOO % | Prob Ratio | Retx | Wi-Fi RSSI | Wi-Fi TX Mbps | Wi-Fi txFail |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-12-19 10:05:08` | 0.34 | **0.54%** | 0.0 | 1368 | -39 | 1201.0 | 0 |
| `2026-12-19 10:05:13` | 0.27 | **0.69%** | 0.0 | 1368 | -39 | 1201.0 | 0 |
| `2026-12-19 10:08:18` | 107.30 | **5.41%** | 0.0 | 0 | -43 | 1201.0 | 0 |
| `2026-12-19 10:09:38` | 7.83 | **0.0%** | 0.0 | 6840 | -40 | 1201.0 | 0 |
| `2026-12-19 10:09:43` | 61.89 | **0.0%** | 0.0 | 50616 | -40 | 1201.0 | 0 |
| `2026-12-19 10:09:48` | 100.93 | **0.0%** | 0.0 | 72698 | -39 | 1201.0 | 0 |
| `2026-12-19 10:09:53` | 130.34 | **0.0%** | 0.0 | 94586 | -39 | 1201.0 | 0 |
| `2026-12-19 10:09:58` | 189.20 | **12.5%** | 0.0 | 1672576 | -40 | 1201.0 | 0 |

![TCP Out-of-Order vs Wi-Fi L2 Quality](charts/tcp_ooo_vs_wifi.png)

## 5. Raw Evidence Files (`raw/`)

- `raw/01_wifi_baseline.txt` (4016 bytes)
- `raw/02_mtu_mape_proof.txt` (5607 bytes)
- `raw/03_multihop_loss.csv` (846 bytes)
- `raw/03_multihop_loss.json` (4589 bytes)
- `raw/04_nq_parallel.json` (11712 bytes)
- `raw/04_nq_sequential.json` (19142 bytes)
- `raw/05_h2_vs_h3.csv` (741 bytes)
- `raw/06_stall_correlation.json` (11520 bytes)
- `raw/run_status.txt` (173 bytes)
