# Office Wi-Fi & WAN Diagnostic Evidence Report

- **Generated (UTC):** `2026-12-19T01:28:41.004312+00:00`
- **Local Time:** `2026-12-19 10:25:27 +0900` | **macOS:** `27.3 (26C62)`
- **Client / Gateway:** `192.168.130.27` -> `192.168.130.1` (`No IPv6`)
- **Wi-Fi Radio:** `802.11ax`, Ch `40 (5GHz, 80MHz)`, Signal/Noise `-49 dBm / -90 dBm`, TX `286 Mbps`
- **Public IP / ISP PTR:** `153.134.219.38` (`p12459038-ipxg45201marunouchi.tokyo.ocn.ne.jp.`)
- **WAN Enforced MTU:** `1420` (1420B DF pass: `True`)

## 1. Multi-Hop Packet Loss & Latency (Wi-Fi Hop 1 vs ISP Hop 2+)

| Phase | Hop | IP | RX/TX | Loss % | Min ms | p50 ms | p95 ms | Max ms |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| idle | `hop1_gw_wifi` | `192.168.130.1` | 100/100 | **0.0%** | 1.79 | 2.59 | 3.35 | 3.69 |
| idle | `hop2_isp` | `153.153.227.240` | 100/100 | **0.0%** | 3.86 | 4.65 | 5.81 | 6.91 |
| idle | `hop5_isp_core` | `118.23.168.145` | 100/100 | **0.0%** | 5.17 | 6.24 | 7.55 | 9.38 |
| idle | `ggc_youtube` | `142.251.80.229` | 100/100 | **0.0%** | 5.18 | 6.48 | 7.84 | 8.98 |
| idle | `cloudflare` | `1.1.1.1` | 100/100 | **0.0%** | 5.85 | 7.11 | 8.24 | 9.85 |
| loaded | `hop1_gw_wifi` | `192.168.130.1` | 100/100 | **0.0%** | 1.76 | 2.78 | 3.82 | 6.21 |
| loaded | `hop2_isp` | `153.153.227.240` | 100/100 | **0.0%** | 3.58 | 4.54 | 5.64 | 18.52 |
| loaded | `hop5_isp_core` | `118.23.168.145` | 99/100 | **1.0%** | 5.12 | 6.16 | 7.4 | 12.28 |
| loaded | `ggc_youtube` | `142.251.80.229` | 100/100 | **0.0%** | 5.21 | 6.59 | 7.42 | 18.36 |
| loaded | `cloudflare` | `1.1.1.1` | 100/100 | **0.0%** | 5.86 | 7.0 | 8.57 | 18.38 |

![Multi-Hop Loss and Latency](charts/multihop_rtt_loss.png)

## 2. Bufferbloat (`networkQuality` Parallel vs Sequential)

| Mode | Downlink Mbps | Uplink Mbps | Base RTT ms | Loaded Responsiveness (RPM / ms) |
| :--- | :---: | :---: | :---: | :---: |
| Parallel (UL+DL) | 90.8 | 215.24 | 16.0 | **58.6 RPM (1024.4 ms)** |
| Sequential (DL / UL) | 191.45 | 293.84 | 23.58 | DL: 1468.0 RPM (40.9 ms) / UL: **98.2 RPM (611.1 ms)** |

![Bufferbloat Throughput Collapse and Loaded Latency](charts/bufferbloat_rpm.png)

## 3. HTTP/2 vs HTTP/3 Probe (10 MB Bounded IPv4)

| Target | Proto | Run | HTTP | Speed Mbps | TTFB ms | Total s |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| google_dl | h2 | 1 | 206 | 80.18 | 244.7 | 1.05 |
| google_dl | h3 | 1 | 206 | 168.41 | 80.3 | 0.5 |
| cloudflare | h2 | 1 | 200 | 203.28 | 71.6 | 0.41 |
| google_dl | h2 | 2 | 206 | 159.07 | 107.0 | 0.53 |
| google_dl | h3 | 2 | 206 | 120.14 | 76.9 | 0.7 |
| cloudflare | h2 | 2 | 200 | 176.36 | 60.4 | 0.48 |

## 4. macOS TCP Stall/OOO vs Wi-Fi L2 LQM Correlation

- **Window (`30m`):** Wi-Fi LQM samples=`353`, total `txFail=0`, median RSSI=`-41 dBm` | TCP max OOO=`62.75%`, max problem ratio=`0.12`, data stalls=`1`.

| Timestamp | TCP RX MB | TCP OOO % | Prob Ratio | Retx | Wi-Fi RSSI | Wi-Fi TX Mbps | Wi-Fi txFail |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-12-19 10:26:41` | 75.13 | **17.37%** | 0.01 | 12910 | -44 | 1201.0 | 0 |
| `2026-12-19 10:26:43` | 97.99 | **27.26%** | 0.01 | 1060451 | -44 | 1201.0 | 0 |
| `2026-12-19 10:26:45` | 129.60 | **41.45%** | 0.01 | 1580150 | -45 | 1201.0 | 0 |
| `2026-12-19 10:26:47` | 20.73 | **50.6%** | 0.05 | 5901 | -45 | 1201.0 | 0 |
| `2026-12-19 10:26:49` | 76.11 | **39.51%** | 0.03 | 4844 | -45 | 1201.0 | 0 |
| `2026-12-19 10:26:51` | 115.88 | **50.86%** | 0.02 | 8948 | -43 | 1201.0 | 0 |
| `2026-12-19 10:26:53` | 3.49 | **12.35%** | 0.02 | 22628 | -43 | 1201.0 | 0 |
| `2026-12-19 10:26:55` | 3.71 | **11.61%** | 0.02 | 44516 | -42 | 1201.0 | 0 |

![TCP Out-of-Order vs Wi-Fi L2 Quality](charts/tcp_ooo_vs_wifi.png)

## 5. Raw Evidence Files (`raw/`)

- `raw/01_wifi_baseline.txt` (4015 bytes)
- `raw/02_mtu_mape_proof.txt` (5611 bytes)
- `raw/03_multihop_loss.csv` (848 bytes)
- `raw/03_multihop_loss.json` (4591 bytes)
- `raw/04_nq_parallel.json` (11529 bytes)
- `raw/04_nq_sequential.json` (16826 bytes)
- `raw/05_h2_vs_h3.csv` (741 bytes)
- `raw/06_stall_correlation.json` (11911 bytes)
- `raw/run_status.txt` (173 bytes)
