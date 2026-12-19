# Office Wi-Fi & WAN Diagnostic Evidence Report

- **Generated (UTC):** `2026-12-19T03:03:13.434792+00:00`
- **Local Time:** `2026-12-19 11:54:51 +0900` | **macOS:** `27.3 (26C62)`
- **Client / Gateway:** `192.168.130.27` -> `192.168.130.1` (`No IPv6`)
- **Wi-Fi Radio:** `802.11ax`, Ch `40 (5GHz, 80MHz)`, Signal/Noise `-47 dBm / -89 dBm`, TX `1200 Mbps`
- **Public IP / ISP PTR:** `153.134.219.38` (`p12459038-ipxg45201marunouchi.tokyo.ocn.ne.jp.`)
- **WAN Enforced MTU:** `1420` (1420B DF pass: `True`)

## 1. Multi-Hop Packet Loss & Latency (Wi-Fi Hop 1 vs ISP Hop 2+)

| Phase | Hop | IP | RX/TX | Loss % | Min ms | p50 ms | p95 ms | Max ms |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| idle | `hop1_gw_wifi` | `192.168.130.1` | 100/100 | **0.0%** | 1.79 | 2.59 | 4.38 | 10.45 |
| idle | `hop2_isp` | `153.153.227.240` | 100/100 | **0.0%** | 3.55 | 4.59 | 6.13 | 13.45 |
| idle | `hop5_isp_core` | `122.1.245.213` | 100/100 | **0.0%** | 4.74 | 6.14 | 7.25 | 14.44 |
| idle | `ggc_youtube` | `142.251.80.229` | 100/100 | **0.0%** | 5.09 | 6.37 | 9.3 | 26.56 |
| idle | `cloudflare` | `1.1.1.1` | 100/100 | **0.0%** | 5.71 | 6.96 | 8.78 | 30.5 |
| loaded | `hop1_gw_wifi` | `192.168.130.1` | 100/100 | **0.0%** | 1.64 | 2.64 | 3.94 | 5.49 |
| loaded | `hop2_isp` | `153.153.227.240` | 100/100 | **0.0%** | 3.42 | 4.7 | 5.67 | 6.81 |
| loaded | `hop5_isp_core` | `122.1.245.213` | 100/100 | **0.0%** | 4.67 | 6.06 | 7.38 | 9.03 |
| loaded | `ggc_youtube` | `142.251.80.229` | 100/100 | **0.0%** | 5.31 | 6.47 | 7.39 | 18.08 |
| loaded | `cloudflare` | `1.1.1.1` | 100/100 | **0.0%** | 5.82 | 6.81 | 8.58 | 21.4 |

![Multi-Hop Loss and Latency](charts/multihop_rtt_loss.png)

## 2. Bufferbloat (`networkQuality` Parallel vs Sequential)

| Mode | Downlink Mbps | Uplink Mbps | Base RTT ms | Loaded Responsiveness (RPM / ms) |
| :--- | :---: | :---: | :---: | :---: |
| Parallel (UL+DL) | 147.25 | 223.32 | 16.03 | **71.2 RPM (843.1 ms)** |
| Sequential (DL / UL) | 284.01 | 286.64 | 23.64 | DL: 1473.8 RPM (40.7 ms) / UL: **140.6 RPM (426.8 ms)** |

![Bufferbloat Throughput Collapse and Loaded Latency](charts/bufferbloat_rpm.png)

## 3. HTTP/2 vs HTTP/3 Probe (10 MB Bounded IPv4)

| Target | Proto | Run | HTTP | Speed Mbps | TTFB ms | Total s |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| google_dl | h2 | 1 | 206 | 71.03 | 580.0 | 1.18 |
| google_dl | h3 | 1 | 206 | 63.68 | 513.6 | 1.32 |
| cloudflare | h2 | 1 | 200 | 190.13 | 92.5 | 0.44 |
| google_dl | h2 | 2 | 206 | 201.65 | 92.1 | 0.42 |
| google_dl | h3 | 2 | 206 | 189.75 | 70.2 | 0.44 |
| cloudflare | h2 | 2 | 200 | 216.96 | 66.6 | 0.39 |

## 4. macOS TCP Stall/OOO vs Wi-Fi L2 LQM Correlation

- **Window (`30m`):** Wi-Fi LQM samples=`358`, total `txFail=0`, median RSSI=`-43 dBm` | TCP max OOO=`54.81%`, max problem ratio=`0.0`, data stalls=`0`.

| Timestamp | TCP RX MB | TCP OOO % | Prob Ratio | Retx | Wi-Fi RSSI | Wi-Fi TX Mbps | Wi-Fi txFail |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-12-19 11:33:56` | 0.20 | **0.0%** | 0.0 | 1368 | -43 | 1201.0 | 0 |
| `2026-12-19 11:34:01` | 0.21 | **0.0%** | 0.0 | 1368 | -43 | 1201.0 | 0 |
| `2026-12-19 11:49:46` | 0.10 | **1.2%** | 0.0 | 589 | -43 | 286.8 | 0 |
| `2026-12-19 11:49:51` | 0.10 | **1.2%** | 0.0 | 589 | -43 | 1201.0 | 0 |
| `2026-12-19 11:49:56` | 0.10 | **1.26%** | 0.0 | 589 | -44 | 1201.0 | 0 |
| `2026-12-19 11:50:01` | 0.09 | **0.0%** | 0.0 | 589 | -43 | 286.8 | 0 |
| `2026-12-19 11:50:06` | 0.09 | **0.0%** | 0.0 | 589 | -43 | 1201.0 | 0 |
| `2026-12-19 11:50:11` | 0.09 | **0.0%** | 0.0 | 589 | -44 | 1201.0 | 0 |

![TCP Out-of-Order vs Wi-Fi L2 Quality](charts/tcp_ooo_vs_wifi.png)

## 5. `netepochs`, `com.apple.network:connection` & `SystemConfiguration`

- **Window (`15m`):** `netepochs` lines=`68` (LQM transitions=`4`), `com.apple.network:connection` lines=`33558` (transports=`{'quic': 58, 'tcp': 3003}`, notable=`{'path:unsatisfied': 2, 'resolver:children_stall': 32}`), `SystemConfiguration` lines=`0`.
- **Top `com.apple.network:connection` events:** `path:start`=3084, `path:satisfied`=3082, `flow:changed_viability`=3001, `flow:start_connect`=2045, `flow:child_finish_connect`=2002, `flow:start_child`=1022, `resolver:start_dns`=1019, `resolver:receive_dns`=1018
- **netepochs filter:** `2026-12-19 11:46:03 Loaded LQM filters on iftype 3: rssiEMA: -41.40, snrEMA: 34.50, txRateEMA: 1198.88, rxRateEMA: 1200.00, limUL: 0, limDL: 0, stallMetric: 265075.36, oldLqm: 50, newLqm: 100, loadedLqm: 100, state: 0, r`
- **netepochs filter:** `2026-12-19 11:55:09 Loaded LQM filters on iftype 3: rssiEMA: -45.82, snrEMA: 34.49, txRateEMA: 552.85, rxRateEMA: 1200.00, limUL: 0, limDL: 0, stallMetric: 265075.36, oldLqm: 100, newLqm: 50, loadedLqm: 100, state: 1, re`
- **netepochs filter:** `2026-12-19 11:55:43 Loaded LQM filters on iftype 3: rssiEMA: -45.04, snrEMA: 32.45, txRateEMA: 290.17, rxRateEMA: 1200.00, limUL: 0, limDL: 0, stallMetric: 265075.36, oldLqm: 50, newLqm: 100, loadedLqm: 100, state: 0, re`
- **network anomaly:** `2026-12-19 11:56:07.910 Df networkQuality[5505:2359b] [com.apple.network:connection] [C367.1 Hostname#fb4f95c5:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`
- **network anomaly:** `2026-12-19 11:56:07.954 Df networkQuality[5505:23590] [com.apple.network:connection] [C368.1 Hostname#fb4f95c5:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`
- **network anomaly:** `2026-12-19 11:56:08.036 Df networkQuality[5505:23590] [com.apple.network:connection] [C369.1 Hostname#fb4f95c5:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`
- **network anomaly:** `2026-12-19 11:56:11.186 Df networkQuality[5505:2358f] [com.apple.network:connection] [C394.1 Hostname#fb4f95c5:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`
- **network anomaly:** `2026-12-19 11:56:11.700 Df networkQuality[5505:23591] [com.apple.network:connection] [C399.1 Hostname#fb4f95c5:443 in_progress resolver (satisfied (Path is satisfied), interface: en0[802.11], ipv4, dns, uses wifi, LQM: g`

## 6. Raw Evidence Files (`raw/`)

- `raw/01_wifi_baseline.txt` (4016 bytes)
- `raw/02_mtu_mape_proof.txt` (5609 bytes)
- `raw/03_multihop_loss.csv` (849 bytes)
- `raw/03_multihop_loss.json` (4592 bytes)
- `raw/04_nq_parallel.json` (13691 bytes)
- `raw/04_nq_sequential.json` (19748 bytes)
- `raw/05_h2_vs_h3.csv` (739 bytes)
- `raw/06_stall_correlation.json` (11527 bytes)
- `raw/08_sysdiagnose_manifest.txt` (213 bytes)
- `raw/09_netepochs_nw_sysconfig.json` (9435 bytes)
- `raw/run_status.txt` (204 bytes)
