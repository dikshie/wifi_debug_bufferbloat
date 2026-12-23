# Office Wi-Fi & WAN Diagnostic Evidence Report

- **Generated (UTC):** `2026-12-23T07:07:45.648857+00:00`
- **Local Time:** `2026-12-23 16:03:22 +0900` | **macOS:** `27.3.1 (26C91)`
- **Client / Gateway:** `192.168.130.34` -> `192.168.130.1` (`No IPv6`)
- **Wi-Fi Radio:** `802.11ax`, Ch `40 (5GHz, 80MHz)`, Signal/Noise `-45 dBm / -89 dBm`, TX `1200 Mbps`
- **Public IP / ISP PTR:** `153.134.219.38` (`p12459038-ipxg45201marunouchi.tokyo.ocn.ne.jp.`)
- **WAN Enforced MTU:** `1420` (1420B DF pass: `True`)

## 1. Multi-Hop Packet Loss & Latency (Wi-Fi Hop 1 vs ISP Hop 2+)

| Phase | Hop | IP | RX/TX | Loss % | Min ms | p50 ms | p95 ms | Max ms |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| idle | `hop1_gw_wifi` | `192.168.130.1` | 100/100 | **0.0%** | 1.55 | 2.45 | 3.81 | 7.02 |
| idle | `hop2_isp` | `153.153.227.240` | 100/100 | **0.0%** | 3.83 | 13.65 | 22.8 | 30.7 |
| idle | `hop5_isp_core` | `122.1.245.213` | 100/100 | **0.0%** | 6.07 | 14.35 | 24.24 | 30.02 |
| idle | `ggc_youtube` | `142.251.80.229` | 100/100 | **0.0%** | 5.74 | 15.12 | 24.69 | 31.16 |
| idle | `cloudflare` | `1.1.1.1` | 100/100 | **0.0%** | 6.71 | 15.96 | 24.82 | 31.3 |
| loaded | `hop1_gw_wifi` | `192.168.130.1` | 100/100 | **0.0%** | 1.7 | 2.43 | 3.81 | 5.5 |
| loaded | `hop2_isp` | `153.153.227.240` | 100/100 | **0.0%** | 5.59 | 15.93 | 28.83 | 29.63 |
| loaded | `hop5_isp_core` | `122.1.245.213` | 100/100 | **0.0%** | 6.84 | 17.26 | 29.71 | 32.07 |
| loaded | `ggc_youtube` | `142.251.80.229` | 100/100 | **0.0%** | 6.47 | 17.47 | 30.2 | 33.12 |
| loaded | `cloudflare` | `1.1.1.1` | 100/100 | **0.0%** | 6.99 | 18.24 | 31.0 | 37.38 |

![Multi-Hop Loss and Latency](charts/multihop_rtt_loss.png)

## 2. Bufferbloat (`networkQuality` Parallel vs Sequential)

| Mode | Downlink Mbps | Uplink Mbps | Base RTT ms | Loaded Responsiveness (RPM / ms) |
| :--- | :---: | :---: | :---: | :---: |
| Parallel (UL+DL) | 107.7 | 211.23 | 31.86 | **170.1 RPM (352.8 ms)** |
| Sequential (DL / UL) | 121.79 | 210.93 | 29.31 | DL: 358.2 RPM (167.5 ms) / UL: **178.9 RPM (335.5 ms)** |

![Bufferbloat Throughput Collapse and Loaded Latency](charts/bufferbloat_rpm.png)

## 3. HTTP/2 vs HTTP/3 Probe (10 MB Bounded IPv4)

| Target | Proto | Run | HTTP | Speed Mbps | TTFB ms | Total s |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| google_dl | h2 | 1 | 206 | 59.97 | 182.6 | 1.4 |
| google_dl | h3 | 1 | 206 | 73.43 | 162.1 | 1.14 |
| cloudflare | h2 | 1 | 200 | 61.48 | 198.0 | 1.36 |
| google_dl | h2 | 2 | 206 | 64.4 | 176.7 | 1.3 |
| google_dl | h3 | 2 | 206 | 77.97 | 143.8 | 1.08 |
| cloudflare | h2 | 2 | 200 | 61.84 | 126.6 | 1.36 |

## 4. macOS TCP Stall/OOO vs Wi-Fi L2 LQM Correlation

- **Window (`30m`):** Wi-Fi LQM samples=`62`, total `txFail=0`, median RSSI=`-44 dBm` | TCP max OOO=`73.37%`, max problem ratio=`0.17`, data stalls=`0`.

| Timestamp | TCP RX MB | TCP OOO % | Prob Ratio | Retx | Wi-Fi RSSI | Wi-Fi TX Mbps | Wi-Fi txFail |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-12-23 16:04:43` | 158.09 | **73.37%** | 0.01 | 9918 | -42 | 1201.0 | 0 |
| `2026-12-23 16:04:45` | 187.48 | **72.16%** | 0.01 | 11331 | -43 | 1080.9 | 0 |
| `2026-12-23 16:04:47` | 211.97 | **72.81%** | 0.01 | 10701 | -43 | 1080.9 | 0 |
| `2026-12-23 16:04:49` | 238.70 | **72.32%** | 0.01 | 12761 | -43 | 1080.9 | 0 |
| `2026-12-23 16:04:51` | 1.88 | **8.04%** | 0.01 | 383639 | -43 | 1080.9 | 0 |
| `2026-12-23 16:04:53` | 2.11 | **7.18%** | 0.01 | 706811 | -43 | 1080.9 | 0 |
| `2026-12-23 16:04:55` | 2.33 | **6.5%** | 0.01 | 772569 | -44 | 1080.9 | 0 |
| `2026-12-23 16:04:57` | 2.54 | **5.97%** | 0.01 | 2189390 | -44 | 1080.9 | 0 |

![TCP Out-of-Order vs Wi-Fi L2 Quality](charts/tcp_ooo_vs_wifi.png)

## 5. `netepochs`, `com.apple.network:connection` & `SystemConfiguration`

- **Window (`15m`):** `netepochs` lines=`128` (LQM transitions=`5`), `com.apple.network:connection` lines=`43180` (transports=`{'quic': 110, 'tcp': 3820}`, notable=`{'path:unsatisfied': 2, 'resolver:children_stall': 2}`), `SystemConfiguration` lines=`1`.
- **Top `com.apple.network:connection` events:** `path:start`=3915, `path:satisfied`=3913, `flow:changed_viability`=3838, `flow:start_connect`=2601, `flow:child_finish_connect`=2558, `flow:receive_nexus`=1306, `flow:finish_transport`=1296, `flow:start_child`=1293
- **netepochs filter:** `2026-12-23 16:02:12 Loaded LQM filters on iftype 3: rssiEMA: -43.36, snrEMA: 8.11, txRateEMA: 276.32, rxRateEMA: 290.61, limUL: 0, limDL: 0, stallMetric: 291582.90, oldLqm: -1, newLqm: 100, loadedLqm: 100, state: 0, rest`
- **netepochs filter:** `2026-12-23 16:03:47 Loaded LQM filters on iftype 3: rssiEMA: -42.93, snrEMA: 33.62, txRateEMA: 512.68, rxRateEMA: 1184.95, limUL: 0, limDL: 0, stallMetric: 291582.90, oldLqm: 100, newLqm: 50, loadedLqm: 100, state: 1, re`
- **netepochs filter:** `2026-12-23 16:04:22 Loaded LQM filters on iftype 3: rssiEMA: -44.19, snrEMA: 34.43, txRateEMA: 344.90, rxRateEMA: 1169.88, limUL: 0, limDL: 0, stallMetric: 291582.90, oldLqm: 50, newLqm: 100, loadedLqm: 100, state: 0, re`
- **network anomaly:** `2026-12-23 15:58:58.957 Df WeatherWidget[920:4286d] [com.apple.network:connection] [C32.1.1.1.1.1 2403:300:a0e:2000::161.443 failed path (unsatisfied (No network route), ipv4, dns)] event: null:null @0.002s`
- **network anomaly:** `2026-12-23 15:58:58.957 Df WeatherWidget[920:4286d] [com.apple.network:connection] [C32.1.1.1.1.2 2403:300:a0e:2000::251.443 waiting path (unsatisfied (No network route), ipv4, dns)] event: path:unsatisfied @0.002s, uuid`
- **network anomaly:** `2026-12-23 15:58:58.957 Df WeatherWidget[920:4286d] [com.apple.network:connection] [C32.1.1.1.1.2 2403:300:a0e:2000::251.443 failed path (unsatisfied (No network route), ipv4, dns)] event: null:null @0.002s`
- **network anomaly:** `2026-12-23 16:04:31.719 Df networkQuality[5235:438ee] [com.apple.network:connection] [C283.1 Hostname#62a43e62:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`
- **network anomaly:** `2026-12-23 16:04:39.617 Df networkQuality[5237:439e8] [com.apple.network:connection] [C77.1 Hostname#b8dc4aca:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: go`

## 6. Raw Evidence Files (`raw/`)

- `raw/01_wifi_baseline.txt` (4018 bytes)
- `raw/02_mtu_mape_proof.txt` (5642 bytes)
- `raw/03_multihop_loss.csv` (863 bytes)
- `raw/03_multihop_loss.json` (4605 bytes)
- `raw/04_nq_parallel.json` (12011 bytes)
- `raw/04_nq_sequential.json` (30628 bytes)
- `raw/05_h2_vs_h3.csv` (735 bytes)
- `raw/06_stall_correlation.json` (11640 bytes)
- `raw/08_sysdiagnose_manifest.txt` (213 bytes)
- `raw/09_netepochs_nw_sysconfig.json` (10403 bytes)
- `raw/run_status.txt` (204 bytes)
