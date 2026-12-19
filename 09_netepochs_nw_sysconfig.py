#!/usr/bin/env python3
"""Capture bounded macOS unified-log telemetry pairing:
  1. com.apple.symptomsd (category == "netepochs")
  2. com.apple.network (category == "connection")
  3. com.apple.SystemConfiguration

Saves compact summarized JSON to <out_dir>/raw/09_netepochs_nw_sysconfig.json
to keep payloads small while preserving stall, viability, LQM, and config events.
"""

import argparse
import datetime as dt
import json
import re
import subprocess
import time
from collections import Counter
from pathlib import Path


def stream_log(last: str, predicate: str):
    proc = subprocess.Popen(
        ["log", "show", "--last", last, "--style", "compact", "--predicate", predicate],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        yield line
    proc.wait()


def collect_netepochs_and_sysconfig(last: str, limit: int) -> tuple[dict, dict]:
    pred = '(subsystem == "com.apple.symptomsd" AND category == "netepochs") OR (subsystem == "com.apple.SystemConfiguration")'
    ne_total = 0
    ne_lqm_changes: list[dict] = []
    ne_nwpath: list[str] = []
    ne_filters: list[str] = []
    ne_errors: list[str] = []

    sc_total = 0
    sc_samples: list[str] = []

    for line in stream_log(last, pred):
        s = line.strip()
        if not s or s.startswith("Timestamp ") or s.startswith("Filtering the log"):
            continue
        ts = s[:19]
        if "[com.apple.symptomsd:netepochs]" in s:
            ne_total += 1
            msg = s.split("[com.apple.symptomsd:netepochs]", 1)[-1].strip()
            if "Realtime LQM changed:" in msg:
                ne_lqm_changes.append({"ts_str": ts, "detail": msg[:180]})
            elif "Loaded LQM filters" in msg:
                ne_filters.append(f"{ts} {msg[:200]}")
            elif any(k in msg for k in ("NWPath:", "primary interface change", "_primaryKeyChange", "RAT changed")):
                ne_nwpath.append(f"{ts} {msg[:180]}")
            elif " E  " in s or "Failed" in msg:
                ne_errors.append(f"{ts} {msg[:180]}")
        elif "[com.apple.SystemConfiguration" in s:
            sc_total += 1
            sc_samples.append(s[:200])

    return (
        {
            "total_lines": ne_total,
            "realtime_lqm_changes": ne_lqm_changes[-limit:],
            "loaded_lqm_filters": ne_filters[-limit:],
            "nwpath_events": ne_nwpath[-limit:],
            "errors": ne_errors[-limit:],
        },
        {
            "total_lines": sc_total,
            "samples": sc_samples[-limit:],
        },
    )


def collect_network_connection(last: str, limit: int) -> dict:
    pred = 'subsystem == "com.apple.network" AND category == "connection"'
    total = 0
    events: Counter[str] = Counter()
    protos: Counter[str] = Counter()
    anomaly_counts: Counter[str] = Counter()
    anomalies: list[str] = []

    for line in stream_log(last, pred):
        if "[com.apple.network:connection]" not in line:
            continue
        total += 1
        if m := re.search(r"event:\s*([a-zA-Z0-9_:]+)", line):
            ev = m.group(1)
            events[ev] += 1
            if "stall" in ev or "fail" in ev or "unsatisfied" in ev or "better_route" in ev:
                anomaly_counts[ev] += 1
        if "quic-connection" in line:
            protos["quic"] += 1
        elif " tcp," in line or " tcp " in line:
            protos["tcp"] += 1

        low = line.lower()
        if any(
            k in low
            for k in (
                "children_stall",
                "unsatisfied",
                "better_route",
                "reporting state failed",
                "viable: false",
                "not viable",
                "timed out",
                "connection refused",
                "network is unreachable",
                "reset by peer",
            )
        ):
            if len(anomalies) < limit:
                anomalies.append(line.strip()[:220])
            else:
                # Keep sliding window of latest anomalies without growing memory.
                anomalies.pop(0)
                anomalies.append(line.strip()[:220])

    return {
        "total_lines": total,
        "transport_mentions": dict(protos),
        "top_events": dict(events.most_common(12)),
        "notable_event_counts": dict(anomaly_counts),
        "notable_samples": anomalies,
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Summarize netepochs, com.apple.network:connection, and com.apple.SystemConfiguration logs"
    )
    ap.add_argument("out_dir", nargs="?", default=None, help="Evidence run directory")
    ap.add_argument("--last", default="15m", help="Unified log lookback window (default: 15m)")
    ap.add_argument("--limit", type=int, default=20, help="Max sample rows per category (default: 20)")
    args = ap.parse_args()

    out_dir = Path(args.out_dir) if args.out_dir else Path(__file__).parent / "evidences" / time.strftime("%Y%m%d_%H%M%S")
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    netepochs, sysconfig = collect_netepochs_and_sysconfig(args.last, args.limit)
    nw_conn = collect_network_connection(args.last, args.limit)

    payload = {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "window": args.last,
        "netepochs": netepochs,
        "network_connection": nw_conn,
        "system_configuration": sysconfig,
    }
    out_path = raw_dir / "09_netepochs_nw_sysconfig.json"
    out_path.write_text(json.dumps(payload, indent=2) + "\n")
    print(
        f"[09_netepochs_nw_sysconfig] saved -> {out_path} "
        f"(netepochs={netepochs['total_lines']}, nw_conn={nw_conn['total_lines']}, sysconfig={sysconfig['total_lines']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
