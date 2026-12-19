#!/usr/bin/env python3
"""T8: Aggregate raw evidence files into summary.json, EVIDENCE_REPORT.md, and SHA256SUMS.txt."""

import argparse
import csv
import datetime as dt
import hashlib
import json
import re
from pathlib import Path


def read_json(path: Path) -> dict | None:
    if not path.is_file() or path.stat().st_size == 0:
        return None
    try:
        return json.loads(path.read_text(errors="ignore"))
    except json.JSONDecodeError:
        return None


def parse_wifi_baseline(path: Path) -> dict:
    if not path.is_file():
        return {}
    txt = path.read_text(errors="ignore")
    grab = lambda pat: m.group(1).strip() if (m := re.search(pat, txt, re.M)) else None
    return {
        "timestamp_local": grab(r"^TIMESTAMP_LOCAL=(.+)$"),
        "macos": grab(r"^MACOS_VERSION=(.+)$"),
        "gateway": grab(r"^GATEWAY=(.+)$"),
        "client_ipv4": grab(r"inet ([0-9.]+) netmask"),
        "phy_mode": grab(r"PHY Mode:\s*(.+)"),
        "channel": grab(r"Channel:\s*(.+)"),
        "signal_noise": grab(r"Signal / Noise:\s*(.+)"),
        "tx_rate": grab(r"Transmit Rate:\s*(.+)"),
        "ipv6_state": "No IPv6" if "No IPv6 states found" in txt else "Present/Unknown",
    }


def parse_mtu_mape(path: Path) -> dict:
    if not path.is_file():
        return {}
    txt = path.read_text(errors="ignore")
    grab = lambda pat: m.group(1).strip() if (m := re.search(pat, txt, re.M)) else None
    mtu_m = re.search(r"frag needed and DF set \(MTU (\d+)\)", txt)
    p1392_ok = bool(re.search(r"--- payload=1392.*?0\.0% packet loss", txt, re.S))
    return {
        "ggc_host": grab(r"^GGC_HOST=(.+)$"),
        "ggc_v4": grab(r"^GGC_V4=(.+)$"),
        "public_ip": grab(r"^PUBLIC_IP=(.+)$"),
        "public_ptr": grab(r"^PUBLIC_PTR=(.+)$"),
        "enforced_mtu": int(mtu_m.group(1)) if mtu_m else None,
        "mtu_1420_pass": p1392_ok,
    }


def parse_nq(data: dict | None) -> dict | None:
    if not data:
        return None
    mbps = lambda v: round(v / 1e6, 2) if isinstance(v, (int, float)) else None
    rnd1 = lambda v: round(v, 1) if isinstance(v, (int, float)) else None
    rpm_to_ms = lambda r: round(60000.0 / r, 1) if isinstance(r, (int, float)) and r > 0 else None
    return {
        "dl_mbps": mbps(data.get("dl_throughput")),
        "ul_mbps": mbps(data.get("ul_throughput")),
        "base_rtt_ms": round(data["base_rtt"], 2) if isinstance(data.get("base_rtt"), (int, float)) else None,
        "rpm": rnd1(data.get("responsiveness")),
        "rpm_ms": rpm_to_ms(data.get("responsiveness")),
        "dl_rpm": rnd1(data.get("dl_responsiveness")),
        "dl_rpm_ms": rpm_to_ms(data.get("dl_responsiveness")),
        "ul_rpm": rnd1(data.get("ul_responsiveness")),
        "ul_rpm_ms": rpm_to_ms(data.get("ul_responsiveness")),
        "endpoint": data.get("test_endpoint"),
    }


def parse_h2_h3(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    with path.open() as f:
        for r in csv.DictReader(f):
            try:
                spd_mbps = round(float(r["speed_bps"]) * 8 / 1e6, 2)
            except (ValueError, KeyError):
                spd_mbps = 0.0
            rows.append({
                "target": r.get("target"), "proto": r.get("proto"), "run": r.get("run"),
                "http_code": r.get("http_code"), "speed_mbps": spd_mbps,
                "ttfb_ms": round(float(r.get("ttfb_s") or 0) * 1000, 1),
                "total_s": round(float(r.get("total_s") or 0), 2),
            })
    return rows


def render_markdown(summary: dict, out_dir: Path) -> str:
    w = summary["wifi_baseline"]
    m = summary["mtu_mape"]
    mh = summary["multihop"]
    nq_p, nq_s = summary["nq_parallel"], summary["nq_sequential"]
    h23 = summary["h2_vs_h3"]
    st = summary["stall_correlation"]
    nns = summary.get("netepochs_nw_sysconfig")
    charts = set(summary.get("charts") or [])

    lines = [
        "# Office Wi-Fi & WAN Diagnostic Evidence Report",
        "",
        f"- **Generated (UTC):** `{summary['generated_utc']}`",
        f"- **Local Time:** `{w.get('timestamp_local', 'n/a')}` | **macOS:** `{w.get('macos', 'n/a')}`",
        f"- **Client / Gateway:** `{w.get('client_ipv4', 'n/a')}` -> `{w.get('gateway', 'n/a')}` (`{w.get('ipv6_state', 'n/a')}`)",
        f"- **Wi-Fi Radio:** `{w.get('phy_mode', 'n/a')}`, Ch `{w.get('channel', 'n/a')}`, Signal/Noise `{w.get('signal_noise', 'n/a')}`, TX `{w.get('tx_rate', 'n/a')} Mbps`",
        f"- **Public IP / ISP PTR:** `{m.get('public_ip', 'n/a')}` (`{m.get('public_ptr', 'n/a')}`)",
        f"- **WAN Enforced MTU:** `{m.get('enforced_mtu', 'n/a')}` (1420B DF pass: `{m.get('mtu_1420_pass')}`)",
        "",
        "## 1. Multi-Hop Packet Loss & Latency (Wi-Fi Hop 1 vs ISP Hop 2+)",
        "",
    ]
    if mh and "phases" in mh:
        lines.append("| Phase | Hop | IP | RX/TX | Loss % | Min ms | p50 ms | p95 ms | Max ms |")
        lines.append("| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        for pname, pdata in mh["phases"].items():
            for h in pdata.get("hops", []):
                lines.append(
                    f"| {pname} | `{h['hop']}` | `{h['ip']}` | {h['rx']}/{h['tx']} | "
                    f"**{h['loss_pct']}%** | {h['min_ms']} | {h['p50_ms']} | {h['p95_ms']} | {h['max_ms']} |"
                )
        if "charts/multihop_rtt_loss.png" in charts:
            lines += ["", "![Multi-Hop Loss and Latency](charts/multihop_rtt_loss.png)"]
    else:
        lines.append("_No multi-hop ping data captured._")

    lines += ["", "## 2. Bufferbloat (`networkQuality` Parallel vs Sequential)", ""]
    if nq_p or nq_s:
        lines.append("| Mode | Downlink Mbps | Uplink Mbps | Base RTT ms | Loaded Responsiveness (RPM / ms) |")
        lines.append("| :--- | :---: | :---: | :---: | :---: |")
        if nq_p:
            lines.append(
                f"| Parallel (UL+DL) | {nq_p['dl_mbps']} | {nq_p['ul_mbps']} | {nq_p['base_rtt_ms']} | "
                f"**{nq_p['rpm']} RPM ({nq_p['rpm_ms']} ms)** |"
            )
        if nq_s:
            lines.append(
                f"| Sequential (DL / UL) | {nq_s['dl_mbps']} | {nq_s['ul_mbps']} | {nq_s['base_rtt_ms']} | "
                f"DL: {nq_s['dl_rpm']} RPM ({nq_s['dl_rpm_ms']} ms) / UL: **{nq_s['ul_rpm']} RPM ({nq_s['ul_rpm_ms']} ms)** |"
            )
        if "charts/bufferbloat_rpm.png" in charts:
            lines += ["", "![Bufferbloat Throughput Collapse and Loaded Latency](charts/bufferbloat_rpm.png)"]
    else:
        lines.append("_No `networkQuality` data captured._")

    lines += ["", "## 3. HTTP/2 vs HTTP/3 Probe (10 MB Bounded IPv4)", ""]
    if h23:
        lines.append("| Target | Proto | Run | HTTP | Speed Mbps | TTFB ms | Total s |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        for r in h23:
            lines.append(f"| {r['target']} | {r['proto']} | {r['run']} | {r['http_code']} | {r['speed_mbps']} | {r['ttfb_ms']} | {r['total_s']} |")
    else:
        lines.append("_No H2/H3 probe data captured._")

    lines += ["", "## 4. macOS TCP Stall/OOO vs Wi-Fi L2 LQM Correlation", ""]
    if st:
        ls, ts = st.get("wifi_lqm_summary", {}), st.get("tcp_summary", {})
        lines.append(
            f"- **Window (`{st.get('window')}`):** Wi-Fi LQM samples=`{ls.get('samples')}`, "
            f"total `txFail={ls.get('total_tx_fail')}`, median RSSI=`{ls.get('median_rssi_dbm')} dBm` | "
            f"TCP max OOO=`{ts.get('max_rx_ooo_pct')}%`, max problem ratio=`{ts.get('max_problem_ratio')}`, "
            f"data stalls=`{ts.get('data_stall_events')}`."
        )
        corr = st.get("correlated_tcp_anomalies", [])[:8]
        if corr:
            lines += ["", "| Timestamp | TCP RX MB | TCP OOO % | Prob Ratio | Retx | Wi-Fi RSSI | Wi-Fi TX Mbps | Wi-Fi txFail |"]
            lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
            for c in corr:
                lq = c.get("nearest_wifi_lqm") or {}
                lines.append(
                    f"| `{c['ts_str']}` | {c['rx_bytes']/1e6:.2f} | **{c['rx_ooo_pct']}%** | "
                    f"{c['problem_ratio']} | {c['retx']} | {lq.get('rssi_dbm', 'n/a')} | "
                    f"{lq.get('tx_mbps', 'n/a')} | {lq.get('tx_fail', 'n/a')} |"
                )
        if "charts/tcp_ooo_vs_wifi.png" in charts:
            lines += ["", "![TCP Out-of-Order vs Wi-Fi L2 Quality](charts/tcp_ooo_vs_wifi.png)"]
    else:
        lines.append("_No macOS stall correlation data captured._")

    lines += ["", "## 5. `netepochs`, `com.apple.network:connection` & `SystemConfiguration`", ""]
    if nns:
        ne = nns.get("netepochs") or {}
        nw = nns.get("network_connection") or {}
        sc = nns.get("system_configuration") or {}
        lines.append(
            f"- **Window (`{nns.get('window')}`):** `netepochs` lines=`{ne.get('total_lines', 0)}` "
            f"(LQM transitions=`{len(ne.get('realtime_lqm_changes', []))}`), "
            f"`com.apple.network:connection` lines=`{nw.get('total_lines', 0)}` "
            f"(transports=`{nw.get('transport_mentions', {})}`, notable=`{nw.get('notable_event_counts', {})}`), "
            f"`SystemConfiguration` lines=`{sc.get('total_lines', 0)}`."
        )
        if nw.get("top_events"):
            top_ev = ", ".join(f"`{k}`={v}" for k, v in list(nw["top_events"].items())[:8])
            lines.append(f"- **Top `com.apple.network:connection` events:** {top_ev}")
        for item in (ne.get("loaded_lqm_filters") or [])[-3:]:
            lines.append(f"- **netepochs filter:** `{item}`")
        for item in (nw.get("notable_samples") or [])[-5:]:
            lines.append(f"- **network anomaly:** `{item}`")
    else:
        lines.append("_No netepochs / network:connection / SystemConfiguration summary captured._")

    lines += ["", "## 6. Raw Evidence Files (`raw/`)", ""]
    raw_dir = out_dir / "raw"
    if raw_dir.is_dir():
        for p in sorted(raw_dir.iterdir()):
            if p.is_file():
                lines.append(f"- `raw/{p.name}` ({p.stat().st_size} bytes)")
    return "\n".join(lines) + "\n"


def maybe_plot_charts(summary: dict, out_dir: Path) -> list[str]:
    """Generate PNG charts using matplotlib when installed in the active Python."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return []

    charts_dir = out_dir / "charts"
    charts_dir.mkdir(exist_ok=True)
    created = []

    mh = summary.get("multihop")
    if mh and "phases" in mh:
        idle_hops = (mh["phases"].get("idle") or {}).get("hops", [])
        load_hops = (mh["phases"].get("loaded") or {}).get("hops", [])
        if load_hops:
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8))
            labels = [h["hop"] for h in load_hops]
            x = list(range(len(labels)))
            w = 0.36
            idle_map = {h["hop"]: h for h in idle_hops}
            idle_loss = [idle_map.get(lbl, {}).get("loss_pct", 0.0) for lbl in labels]
            load_loss = [h["loss_pct"] for h in load_hops]
            idle_p95 = [idle_map.get(lbl, {}).get("p95_ms") or 0.0 for lbl in labels]
            load_p95 = [h["p95_ms"] or 0.0 for h in load_hops]

            b1 = ax1.bar([i - w / 2 for i in x], idle_loss, width=w, label="Idle", color="#5bc0de")
            b2 = ax1.bar([i + w / 2 for i in x], load_loss, width=w, label="Loaded", color="#d9534f")
            ax1.set_title("Multi-Hop Packet Loss (%)")
            ax1.set_ylabel("Loss (%)")
            ax1.set_ylim(0, max(2.5, max(idle_loss + load_loss) * 1.25))
            ax1.set_xticks(x, labels, rotation=20, ha="right")
            ax1.legend()
            for bar in list(b1) + list(b2):
                ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.05, f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=7)

            b3 = ax2.bar([i - w / 2 for i in x], idle_p95, width=w, label="Idle p95", color="#5cb85c")
            b4 = ax2.bar([i + w / 2 for i in x], load_p95, width=w, label="Loaded p95", color="#0275d8")
            ax2.set_title("Multi-Hop p95 Latency (ms)")
            ax2.set_ylabel("RTT (ms)")
            ax2.set_ylim(0, max(10.0, max(idle_p95 + load_p95) * 1.25))
            ax2.set_xticks(x, labels, rotation=20, ha="right")
            ax2.legend()
            for bar in list(b3) + list(b4):
                ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.15, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=7)

            fig.tight_layout()
            p = charts_dir / "multihop_rtt_loss.png"
            fig.savefig(p, dpi=130)
            plt.close(fig)
            created.append(f"charts/{p.name}")

    nq_p, nq_s = summary.get("nq_parallel"), summary.get("nq_sequential")
    if nq_p and nq_s:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8))
        t_labels = ["Sequential\nDownlink", "Parallel\nDownlink", "Sequential\nUplink", "Parallel\nUplink"]
        t_vals = [nq_s.get("dl_mbps") or 0, nq_p.get("dl_mbps") or 0, nq_s.get("ul_mbps") or 0, nq_p.get("ul_mbps") or 0]
        t_colors = ["#2ca02c", "#d62728", "#1f77b4", "#ff7f0e"]
        bars1 = ax1.bar(t_labels, t_vals, color=t_colors, width=0.55)
        ax1.set_title("Throughput Collapse Under Simultaneous Load")
        ax1.set_ylabel("Mbps")
        ax1.set_ylim(0, max(t_vals + [50]) * 1.22)
        for bar in bars1:
            ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 4, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=8, fontweight="bold")

        l_labels = ["Idle\nBase RTT", "Seq DL\nLoaded", "Seq UL\nLoaded", "Parallel\n(UL+DL)"]
        l_vals = [nq_p.get("base_rtt_ms") or 0, nq_s.get("dl_rpm_ms") or 0, nq_s.get("ul_rpm_ms") or 0, nq_p.get("rpm_ms") or 0]
        l_colors = ["#2ca02c", "#1f77b4", "#ff7f0e", "#d62728"]
        bars2 = ax2.bar(l_labels, l_vals, color=l_colors, width=0.55)
        ax2.set_title("Bufferbloat: Latency Explosion Under Load")
        ax2.set_ylabel("Latency (ms)")
        ax2.set_ylim(0, max(l_vals + [100]) * 1.22)
        for bar in bars2:
            ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 12, f"{bar.get_height():.1f} ms", ha="center", va="bottom", fontsize=8, fontweight="bold")

        fig.tight_layout()
        p = charts_dir / "bufferbloat_rpm.png"
        fig.savefig(p, dpi=130)
        plt.close(fig)
        created.append(f"charts/{p.name}")

    st = summary.get("stall_correlation") or {}
    corr = st.get("correlated_tcp_anomalies") or []
    if corr:
        rows = corr[-12:]
        ts_lbls = [r["ts_str"].split(" ")[-1] for r in rows]
        ooo_pcts = [r.get("rx_ooo_pct", 0.0) for r in rows]
        wifi_tx = [(r.get("nearest_wifi_lqm") or {}).get("tx_mbps") or 0.0 for r in rows]
        wifi_fail = [(r.get("nearest_wifi_lqm") or {}).get("tx_fail") or 0 for r in rows]

        fig, ax1 = plt.subplots(figsize=(10, 3.6))
        x = list(range(len(rows)))
        bars = ax1.bar(x, ooo_pcts, color="#d9534f", alpha=0.82, width=0.5, label="TCP Out-of-Order (%)")
        ax1.set_ylabel("TCP Out-of-Order (%)", color="#d9534f")
        ax1.tick_params(axis="y", labelcolor="#d9534f")
        ax1.set_ylim(0, max(15.0, max(ooo_pcts) * 1.3))
        ax1.set_xticks(x, ts_lbls, rotation=25, ha="right")
        for bar in bars:
            if bar.get_height() > 0:
                ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3, f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=7, color="#a94442")

        ax2 = ax1.twinx()
        ax2.plot(x, wifi_tx, color="#2ca02c", marker="o", linewidth=2, label="Wi-Fi L2 TX Rate (Mbps)")
        ax2.set_ylabel("Wi-Fi TX PHY Rate (Mbps)", color="#2ca02c")
        ax2.tick_params(axis="y", labelcolor="#2ca02c")
        ax2.set_ylim(0, max(1400, max(wifi_tx + [0]) * 1.15))

        total_fail = sum(wifi_fail)
        ax1.set_title(f"TCP Out-of-Order vs Healthy Wi-Fi L2 PHY Rate (Wi-Fi txFail={total_fail})")
        h1, l1 = ax1.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8)

        fig.tight_layout()
        p = charts_dir / "tcp_ooo_vs_wifi.png"
        fig.savefig(p, dpi=130)
        plt.close(fig)
        created.append(f"charts/{p.name}")

    return created


def write_checksums(out_dir: Path) -> None:
    targets = []
    for sub in ("raw", "charts"):
        d = out_dir / sub
        if d.is_dir():
            targets.extend(sorted(p for p in d.iterdir() if p.is_file()))
    for name in ("summary.json", "EVIDENCE_REPORT.md"):
        p = out_dir / name
        if p.is_file():
            targets.append(p)
    lines = []
    for p in targets:
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        lines.append(f"{h}  {p.relative_to(out_dir)}")
    (out_dir / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build admin-ready evidence report and SHA-256 manifest")
    ap.add_argument("out_dir", help="Evidence run directory containing raw/")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    raw_dir = out_dir / "raw"

    summary = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "out_dir": str(out_dir),
        "wifi_baseline": parse_wifi_baseline(raw_dir / "01_wifi_baseline.txt"),
        "mtu_mape": parse_mtu_mape(raw_dir / "02_mtu_mape_proof.txt"),
        "multihop": read_json(raw_dir / "03_multihop_loss.json"),
        "nq_parallel": parse_nq(read_json(raw_dir / "04_nq_parallel.json")),
        "nq_sequential": parse_nq(read_json(raw_dir / "04_nq_sequential.json")),
        "h2_vs_h3": parse_h2_h3(raw_dir / "05_h2_vs_h3.csv"),
        "stall_correlation": read_json(raw_dir / "06_stall_correlation.json"),
        "netepochs_nw_sysconfig": read_json(raw_dir / "09_netepochs_nw_sysconfig.json"),
    }
    summary["charts"] = maybe_plot_charts(summary, out_dir)

    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (out_dir / "EVIDENCE_REPORT.md").write_text(render_markdown(summary, out_dir))
    write_checksums(out_dir)
    print(f"[07_build_report] generated -> {out_dir / 'EVIDENCE_REPORT.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
