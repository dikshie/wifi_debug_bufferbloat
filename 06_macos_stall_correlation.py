#!/usr/bin/env python3
"""T7: Correlate macOS symptomsd TCP stalls/out-of-order bytes with airportd Wi-Fi LQM.

Saves compact JSON to <out_dir>/raw/06_stall_correlation.json proving side-by-side
that TCP stalls/OOO occur while Wi-Fi L2 (RSSI/SNR/PHY/txFail) is healthy.
"""

import argparse
import bisect
import datetime as dt
import json
import re
import subprocess
import time
from pathlib import Path


def parse_ts(line: str) -> float | None:
    m = re.match(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:\.\d+)?)", line)
    if not m:
        return None
    try:
        return dt.datetime.fromisoformat(m.group(1)).timestamp()
    except ValueError:
        return None


def collect_logs(last: str) -> tuple[list[dict], list[dict], list[dict]]:
    pred = (
        '(process == "airportd" AND eventMessage CONTAINS "LQM:") OR '
        '(process == "symptomsd" AND ('
        'eventMessage CONTAINS "TCP metrics iteration:" OR '
        'eventMessage CONTAINS "problem ratio:" OR '
        'eventMessage CONTAINS "SYMPTOM_LIBNETCORE_DATA_STALL"))'
    )
    proc = subprocess.Popen(
        ["log", "show", "--last", last, "--style", "compact", "--predicate", pred],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    lqm_rows, tcp_rows, stalls = [], [], []
    last_tcp_ts: float | None = None

    assert proc.stdout is not None
    for line in proc.stdout:
        ts_val = parse_ts(line)
        if ts_val is None:
            continue
        ts_str = line[:19]

        if "LQM:" in line and "airportd" in line:
            g = lambda pat, cast=int, default=None: (
                cast(m.group(1)) if (m := re.search(pat, line)) else default
            )
            bcn_m = re.search(r"beaconRecv=(\d+) beaconSched=(\d+)", line)
            lqm_rows.append({
                "ts": ts_val, "ts_str": ts_str,
                "rssi_dbm": g(r"rssi=(-\d+)dBm"),
                "noise_dbm": g(r"noise=(-\d+)dBm"),
                "snr": g(r"snr=(\d+)"),
                "cca_pct": g(r"cca=([0-9.]+)%", float),
                "tx_mbps": g(r"txRate=([0-9.]+)Mbps", float),
                "rx_mbps": g(r"rxRate=([0-9.]+)Mbps", float),
                "tx_fail": g(r"txFail=(\d+)"),
                "tx_frames": g(r"txFrames=(\d+)"),
                "beacon_recv": int(bcn_m.group(1)) if bcn_m else None,
                "beacon_sched": int(bcn_m.group(2)) if bcn_m else None,
            })
        elif "TCP metrics iteration:" in line:
            gi = lambda pat: int(m.group(1)) if (m := re.search(pat, line)) else 0
            rx, ooo, retx, unack = gi(r"rxbytes=(\d+)"), gi(r"rxooo=(\d+)"), gi(r"retx=(\d+)"), gi(r"unacked=(\d+)")
            ooo_pct = round(100.0 * ooo / rx, 2) if rx > 10000 else 0.0
            row = {
                "ts": ts_val, "ts_str": ts_str,
                "rx_bytes": rx, "rx_ooo_bytes": ooo, "rx_ooo_pct": ooo_pct,
                "retx": retx, "unacked": unack, "problem_ratio": 0.0,
            }
            tcp_rows.append(row)
            last_tcp_ts = ts_val
        elif "problem ratio:" in line and tcp_rows and last_tcp_ts and abs(ts_val - last_tcp_ts) < 1.5:
            if m := re.search(r"problem ratio:\s*([0-9.]+)", line):
                tcp_rows[-1]["problem_ratio"] = float(m.group(1))
        elif "SYMPTOM_LIBNETCORE_DATA_STALL" in line and "Stall symptom detail:" in line:
            stalls.append({"ts": ts_val, "ts_str": ts_str, "detail": line.strip()[-160:]})

    proc.wait()
    return lqm_rows, tcp_rows, stalls


def nearest_lqm(lqm_rows: list[dict], lqm_ts: list[float], target_ts: float, max_delta: float = 6.0) -> dict | None:
    if not lqm_ts:
        return None
    i = bisect.bisect_left(lqm_ts, target_ts)
    best = None
    for idx in (i - 1, i):
        if 0 <= idx < len(lqm_rows):
            d = abs(lqm_rows[idx]["ts"] - target_ts)
            if d <= max_delta and (best is None or d < best[0]):
                best = (d, lqm_rows[idx])
    if best is None:
        return None
    row = dict(best[1])
    row.pop("ts", None)
    row["delta_s"] = round(best[0], 2)
    return row


def main() -> int:
    ap = argparse.ArgumentParser(description="Correlate macOS symptomsd TCP metrics with airportd Wi-Fi LQM")
    ap.add_argument("out_dir", nargs="?", default=None, help="Evidence run directory")
    ap.add_argument("--last", default="30m", help="Unified log lookback window (default: 30m)")
    ap.add_argument("--limit", type=int, default=20, help="Max correlated anomaly rows to store")
    args = ap.parse_args()

    out_dir = Path(args.out_dir) if args.out_dir else Path(__file__).parent / "evidences" / time.strftime("%Y%m%d_%H%M%S")
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    lqm_rows, tcp_rows, stalls = collect_logs(args.last)
    lqm_rows.sort(key=lambda r: r["ts"])
    lqm_ts = [r["ts"] for r in lqm_rows]

    bad_tcp = [
        r for r in tcp_rows
        if (r["rx_bytes"] >= 50000 and r["rx_ooo_pct"] >= 5.0) or r["problem_ratio"] >= 0.05 or r["retx"] >= 500
    ]
    correlated = []
    for r in bad_tcp[-args.limit:]:
        entry = {k: v for k, v in r.items() if k != "ts"}
        entry["nearest_wifi_lqm"] = nearest_lqm(lqm_rows, lqm_ts, r["ts"])
        correlated.append(entry)

    lqm_summary = {
        "samples": len(lqm_rows),
        "total_tx_fail": sum((r["tx_fail"] or 0) for r in lqm_rows),
        "median_rssi_dbm": sorted(r["rssi_dbm"] for r in lqm_rows if r["rssi_dbm"] is not None)[len(lqm_rows) // 2] if any(r["rssi_dbm"] is not None for r in lqm_rows) else None,
        "max_tx_mbps": max((r["tx_mbps"] for r in lqm_rows if r["tx_mbps"] is not None), default=None),
    }
    tcp_summary = {
        "samples": len(tcp_rows),
        "anomalous_samples": len(bad_tcp),
        "max_rx_ooo_pct": max((r["rx_ooo_pct"] for r in tcp_rows), default=0.0),
        "max_problem_ratio": max((r["problem_ratio"] for r in tcp_rows), default=0.0),
        "data_stall_events": len(stalls),
    }

    payload = {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "window": args.last,
        "wifi_lqm_summary": lqm_summary,
        "tcp_summary": tcp_summary,
        "data_stalls": [{k: v for k, v in s.items() if k != "ts"} for s in stalls[-10:]],
        "correlated_tcp_anomalies": correlated,
    }
    out_path = raw_dir / "06_stall_correlation.json"
    out_path.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"[06_macos_stall_correlation] saved -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
