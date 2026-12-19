# Office Wi-Fi & WAN Evidence Collection Suite

Modular, low-payload diagnostic scripts designed to generate timestamped, verifiable evidence bundles in `evidences/<YYYYMMDD_HHMMSS>/` for the Wi-Fi / UniFi network administrator.

## Scripts

- `config.sh` — Shared configuration (auto-detects active/local Python venv, `curl`, gateway, and active GoogleVideo host).
- `01_wifi_baseline.sh` — Captures local Wi-Fi radio quality (`en0` RSSI/SNR/PHY/channel), interface counters, DNS, proxy/VPN status, and IPv4-only reachability.
- `02_mtu_mape_proof.sh` — Proves WAN Path MTU (`1420` vs `1421` DF reply from gateway), OCN MAP-E (`ipxg`) PTR, hop topology (`traceroute -n`), and DNS latency.
- `03_multihop_loss.py` — Runs synchronized multi-hop ICMP pings (Hop 1 Wi-Fi gateway vs Hop 2+ ISP vs GoogleVideo vs Cloudflare) under idle and light 10 MB HTTP/3 load -> `raw/03_multihop_loss.{json,csv}`.
- `04_bufferbloat_nq.sh` — Captures Apple `networkQuality` parallel (`-v -c`) and sequential (`-s -v -c`) bufferbloat JSON.
- `05_h2_vs_h3_probe.sh` — Runs bounded 10 MB IPv4 HTTP/2 vs HTTP/3 downloads with strict 20s timeouts -> `raw/05_h2_vs_h3.csv`.
- `06_macos_stall_correlation.py` — Correlates macOS `symptomsd` TCP out-of-order (`rxooo`) / `problem ratio` / stall events against the nearest `airportd` Wi-Fi L2 LQM sample (±6s).
- `07_build_report.py` — Builds `summary.json`, admin-ready `EVIDENCE_REPORT.md`, optional PNG charts (if `matplotlib` is installed), and `SHA256SUMS.txt`.
- `08_sysdiagnose.sh` — Optional root/`sudo` wrapper that captures a full macOS `sysdiagnose` archive into `sysdiagnose/` (gitignored due to size/privacy) and writes its size + SHA-256 manifest to `raw/08_sysdiagnose_manifest.txt`.
- `09_netepochs_nw_sysconfig.py` — Summarizes `com.apple.symptomsd:netepochs`, `com.apple.network:connection` (event counts + stall/failure/viability anomalies), and `com.apple.SystemConfiguration` logs into compact `raw/09_netepochs_nw_sysconfig.json`.
- `run_all_evidence.sh` — Orchestrates all probes into `evidences/<YYYYMMDD_HHMMSS>/` and updates `evidences/latest` (pass `--with-sysdiagnose` to include `08_sysdiagnose.sh`).

## Latest Evidence Bundle

- **Conclusion:** [CONCLUSION.md](CONCLUSION.md)
- **Run 4 (2026-12-19 11:54 JST, + sysdiagnose):** [evidences/20261219_115451/EVIDENCE_REPORT.md](evidences/20261219_115451/EVIDENCE_REPORT.md) | [summary.json](evidences/20261219_115451/summary.json) | [SHA256SUMS.txt](evidences/20261219_115451/SHA256SUMS.txt)
- **Run 3 (2026-12-19 11:29 JST):** [evidences/20261219_112925/EVIDENCE_REPORT.md](evidences/20261219_112925/EVIDENCE_REPORT.md) | [summary.json](evidences/20261219_112925/summary.json) | [SHA256SUMS.txt](evidences/20261219_112925/SHA256SUMS.txt)
- **Run 2 (2026-12-19 10:25 JST):** [evidences/20261219_102527/EVIDENCE_REPORT.md](evidences/20261219_102527/EVIDENCE_REPORT.md) | [summary.json](evidences/20261219_102527/summary.json) | [SHA256SUMS.txt](evidences/20261219_102527/SHA256SUMS.txt)
- **Run 1 (2026-12-19 10:08 JST):** [evidences/20261219_100842/EVIDENCE_REPORT.md](evidences/20261219_100842/EVIDENCE_REPORT.md) | [summary.json](evidences/20261219_100842/summary.json) | [SHA256SUMS.txt](evidences/20261219_100842/SHA256SUMS.txt)

## Usage

Run the full evidence bundle (fast, ~75s):

```bash
./office_wifi/run_all_evidence.sh
```

Include a full macOS `sysdiagnose` archive (prompts for `sudo`, takes 1–3 minutes, saves into `sysdiagnose/`):

```bash
./office_wifi/run_all_evidence.sh --with-sysdiagnose
# or attach sysdiagnose to an existing run folder:
./office_wifi/08_sysdiagnose.sh office_wifi/evidences/latest
```

Or run any single atomic probe into a custom folder:

```bash
./office_wifi/01_wifi_baseline.sh office_wifi/evidences/test_run
python3 ./office_wifi/03_multihop_loss.py office_wifi/evidences/test_run --count 50
python3 ./office_wifi/07_build_report.py office_wifi/evidences/test_run
```

Verify bundle integrity before sharing:

```bash
(cd office_wifi/evidences/latest && shasum -a 256 -c SHA256SUMS.txt)
```
