"""
analysis/compile_census.py — compile the population census verdicts.

Reads analysis/out/census_out.jsonl (per-repo S1..S4 attributions from the
LLM census) and writes two artifacts:

  analysis/out/s2s3_variants.csv      flattened per-repo attribution table
  analysis/out/s3s4_census_summary.md strategy×strata rollup + S3/S4 candidate
                                       repo lists, in the S1..S4 nomenclature

Usage:
    .venv/bin/python analysis/compile_census.py [--n-schema </path/to/...>]

The S3-strata display names follow the frozen sample naming (st0..st3) while the
strategy names are S1..S4 — the collision-safe split documented in
docs/github_stratified_scan_stats.md.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CENSUS_OUT = ROOT / "out" / "census_out.jsonl"
SAMPLE_JSON = ROOT / "out" / "sample.json"
OUT_CSV = ROOT / "out" / "s2s3_variants.csv"
OUT_MD = ROOT / "out" / "s3s4_census_summary.md"

STRATUM_DISPLAY = {"S1": "0★", "S2": "1-9★", "S3": "10-99★", "S4": "100+★"}

SAMPLE_STRATUM = {}


def _load_sample() -> dict[str, str]:
    global SAMPLE_STRATUM
    if SAMPLE_STRATUM:
        return SAMPLE_STRATUM
    if SAMPLE_JSON.exists():
        data = json.loads(SAMPLE_JSON.read_text())
        for r in data.get("sampled", []):
            SAMPLE_STRATUM[r["full_name"]] = STRATUM_DISPLAY.get(r["stratum"], r["stratum"])
    return SAMPLE_STRATUM


def load_records() -> list[dict]:
    if not CENSUS_OUT.exists():
        return []
    recs = []
    for line in CENSUS_OUT.read_text().splitlines():
        if not line.strip():
            continue
        try:
            recs.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return recs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--census-out", default=str(CENSUS_OUT))
    ap.add_argument("--out-csv", default=str(OUT_CSV))
    ap.add_argument("--out-md", default=str(OUT_MD))
    args = ap.parse_args()

    recs = load_records()
    if not recs:
        print("[compile] census_out.jsonl empty/absent; nothing to compile (run the scan first).")
        return 1

    sample = _load_sample()
    csv_path = Path(args.out_csv)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["repo", "strategy", "zero_or_native_only", "s4_library",
                    "s3_mechanism", "evidence", "confident", "notes", "stratum", "in_sample"])
        for r in recs:
            w.writerow([
                r.get("full_name"),
                r.get("strategy"),
                r.get("zero_or_native_only"),
                r.get("s4_library", ""),
                r.get("s3_mechanism", ""),
                "|".join(r.get("evidence", []) or []),
                r.get("confident"),
                r.get("notes", ""),
                sample.get(r.get("full_name"), ""),
                bool(sample.get(r.get("full_name"))),
            ])

    # rollup
    strat = Counter(r.get("strategy") for r in recs)
    per_stratum: dict[str, Counter] = defaultdict(Counter)
    for r in recs:
        per_stratum[sample.get(r["full_name"], "other")][r.get("strategy")] += 1

    s3 = [r for r in recs if r.get("strategy") == "S3"]
    s4 = [r for r in recs if r.get("strategy") == "S4"]
    s4_libs = Counter(r.get("s4_library") for r in s4 if r.get("s4_library"))

    md = json.dumps({
        "n_records": len(recs),
        "all_population_scanned": len(recs) >= 2179,
        "strategy_counts": dict(strat),
        "per_stratum_counts": {k: dict(v) for k, v in sorted(per_stratum.items())},
        "s4_library_counts": dict(s4_libs),
        "n_s3_candidates": len(s3),
        "n_s4_candidates": len(s4),
        "s4_repos": [r["full_name"] for r in s4],
        "s3_repos": [r["full_name"] for r in s3][:200],
        "unparsed": sum(1 for r in recs if r.get("parse_error")),
    }, indent=2)
    Path(args.out_md).write_text(md + "\n")
    print(f"[compile] {len(recs)} records -> {csv_path} + {Path(args.out_md)}")
    print(f"[compile] strategy counts: {dict(strat)}")
    print(f"[compile] S4 libraries: {dict(s4_libs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())