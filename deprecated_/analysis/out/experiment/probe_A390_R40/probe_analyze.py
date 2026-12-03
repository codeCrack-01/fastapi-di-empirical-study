"""probe_analyze.py — sub-study analysis for the A.390 saturation probe (R=40).

Follow-up to the R=5 mock-tier matrix (results_matrix_01.md). The A.390 cell was
underpowered (R=5, bimodal p50s, sigma~78ms) so the CI spanned roughly +-68ms
and no strategy contrast could be resolved. This probe re-runs the single cell
A.390 at higher R on a fresh, same-spec Vultr box (vhf-4c-16gb, Debian 13,
py3.13.5, k6 2.2.0) and reports:

  1. paired bootstrap 95% CI on median difference vs S0 (same pairing rule as
     analyze.py: same-index superblock pairing, percentile bootstrap, seed 42);
  2. CI *width* so the bounded-claim is explicit;
  3. Wilson 95% CI on per-strategy http_error_rate (proportion estimate, so
     "0 events" becomes an interval not a point).

No post-hoc carving: every rep that ran appears in the tables.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import defaultdict
from pathlib import Path

THRESHOLD_MS = 0.5  # preregistered run-level standard-error bar


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score 95% CI for a binomial proportion k/n (adds 0-width guard)."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def bootstrap_ci(diffs, n=10000, seed=42, alpha=0.05):
    rng = random.Random(seed)
    means = []
    for _ in range(n):
        s = rng.choices(diffs, k=len(diffs))
        means.append(sum(s) / len(s))
    means.sort()
    lo = means[int(alpha / 2 * n)]
    hi = means[int((1 - alpha / 2) * n)]
    return lo, hi


def load(path: Path) -> list[dict]:
    with open(path) as f:
        return list(csv.DictReader(f))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--rate", type=float, default=390.0)
    ap.add_argument("--mode", default="A")
    ap.add_argument("--counts", help="probe_error_counts.json (requests/errors per strategy)")
    args = ap.parse_args()

    runs = [r for r in load(Path(args.runs))
            if float(r["rate"]) == args.rate and r["mode"] == args.mode]
    cells = defaultdict(list)
    for r in runs:
        cells[r["strategy"]].append(r)

    strategies = ["s0", "s1", "s2", "s3"]
    print(f"Probe: mode {args.mode} @ {args.rate:g} rps | reps per strategy:")
    for s in strategies:
        print(f"  {s}: n={len(cells[s])}")

    print("\n## Rep-level A.390 summary (sorted p50ms per strategy)")
    for s in strategies:
        p50s = sorted(float(r["window_p50"]) for r in cells[s])
        med = p50s[len(p50s) // 2]
        print(f"  {s}: median_p50={med:7.1f}  p50s={[round(v,1) for v in p50s]}")

    print("\n## Paired bootstrap 95% CI vs S0 (mean of paired diffs, seed=42)")
    s0 = cells["s0"]
    for s in strategies[1:]:
        other = cells[s]
        n = min(len(s0), len(other))
        diffs = [float(a["window_p50"]) - float(b["window_p50"])
                 for a, b in zip(other[:n], s0[:n])]
        diff = sum(diffs) / len(diffs)
        lo, hi = bootstrap_ci(diffs)
        width = hi - lo
        clear = "CLEARS" if (lo > THRESHOLD_MS or hi < -THRESHOLD_MS) else "within SE"
        print(f"  {s} vs S0 | diff={diff:+7.2f} | CI [{lo:+8.2f}, {hi:+8.2f}] "
              f"| width={width:6.1f}ms | {clear}")

    print("\n## http_error_rate + Wilson 95% CI")
    counts = {}
    if args.counts and Path(args.counts).exists():
        counts = json.loads(Path(args.counts).read_text())
        counts = {("s" + k if not k.startswith("s") else k): v for k, v in counts.items()}
        print("  (denominator from box-side per-run k6 CSV: lat_window_measure)")
    for s in strategies:
        if s in counts:
            k = counts[s]["errors"]
            n = counts[s]["requests"]
        else:
            k = 0.0
            n = 0.0
            for r in cells[s]:
                try:
                    e = float(r["http_error_rate"])
                    c = float(r["window_count"])
                except (TypeError, ValueError):
                    continue
                k += e * c
                n += c
        lo, hi = wilson(int(k), int(n))
        pct = k / n * 100.0 if n else float("nan")
        print(f"  {s}: {int(k)}/{int(n)} = {pct:.4f}%  Wilson [{lo*100:.4f}%, {hi*100:.4f}%]")

    print("\n## Resources (mean over reps)")
    for s in strategies:
        rss = [float(r["rss_avg_mb"]) for r in cells[s]]
        cpu = [float(r["cpu_usr_pct"]) for r in cells[s]]
        amb = [float(r["ambient_load"]) for r in cells[s]]
        print(f"  {s}: rss_avg={sum(rss)/len(rss):7.1f}MB  cpu_us={sum(cpu)/len(cpu):5.1f}%  "
              f"ambient={sum(amb)/len(amb):.2f}")


if __name__ == "__main__":
    main()