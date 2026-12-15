#!/usr/bin/env python3
"""Read a pilot TSV and pick the full-run rates.

  python knee.py analyze results/p3_pilot_low.tsv
      prints the table and, if a knee exists, a final line
      `FULL_RATES <below> <at> <above>`; exit 0 if found, 3 if not.
  python knee.py last-saturated results/p3_pilot_low.tsv
      exit 0 if the most recent row is saturated, 1 otherwise.

Knee rule (fixed before the run): the lowest pilot rate where the cell is
saturated (completed-200 rate < 98% of offered, any dropped iteration, or any
timeout) OR the median p99 exceeds max(2 x baseline, baseline + 25 ms). The
baseline is the lowest p99 among unsaturated rates. Full rates are
knee // 2, knee, knee * 2.
"""
from __future__ import annotations

import csv
import statistics
import sys


def rows(path: str) -> list[dict]:
    with open(path, newline="") as fh:
        return [r for r in csv.DictReader(fh, delimiter="\t") if r.get("is_drift") == "0"]


def analyze(path: str) -> int:
    by_rate: dict[int, list[dict]] = {}
    for r in rows(path):
        by_rate.setdefault(int(r["rate"]), []).append(r)
    if not by_rate:
        print(f"no rows in {path}")
        return 3

    print(f"{'rate':>6} {'p99 med':>9} {'p99 min':>9} {'p99 max':>9} "
          f"{'ok/s med':>9} {'dropped':>8} {'timeouts':>9} status")
    table = []
    for rate in sorted(by_rate):
        rr = by_rate[rate]
        p99 = [float(r["p99"]) for r in rr]
        ok = statistics.median(float(r["rate_ok"]) for r in rr)
        drop = max(int(r["dropped"]) for r in rr)
        tmo = max(int(r["timeouts"]) for r in rr)
        sat = any(r["status"] == "saturated" for r in rr)
        med = statistics.median(p99)
        table.append((rate, med, sat))
        print(f"{rate:6d} {med:9.1f} {min(p99):9.1f} {max(p99):9.1f} "
              f"{ok:9.2f} {drop:8d} {tmo:9d} {'saturated' if sat else 'ok'}")

    stable = [t for t in table if not t[2]]
    if not stable:
        print("\nevery pilot rate is saturated, even the lowest; the host is not "
              "quiet or the model is far too large. No knee.")
        return 3
    baseline = min(t[1] for t in stable)
    threshold = max(2.0 * baseline, baseline + 25.0)
    knee = next((rate for rate, med, sat in table if sat or med > threshold), None)

    print(f"\nbaseline p99 {baseline:.1f} ms, latency threshold {threshold:.1f} ms")
    if knee is None:
        print("no knee inside the tested range")
        return 3
    below, above = max(1, knee // 2), knee * 2
    if below >= knee:
        print(f"knee {knee} rps is too low to place a below-capacity rate")
        return 3
    print(f"knee {knee} rps -> full run rates {below} {knee} {above}")
    print(f"FULL_RATES {below} {knee} {above}")
    return 0


def last_saturated(path: str) -> int:
    rr = rows(path)
    return 0 if rr and rr[-1]["status"] == "saturated" else 1


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("analyze", "last-saturated"):
        print(__doc__, file=sys.stderr)
        raise SystemExit(2)
    fn = analyze if sys.argv[1] == "analyze" else last_saturated
    raise SystemExit(fn(sys.argv[2]))
