"""analyze_c1c4_results.py — results analysis for the C1–C4 construct run.

Reads the Protocol-v1 `cells.csv` from the c1–c4 construct experiment (nine
arms on the generated ReviewGate-R read app, ladder 700–1200, K=5, randomised,
fresh process per cell, 5 drift references) and emits:

  * gate checks (failures, db integrity, window errors, drift stability),
  * per-(arm, rate) latency summaries on the PRIMARY metric `http_p99`
    (k6's sub-millisecond timer; `cell_*` is 1 ms-quantized),
  * the pre-registered prediction checks (§4.1 of PREREGISTRATION_c1c4.md),
  * a JSON artifact for downstream use.

The primary latency source is `http_*` per runner.py Amendment 11.

Usage:
  python analyze_c1c4_results.py --cells <path/to/cells.csv> --out <path.json>
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics as st
from collections import defaultdict
from itertools import combinations
from pathlib import Path

PATTERNS = ["zero_di", "c1_depends", "c2_security", "c3_annotated", "c4_yield"]
MODELS = ["sync", "async"]
RATES = [700, 800, 900, 1000, 1100, 1200]
PRIMARY = "http_p99"
LOAD_LIMIT_FID = 0.98

DEFAULT_CANDIDATES = [
    Path("analysis/syncasync/variants_c1c4/results_c1c4/main/cells.csv"),
    Path("/home/zain_khan/Documents/Fall'26/study_c1_4/variants_c1c4/"
         "results_c1c4/main/cells.csv"),
]


def num(value: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def load_rows(path: Path) -> list[dict]:
    with path.open() as fh:
        return list(csv.DictReader(fh))


def arms_present(rows: list[dict]) -> list[tuple[str, str]]:
    seen = []
    for pattern in PATTERNS:
        for model in MODELS:
            if any(r["pattern"] == pattern and r["model"] == model
                   for r in rows):
                seen.append((pattern, model))
    return seen


def is_drift(row: dict) -> bool:
    return row["band"] == "drift" or row["is_drift"] == "1"


def summarize(study: list[dict]) -> dict:
    buckets: dict[tuple[str, str, int], list[dict]] = defaultdict(list)
    for row in study:
        buckets[(row["pattern"], row["model"], int(row["rate"]))].append(row)

    out: dict = {}
    for (pattern, model, rate), cell_rows in buckets.items():
        def vals(key: str) -> list[float]:
            return [num(r[key]) for r in cell_rows if r[key] not in ("", None)]

        def med(key: str) -> float | None:
            v = vals(key)
            return round(st.median(v), 3) if v else None

        def spread(key: str) -> list[float] | None:
            v = vals(key)
            return [round(min(v), 3), round(max(v), 3)] if v else None

        out[f"{pattern}/{model}@{rate}"] = {
            "pattern": pattern, "model": model, "rate": rate,
            "reps": len(cell_rows),
            "http_p50_med": med("http_p50"),
            "http_p95_med": med("http_p95"),
            "http_p99_med": med("http_p99"),
            "http_p99_minmax": spread("http_p99"),
            "fidelity_med": med("load_fidelity"),
            "fidelity_min": round(min(vals("load_fidelity")), 4)
                            if vals("load_fidelity") else None,
            "window_errors_sum": int(sum(vals("window_errors"))),
            "window_error_rate_max": round(max(vals("window_error_rate")), 6)
                                     if vals("window_error_rate") else None,
            "achieved_rate_med": med("achieved_rate"),
        }
    return out


def perm_test_p(a: list[float], b: list[float]) -> float:
    """Two-sided exact permutation test on the difference of medians."""
    obs = abs(st.median(a) - st.median(b))
    pool = list(a) + list(b)
    n = len(a)
    total = 0
    extreme = 0
    for combo in combinations(range(len(pool)), n):
        chosen = [pool[i] for i in combo]
        rest = [pool[i] for i in range(len(pool)) if i not in combo]
        total += 1
        if abs(st.median(chosen) - st.median(rest)) >= obs - 1e-9:
            extreme += 1
    return round(extreme / total, 4) if total else float("nan")


def pairwise(study: list[dict]) -> dict:
    buckets: dict[tuple[str, str, int], list[float]] = defaultdict(list)
    for row in study:
        buckets[(row["pattern"], row["model"], int(row["rate"]))].append(
            num(row[PRIMARY]))

    result: dict = {}
    trios = {
        "sync": [("c1_depends", "c2_security"),
                 ("c1_depends", "c3_annotated"),
                 ("c2_security", "c3_annotated")],
        "async": [("c1_depends", "c2_security"),
                  ("c1_depends", "c3_annotated"),
                  ("c2_security", "c3_annotated"),
                  ("c1_depends", "c4_yield"),
                  ("c2_security", "c4_yield"),
                  ("c3_annotated", "c4_yield")],
    }
    for model, pairs in trios.items():
        for a, b in pairs:
            for rate in RATES:
                va = buckets.get((a, model, rate), [])
                vb = buckets.get((b, model, rate), [])
                if len(va) < 2 or len(vb) < 2:
                    continue
                ma, mb = st.median(va), st.median(vb)
                result[f"{a}_vs_{b}/{model}@{rate}"] = {
                    "arm_a": a, "arm_b": b, "model": model, "rate": rate,
                    "median_a": round(ma, 3), "median_b": round(mb, 3),
                    "diff_ab": round(ma - mb, 3),
                    "p_exact": perm_test_p(va, vb),
                }
    return result


def drift_rows(rows: list[dict]) -> list[dict]:
    drift = [r for r in rows if is_drift(r)]
    return [{
        "drift_index": r["drift_index"],
        "after_cell": r["after_cell"],
        "http_p99": num(r["http_p99"]),
        "fidelity": num(r["load_fidelity"]),
        "steal_jiffies": r["steal_jiffies"],
    } for r in drift]


def gates(rows: list[dict]) -> dict:
    study = [r for r in rows if not is_drift(r)]
    drift = [r for r in rows if is_drift(r)]
    db_flags = {r["db_unchanged"] for r in rows}
    drift_p99 = [num(r["http_p99"]) for r in drift]
    return {
        "total_cells": len(rows),
        "study_cells": len(study),
        "drift_cells": len(drift),
        "failed_cells": sum(int(r["failed"]) for r in rows),
        "timed_out_cells": sum(int(r["timed_out"]) for r in rows),
        "db_unchanged_all": db_flags == {"True"},
        "window_errors_total": int(sum(num(r["window_errors"]) for r in study)),
        "window_error_rate_max": round(max(num(r["window_error_rate"])
                                           for r in study), 6),
        "drift_p99_median": round(st.median(drift_p99), 3),
        "drift_p99_minmax": [round(min(drift_p99), 3), round(max(drift_p99), 3)],
        "steal_jiffies_total": sum(int(float(r["steal_jiffies"]))
                                   for r in rows if r["steal_jiffies"] not in ("", None)),
        "check_fails_total": int(sum(num(r["check_fails"]) for r in study)),
    }


def predictions(summary: dict) -> dict:
    def fi(arm: str, rate: int) -> float | None:
        return summary.get(f"{arm}@{rate}", {}).get("fidelity_min")

    def p99(arm: str, rate: int) -> float | None:
        return summary.get(f"{arm}@{rate}", {}).get("http_p99_med")

    async_onset = {}
    for pattern in PATTERNS:
        onset = None
        for rate in RATES:
            fid = fi(f"{pattern}/async", rate)
            if fid is not None and fid < LOAD_LIMIT_FID:
                onset = rate
                break
        async_onset[pattern] = onset

    sync_onset = {}
    for pattern in PATTERNS:
        onset = None
        for rate in RATES:
            fid = fi(f"{pattern}/sync", rate)
            if fid is not None and fid < LOAD_LIMIT_FID:
                onset = rate
                break
        sync_onset[pattern] = onset

    return {
        "async_degradation_onset_rate": async_onset,
        "sync_degradation_onset_rate": sync_onset,
        "c4_async_vs_c1_at_1000": {
            "c4": p99("c4_yield/async", 1000),
            "c1": p99("c1_depends/async", 1000),
            "c3": p99("c3_annotated/async", 1000),
        },
        "zero_di_sync_ladder": [p99("zero_di/sync", r) for r in RATES],
        "zero_di_async_ladder": [p99("zero_di/async", r) for r in RATES],
    }


def print_report(rows: list[dict], summary: dict, pairs: dict,
                 gate_data: dict, pred: dict) -> None:
    arms = arms_present([r for r in rows if not is_drift(r)])
    print("== GATES ==")
    for key, value in gate_data.items():
        print(f"  {key:28} {value}")
    print()
    print(f"== PRIMARY {PRIMARY} (median over K reps; ms) ==")
    header = "  {:13}{:6}|".format("arm", "model") + "".join(
        f"{r:>9}" for r in RATES)
    print(header)
    for pattern, model in arms:
        cells = []
        for rate in RATES:
            row = summary.get(f"{pattern}/{model}@{rate}")
            cells.append(f"{row['http_p99_med']:>9.2f}" if row and
                         row["http_p99_med"] is not None else f'{"-":>9}')
        print("  {:13}{:6}|".format(pattern, model) + "".join(cells))
    print()
    print("== PREDICTION-RELEVANT pairwise (exact permutation, p89) ==")
    for key, row in pairs.items():
        print(f"  {key:34} med {row['median_a']:8.2f} vs {row['median_b']:8.2f}"
              f"  diff {row['diff_ab']:8.2f}  p={row['p_exact']}")
    print()
    print("== DEGRADATION ONSET (first rate with fidelity_min < 0.98) ==")
    for pattern in PATTERNS:
        print(f"  {pattern:13} sync={str(pred['sync_degradation_onset_rate'][pattern]):>5}"
              f"  async={str(pred['async_degradation_onset_rate'][pattern]):>5}")


def resolve_cells(arg: str | None) -> Path:
    if arg:
        return Path(arg)
    for candidate in DEFAULT_CANDIDATES:
        if candidate.exists():
            return candidate
    raise SystemExit("cells.csv not found; pass --cells <path>")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    path = resolve_cells(args.cells)
    rows = load_rows(path)
    study = [r for r in rows if not is_drift(r)]

    summary = summarize(study)
    pairs = pairwise(study)
    gate_data = gates(rows)
    pred = predictions(summary)

    print_report(rows, summary, pairs, gate_data, pred)

    payload = {
        "source_cells": str(path),
        "primary_metric": PRIMARY,
        "gates": gate_data,
        "summary": summary,
        "pairwise": pairs,
        "predictions": pred,
    }
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2, sort_keys=True))
        print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
