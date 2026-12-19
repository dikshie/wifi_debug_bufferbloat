#!/usr/bin/env python3
"""T4: Synchronized multi-hop ICMP ping probe (idle + light 10 MB HTTP/3 load).

Saves raw JSON and CSV into <out_dir>/raw/03_multihop_loss.{json,csv} to prove
whether packet loss and jitter originate on Wi-Fi (Hop 1) or the ISP uplink (Hop 2+).
"""

import argparse
import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

DEFAULT_URL = "https://dl.google.com/chrome/mac/universal/stable/GGRO/googlechrome.dmg"


def detect_curl() -> str:
    env_curl = os.environ.get("CURL_BIN")
    if env_curl and os.access(env_curl, os.X_OK):
        return env_curl
    if os.path.isfile("/opt/local/bin/curl") and os.access("/opt/local/bin/curl", os.X_OK):
        return "/opt/local/bin/curl"
    return shutil.which("curl") or "curl"


def discover_targets(raw_dir: Path) -> list[tuple[str, str]]:
    """Use Hop 1/2/5/GGC from 02_mtu_mape_proof.txt if available, else sensible defaults."""
    gw = os.environ.get("GATEWAY", "192.168.130.1")
    hop2, hop5, ggc = "153.153.227.240", "122.1.245.145", "209.85.228.73"
    mtu_file = raw_dir / "02_mtu_mape_proof.txt"
    if mtu_file.is_file():
        txt = mtu_file.read_text(errors="ignore")
        m_gw = re.search(r"^GATEWAY=([0-9.]+)", txt, re.M)
        m_ggc = re.search(r"^GGC_V4=([0-9.]+)", txt, re.M)
        if m_gw:
            gw = m_gw.group(1)
        if m_ggc:
            ggc = m_ggc.group(1)
        sec = txt.split("=== TRACEROUTE TO GGC", 1)[-1] if "=== TRACEROUTE TO GGC" in txt else ""
        hops = dict(re.findall(r"^\s*(\d+)\s+([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)", sec, re.M))
        hop2 = hops.get("2", hop2)
        hop5 = hops.get("5", hops.get("4", hops.get("3", hop5)))
    return [
        ("hop1_gw_wifi", gw),
        ("hop2_isp", hop2),
        ("hop5_isp_core", hop5),
        ("ggc_youtube", ggc),
        ("cloudflare", "1.1.1.1"),
    ]


def ping_one(name: str, ip: str, count: int, interval: float, out: dict) -> None:
    proc = subprocess.run(
        ["ping", "-c", str(count), "-i", str(interval), ip],
        capture_output=True,
        text=True,
    )
    seqs, rtts = [], []
    ooo = dups = max_gap = 0
    prev = -1
    for line in proc.stdout.splitlines():
        if "DUP!" in line:
            dups += 1
        m = re.search(r"icmp_seq=(\d+).*time=([0-9.]+)\s*ms", line)
        if m:
            s, t = int(m.group(1)), float(m.group(2))
            if prev >= 0:
                if s < prev:
                    ooo += 1
                elif s - prev > 1:
                    max_gap = max(max_gap, s - prev - 1)
            prev = s
            seqs.append(s)
            rtts.append(t)

    rx = len(set(seqs))
    rs = sorted(rtts)
    pct = lambda p: round(rs[min(len(rs) - 1, int(len(rs) * p))], 2) if rs else None
    out[name] = {
        "hop": name,
        "ip": ip,
        "tx": count,
        "rx": rx,
        "loss_pct": round(100.0 * (count - rx) / count, 2),
        "ooo": ooo,
        "dups": dups,
        "max_consec_loss": max_gap,
        "min_ms": round(rs[0], 2) if rs else None,
        "p50_ms": pct(0.50),
        "p95_ms": pct(0.95),
        "p99_ms": pct(0.99),
        "max_ms": round(rs[-1], 2) if rs else None,
    }


def light_download(url: str, size_mb: int, delay: float, proto: str, info: dict) -> None:
    time.sleep(delay)
    curl = detect_curl()
    end_b = size_mb * 1024 * 1024 - 1
    flag = "--http3-only" if proto == "h3" else "--http2"
    cmd = [
        curl, "-4", flag, "-r", f"0-{end_b}", "-o", os.devnull, "-sS",
        "--max-time", "18",
        "-w", "%{http_code},%{size_download},%{speed_download},%{time_total},%{time_starttransfer}",
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    parts = proc.stdout.strip().split(",")
    info.update({
        "proto": proto,
        "size_mb_requested": size_mb,
        "exit_code": proc.returncode,
        "http_code": parts[0] if len(parts) > 0 else "",
        "bytes_rx": int(float(parts[1])) if len(parts) > 1 and parts[1] else 0,
        "speed_mbps": round(float(parts[2]) * 8 / 1e6, 2) if len(parts) > 2 and parts[2] else 0.0,
        "time_s": round(float(parts[3]), 3) if len(parts) > 3 and parts[3] else 0.0,
        "ttfb_s": round(float(parts[4]), 3) if len(parts) > 4 and parts[4] else 0.0,
        "stderr": proc.stderr.strip()[:200],
    })


def run_phase(targets: list[tuple[str, str]], count: int, interval: float, load_cfg: dict | None) -> dict:
    t0 = dt.datetime.now(dt.timezone.utc).isoformat()
    res: dict = {}
    dl_info: dict = {}
    threads = [threading.Thread(target=ping_one, args=(n, ip, count, interval, res)) for n, ip in targets]
    if load_cfg:
        threads.append(threading.Thread(target=light_download, args=(
            load_cfg["url"], load_cfg["size_mb"], load_cfg["delay"], load_cfg["proto"], dl_info
        )))
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return {
        "started_utc": t0,
        "count": count,
        "interval_s": interval,
        "download": dl_info if load_cfg else None,
        "hops": [res[n] for n, _ in targets],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Synchronized multi-hop ping evidence collector")
    ap.add_argument("out_dir", nargs="?", default=None, help="Evidence run directory")
    ap.add_argument("--count", type=int, default=100, help="Packets per phase per hop (default: 100 = 20s)")
    ap.add_argument("--interval", type=float, default=0.2, help="Ping interval seconds (default: 0.2)")
    ap.add_argument("--size-mb", type=int, default=10, help="Bounded download size in MiB (default: 10)")
    ap.add_argument("--proto", choices=["h3", "h2"], default="h3", help="Load phase protocol (default: h3)")
    ap.add_argument("--url", default=DEFAULT_URL, help="Download probe URL")
    args = ap.parse_args()

    out_dir = Path(args.out_dir) if args.out_dir else Path(__file__).parent / "evidences" / time.strftime("%Y%m%d_%H%M%S")
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    targets = discover_targets(raw_dir)
    payload = {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "targets": [{"hop": n, "ip": ip} for n, ip in targets],
        "phases": {
            "idle": run_phase(targets, args.count, args.interval, None),
            "loaded": run_phase(targets, args.count, args.interval, {
                "url": args.url, "size_mb": args.size_mb, "delay": 3.0, "proto": args.proto,
            }),
        },
    }

    json_path = raw_dir / "03_multihop_loss.json"
    json_path.write_text(json.dumps(payload, indent=2) + "\n")

    csv_path = raw_dir / "03_multihop_loss.csv"
    fields = ["phase", "hop", "ip", "tx", "rx", "loss_pct", "ooo", "dups", "max_consec_loss", "min_ms", "p50_ms", "p95_ms", "p99_ms", "max_ms"]
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for phase_name, pdata in payload["phases"].items():
            for h in pdata["hops"]:
                w.writerow({"phase": phase_name, **h})

    print(f"[03_multihop_loss] saved -> {json_path} & {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
