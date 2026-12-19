# Office Wi-Fi & WAN Diagnostic Evidence Report

- **Generated (UTC):** `2026-12-19T02:31:23.104010+00:00`
- **Local Time:** `2026-12-19 11:29:25 +0900` | **macOS:** `27.3 (26C62)`
- **Client / Gateway:** `192.168.130.27` -> `192.168.130.1` (`No IPv6`)
- **Wi-Fi Radio:** `802.11ax`, Ch `40 (5GHz, 80MHz)`, Signal/Noise `-47 dBm / -90 dBm`, TX `1200 Mbps`
- **Public IP / ISP PTR:** `153.134.219.38` (`p12459038-ipxg45201marunouchi.tokyo.ocn.ne.jp.`)
- **WAN Enforced MTU:** `1420` (1420B DF pass: `True`)

## 1. Multi-Hop Packet Loss & Latency (Wi-Fi Hop 1 vs ISP Hop 2+)

| Phase | Hop | IP | RX/TX | Loss % | Min ms | p50 ms | p95 ms | Max ms |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| idle | `hop1_gw_wifi` | `192.168.130.1` | 100/100 | **0.0%** | 1.42 | 2.65 | 7.58 | 9.1 |
| idle | `hop2_isp` | `153.153.227.240` | 99/100 | **1.0%** | 3.71 | 4.69 | 18.95 | 29.28 |
| idle | `hop5_isp_core` | `118.23.168.145` | 100/100 | **0.0%** | 4.91 | 6.16 | 12.55 | 14.76 |
| idle | `ggc_youtube` | `142.251.80.229` | 100/100 | **0.0%** | 5.29 | 6.54 | 12.15 | 16.69 |
| idle | `cloudflare` | `1.1.1.1` | 99/100 | **1.0%** | 5.59 | 7.02 | 13.44 | 16.26 |
| loaded | `hop1_gw_wifi` | `192.168.130.1` | 100/100 | **0.0%** | 1.48 | 2.66 | 7.64 | 11.67 |
| loaded | `hop2_isp` | `153.153.227.240` | 100/100 | **0.0%** | 3.58 | 4.87 | 23.17 | 26.83 |
| loaded | `hop5_isp_core` | `118.23.168.145` | 100/100 | **0.0%** | 5.14 | 6.3 | 13.96 | 17.34 |
| loaded | `ggc_youtube` | `142.251.80.229` | 100/100 | **0.0%** | 5.2 | 6.65 | 13.63 | 16.28 |
| loaded | `cloudflare` | `1.1.1.1` | 100/100 | **0.0%** | 5.8 | 7.02 | 13.18 | 17.59 |

![Multi-Hop Loss and Latency](charts/multihop_rtt_loss.png)

## 2. Bufferbloat (`networkQuality` Parallel vs Sequential)

| Mode | Downlink Mbps | Uplink Mbps | Base RTT ms | Loaded Responsiveness (RPM / ms) |
| :--- | :---: | :---: | :---: | :---: |
| Parallel (UL+DL) | 80.87 | 252.19 | 15.54 | **85.8 RPM (698.9 ms)** |
| Sequential (DL / UL) | 396.02 | 254.54 | 21.42 | DL: 973.8 RPM (61.6 ms) / UL: **307.0 RPM (195.5 ms)** |

![Bufferbloat Throughput Collapse and Loaded Latency](charts/bufferbloat_rpm.png)

## 3. HTTP/2 vs HTTP/3 Probe (10 MB Bounded IPv4)

| Target | Proto | Run | HTTP | Speed Mbps | TTFB ms | Total s |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| google_dl | h2 | 1 | 206 | 156.61 | 202.8 | 0.54 |
| google_dl | h3 | 1 | 206 | 186.62 | 81.2 | 0.45 |
| cloudflare | h2 | 1 | 200 | 207.48 | 69.2 | 0.4 |
| google_dl | h2 | 2 | 206 | 188.33 | 109.1 | 0.45 |
| google_dl | h3 | 2 | 206 | 181.07 | 79.9 | 0.46 |
| cloudflare | h2 | 2 | 200 | 227.27 | 65.9 | 0.37 |

## 4. macOS TCP Stall/OOO vs Wi-Fi L2 LQM Correlation

- **Window (`30m`):** Wi-Fi LQM samples=`354`, total `txFail=0`, median RSSI=`-43 dBm` | TCP max OOO=`52.49%`, max problem ratio=`0.0`, data stalls=`0`.

| Timestamp | TCP RX MB | TCP OOO % | Prob Ratio | Retx | Wi-Fi RSSI | Wi-Fi TX Mbps | Wi-Fi txFail |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-12-19 11:22:31` | 0.08 | **0.0%** | 0.0 | 2750 | -41 | 1201.0 | 0 |
| `2026-12-19 11:22:36` | 0.09 | **0.0%** | 0.0 | 2750 | -40 | 1201.0 | 0 |
| `2026-12-19 11:22:41` | 0.09 | **0.0%** | 0.0 | 2750 | -44 | 1201.0 | 0 |
| `2026-12-19 11:29:51` | 12.74 | **45.34%** | 0.0 | 1368 | -44 | 258.1 | 0 |
| `2026-12-19 11:29:56` | 74.90 | **22.11%** | 0.0 | 1368 | -44 | 286.8 | 0 |
| `2026-12-19 11:30:01` | 80.17 | **20.66%** | 0.0 | 1368 | -43 | 1201.0 | 0 |
| `2026-12-19 11:30:06` | 95.96 | **17.26%** | 0.0 | 1368 | -44 | 258.1 | 0 |
| `2026-12-19 11:30:11` | 108.59 | **16.02%** | 0.0 | 1368 | -44 | 286.8 | 0 |

![TCP Out-of-Order vs Wi-Fi L2 Quality](charts/tcp_ooo_vs_wifi.png)

## 5. `netepochs`, `com.apple.network:connection` & `SystemConfiguration`

- **Window (`15m`):** `netepochs` lines=`101` (LQM transitions=`6`), `com.apple.network:connection` lines=`38493` (transports=`{'quic': 509, 'tcp': 3010}`, notable=`{'resolver:children_stall': 7}`), `SystemConfiguration` lines=`0`.
- **Top `com.apple.network:connection` events:** `path:start`=3404, `path:satisfied`=3404, `flow:changed_viability`=3303, `flow:start_connect`=2241, `flow:child_finish_connect`=2181, `client:connection_idle`=1505, `client:connection_reused`=1500, `flow:finish_transport`=1135
- **netepochs filter:** `2026-12-19 11:30:11 Loaded LQM filters on iftype 3: rssiEMA: -43.72, snrEMA: 34.47, txRateEMA: 508.45, rxRateEMA: 1199.99, limUL: 0, limDL: 0, stallMetric: 265075.36, oldLqm: 50, newLqm: 100, loadedLqm: 100, state: 0, re`
- **netepochs filter:** `2026-12-19 11:30:16 Loaded LQM filters on iftype 3: rssiEMA: -43.86, snrEMA: 34.23, txRateEMA: 397.23, rxRateEMA: 1200.00, limUL: 0, limDL: 0, stallMetric: 265075.36, oldLqm: 100, newLqm: 50, loadedLqm: 100, state: 1, re`
- **netepochs filter:** `2026-12-19 11:30:27 Loaded LQM filters on iftype 3: rssiEMA: -43.21, snrEMA: 34.06, txRateEMA: 710.81, rxRateEMA: 1200.00, limUL: 0, limDL: 0, stallMetric: 265075.36, oldLqm: 50, newLqm: 100, loadedLqm: 100, state: 0, re`
- **network anomaly:** `2026-12-19 11:30:40.562 Df networkQuality[5096:1eb6d] [com.apple.network:connection] [C317.1 Hostname#db0b1bce:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`
- **network anomaly:** `2026-12-19 11:30:40.901 Df networkQuality[5096:1eb60] [com.apple.network:connection] [C321.1 Hostname#db0b1bce:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`
- **network anomaly:** `2026-12-19 11:30:41.162 Df networkQuality[5096:1eb74] [com.apple.network:connection] [C325.1 Hostname#db0b1bce:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`
- **network anomaly:** `2026-12-19 11:30:42.502 Df networkQuality[5096:1eb6d] [com.apple.network:connection] [C337.1 Hostname#db0b1bce:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`
- **network anomaly:** `2026-12-19 11:30:43.339 Df networkQuality[5096:1eb6d] [com.apple.network:connection] [C350.1 Hostname#db0b1bce:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`

## 6. Raw Evidence Files (`raw/`)

- `raw/01_wifi_baseline.txt` (4016 bytes)
- `raw/02_mtu_mape_proof.txt` (5587 bytes)
- `raw/03_multihop_loss.csv` (862 bytes)
- `raw/03_multihop_loss.json` (4606 bytes)
- `raw/04_nq_parallel.json` (13313 bytes)
- `raw/04_nq_sequential.json` (20228 bytes)
- `raw/05_h2_vs_h3.csv` (741 bytes)
- `raw/06_stall_correlation.json` (11595 bytes)
- `raw/09_netepochs_nw_sysconfig.json` (9869 bytes)
- `raw/run_status.txt` (183 bytes)
