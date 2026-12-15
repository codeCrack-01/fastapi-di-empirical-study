"""run_c1c4.py -- drive the c1-c4 construct-spelling ladder.

Companion to run_matrix.py (which drives the Tier-1 mechanism study). This
driver is deliberately separate so the Tier-1 machinery -- the 5-arm allowlist in
runner.ARM(), run_matrix's arm-innermost blocking, the 200-1200 shared ladder --
is untouched. What differs, all by preregistration:

  arms     zero_di / c1_depends / c2_security / c3_annotated (sync+async)
           + c4_yield (async only)                         = 9 apps
  ladder   700, 800, 900, 1000, 1100, 1200 req/s (6 rungs)
  reps     K = 5 uniformly at every rung
  order    RANDOMISED (seeded), so a host drift or warm-up trend cannot align
           with one arm's ladder position. The seed is fixed and recorded in
           plan.json so resume recomputes the identical order.
  drift    zero_di/sync @ 700, 5 cells, diagnostic only

Cells: 6 rungs x 5 reps x 9 apps = 270 study + 5 drift = 275.

A cell is a fresh pinned uvicorn process + one k6 run (warmup 10 / window 30 /
cooldown 12, ~52.7s measured), DB hashed before/after. The module path is
variants_c1c4.apps_c1c4.{pattern}.{model}.app:app, passed straight to
runner.run_ramp(), which accepts any module string.

    python variants_c1c4/run_c1c4.py --plan       # print the ordered plan + estimate
    python variants_c1c4/run_c1c4.py --smoke      # 1 rep, harness only
    python variants_c1c4/run_c1c4.py --main       # the study ladder
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent          # variants_c1c4/
SYNCASYNC = HERE.parent
sys.path.insert(0, str(SYNCASYNC))
sys.path.insert(0, str(HERE))

import run_matrix as rm  # noqa: E402
from runner import (  # noqa: E402
    WARMUP_S, WINDOW_S, COOLDOWN_S, OFFLINE_CORES, PLAN_TYPE,
    assert_disjoint, run_ramp, sha256_db, steal_from_proc_stat,
)
import gen_c1c4  # noqa: E402

ARMS = gen_c1c4.ARMS

LADDER = [700, 800, 900, 1000, 1100, 1200]
REPS = 5
SMOKE_REPS = 1
SMOKE_LADDER = [700]  # harness sanity only: each app boots + one k6 window
ORDER_SEED = 20261012
DRIFT_REF_ARM = "zero_di/sync"
DRIFT_REF_RATE = 700
DRIFT_REF_COUNT = 5
MAX_ATTEMPTS = rm.MAX_ATTEMPTS
FIELDS = rm.FIELDS

# measured per-cell wall time from the Tier-1 study (mean over 965 cells)
TIER1_CELLS = SYNCASYNC / "results_5arm_20261002_1653" / "cells.csv"
FALLBACK_CELL_S = 52.7


def arm_module(pattern: str, model: str) -> str:
    return f"variants_c1c4.apps_c1c4.{pattern}.{model}.app:app"


def build_plan(smoke: bool = False) -> list[dict]:
    """rate-major -> rep -> arm, then SEEDED SHUFFLE.

    The shuffle is what makes the order randomised; the fixed seed is what makes
    it reproducible, so resume finds the same sequence.
    """
    reps = SMOKE_REPS if smoke else REPS
    ladder = SMOKE_LADDER if smoke else LADDER
    cells: list[dict] = []
    for rate in ladder:
        for rep in range(reps):
            for pattern, model in ARMS:
                cells.append({
                    "condition": f"{pattern}/{model}@{rate}",
                    "pattern": pattern, "model": model,
                    "rate": rate, "band": "ladder", "rep": rep,
                })
    random.Random(ORDER_SEED).shuffle(cells)
    return cells


def make_drift_cell(idx: int, after_cell: int, n_study: int) -> dict:
    pattern, model = DRIFT_REF_ARM.split("/")
    return {
        "condition": f"driftref/{DRIFT_REF_ARM}@{DRIFT_REF_RATE}",
        "pattern": pattern, "model": model,
        "rate": DRIFT_REF_RATE, "band": "drift", "rep": idx,
        "is_drift": 1, "drift_index": idx, "after_cell": after_cell,
        "n_study": n_study,
    }


def interleave_drift(cells: list[dict]) -> list[dict]:
    if DRIFT_REF_COUNT <= 0 or not cells:
        return cells
    n = len(cells)
    step = max(1, n // DRIFT_REF_COUNT)
    out: list[dict] = []
    d = 0
    for i, c in enumerate(cells):
        if i % step == 0 and d < DRIFT_REF_COUNT - 1:
            out.append(make_drift_cell(d, i, n))
            d += 1
        out.append(c)
    if d < DRIFT_REF_COUNT:
        out.append(make_drift_cell(d, n, n))
    return out


def measured_cell_seconds() -> float:
    if not TIER1_CELLS.exists():
        return FALLBACK_CELL_S
    vals = []
    with open(TIER1_CELLS) as fh:
        for row in csv.DictReader(fh):
            if row.get("failed") in ("0", "False", ""):
                try:
                    vals.append(float(row["wall_seconds"]))
                except (KeyError, ValueError):
                    pass
    return (sum(vals) / len(vals)) if vals else FALLBACK_CELL_S


def run_one_cell(cell: dict, port0: int, tag: str) -> tuple[dict, dict | None]:
    """Same shape as run_matrix.run_one_cell, but the module path is the variant
    app and the ARM allowlist is bypassed."""
    safe = re.sub(r"[^A-Za-z0-9._@+-]", "-", cell["condition"])
    t0 = time.time()
    attempt = cell["attempt"]
    try:
        rm.check_rate_is_usable(cell)
        steal_before = steal_from_proc_stat()
        res = run_ramp(arm_module(cell["pattern"], cell["model"]), port0,
                       cell["rate"], WINDOW_S, WARMUP_S, COOLDOWN_S,
                       tag=f"{tag}-{safe}-a{attempt}")
        steal_after = steal_from_proc_stat()
        host = rm.host_facts_cached()
        host_steal = ((steal_after - steal_before)
                      if (steal_before is not None and steal_after is not None)
                      else None)
    except BaseException as exc:  # noqa: BLE001
        row = {f: "" for f in FIELDS}
        row.update({
            "condition": cell["condition"], "pattern": cell["pattern"],
            "model": cell["model"], "rate": cell["rate"],
            "band": cell.get("band", ""), "rep": cell["rep"], "attempt": attempt,
            "is_drift": cell.get("is_drift", 0),
            "drift_index": cell.get("drift_index", ""),
            "after_cell": cell.get("after_cell", ""),
            "failed": 1, "failure_reason": f"{type(exc).__name__}: {exc}"[:200],
            "wall_seconds": round(time.time() - t0, 1),
        })
        return row, exc

    w = res.window or {}
    c = res.cell or {}
    h = res.http or {}
    e = res.extra or {}
    failed = 1 if res.timed_out else 0
    reason = "wall-clock cap" if res.timed_out else ""
    row = {
        "condition": cell["condition"], "pattern": cell["pattern"],
        "model": cell["model"], "rate": cell["rate"],
        "band": cell.get("band", ""), "rep": cell["rep"], "attempt": attempt,
        "is_drift": cell.get("is_drift", 0),
        "drift_index": cell.get("drift_index", ""),
        "after_cell": cell.get("after_cell", ""),
        "failed": failed, "failure_reason": reason,
        "cell_p50": c.get("p50"), "cell_p95": c.get("p95"),
        "cell_p99": c.get("p99"), "cell_max": c.get("max"),
        "cell_count": c.get("count"),
        "http_p50": h.get("p50"), "http_p95": h.get("p95"),
        "http_p99": h.get("p99"), "http_max": h.get("max"),
        "http_count": h.get("count"),
        "window_p50": w.get("p50"), "window_p95": w.get("p95"),
        "window_p99": w.get("p99"),
        "window_mean": w.get("mean"), "window_max": w.get("max"),
        "window_requests": e.get("window_requests"),
        "window_errors": e.get("window_errors"),
        "window_error_rate": e.get("window_error_rate"),
        "load_fidelity": res.load_fidelity if res.load_fidelity is not None
                         else res.achieved,
        "dropped_iterations": res.dropped_iterations,
        "offered_rate": res.rate,
        "achieved_rate": round(res.rate * res.achieved, 2) if res.rate else None,
        "check_fails": (res.checks or {}).get("fails"),
        "cpu_seconds": res.cpu_seconds,
        "cpu_seconds_per_req": e.get("cpu_seconds_per_req"),
        "rss_peak_mb": res.rss_peak_mb, "startup_ms": res.startup_ms,
        "db_sha256_before": res.db_sha256_before,
        "db_sha256_after": res.db_sha256_after,
        "db_unchanged": res.db_unchanged, "returncode": res.returncode,
        "timed_out": int(res.timed_out),
        "wall_seconds": round(time.time() - t0, 1),
        "steal_jiffies": host_steal,
        "plan_type": PLAN_TYPE,
        "host_cpu_model": host.get("cpu_model"),
        "host_physical_cores": host.get("physical_cores"),
        "host_logical_cpus_online": host.get("logical_cpus_online"),
        "host_mem_total": host.get("mem_total"),
        "host_kernel": host.get("kernel"),
        "offline_cores": OFFLINE_CORES,
    }
    return row, None


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--smoke", action="store_true", help="1 rep, harness only")
    g.add_argument("--main", action="store_true", help="the study ladder")
    g.add_argument("--plan", action="store_true", help="print plan + estimate, run nothing")
    ap.add_argument("--port0", type=int, default=8900)
    ap.add_argument("--max-cells", type=int, default=0)
    ap.add_argument("--no-drift", action="store_true")
    ap.add_argument("--notify-url", default=os.environ.get("SYNCASYNC_NOTIFY_URL"))
    ap.add_argument("--notify-every", type=int, default=10)
    args = ap.parse_args()

    smoke = args.smoke
    tag = "c1c4-smoke" if smoke else "c1c4-main"
    outdir = HERE / "results_c1c4" / ("smoke" if smoke else "main")
    outdir.mkdir(parents=True, exist_ok=True)

    study = build_plan(smoke)
    n_study = len(study)
    no_drift = args.no_drift or smoke
    cells = study if no_drift else interleave_drift(study)

    cell_s = measured_cell_seconds()
    est_s = len(cells) * cell_s

    ladder = SMOKE_LADDER if smoke else LADDER
    print(f"run   tag={tag}  arms={len(ARMS)}  ladder={ladder}  K={SMOKE_REPS if smoke else REPS}")
    print(f"      study_cells={n_study} drift={0 if no_drift else DRIFT_REF_COUNT} "
          f"total={len(cells)}")
    print(f"order RANDOMISED seed={ORDER_SEED} (recorded in plan.json; resume is exact)")
    print(f"time  measured {cell_s:.1f}s/cell  ->  estimate {est_s/3600:.2f}h "
          f"({est_s/60:.0f} min) for {len(cells)} cells")

    (outdir / "plan.json").write_text(json.dumps({
        "design": "c1-c4 construct-spelling ladder",
        "arms": [f"{p}/{m}" for p, m in ARMS],
        "ladder": ladder, "reps": SMOKE_REPS if smoke else REPS,
        "order": "seeded shuffle",
        "order_seed": ORDER_SEED,
        "drift_ref": {"arm": DRIFT_REF_ARM, "rate": DRIFT_REF_RATE,
                      "count": 0 if no_drift else DRIFT_REF_COUNT,
                      "role": "host-drift diagnostic only; excluded from analysis"},
        "study_cells": n_study, "total_cells": len(cells),
        "measured_cell_seconds": round(cell_s, 2),
        "estimated_seconds": round(est_s, 1),
        "estimated_hours": round(est_s / 3600, 2),
        "workers": 1, "warmup_s": WARMUP_S, "window_s": WINDOW_S,
        "cooldown_s": COOLDOWN_S,
        "ordered_conditions": [
            {"condition": c["condition"], "rep": c["rep"], "rate": c["rate"],
             "is_drift": c.get("is_drift", 0)}
            for c in cells
        ],
    }, indent=2))
    print(f"plan  written {outdir/'plan.json'}")

    if args.plan:
        print("\nordered plan:")
        for i, c in enumerate(cells):
            dr = f" DRIFT-REF#{c['drift_index']} after_cell={c['after_cell']}" if c.get("is_drift") else ""
            print(f"  [{i+1:3d}/{len(cells)}] {c['condition']:34s} "
                  f"rep={c['rep']} rate={c['rate']}{dr}")
        print(f"\nfirst cell {cells[0]['condition']}  last cell {cells[-1]['condition']}")
        return 0

    assert_disjoint()

    csv_path = outdir / "cells.csv"
    done, attempts, exhausted = rm.read_existing(csv_path)
    if done:
        print(f"resume: {len(done)} successful cells already recorded, "
              f"{exhausted} permanently failed after {MAX_ATTEMPTS} attempts")

    fh = open(csv_path, "a", newline="")
    writer = csv.DictWriter(fh, fieldnames=FIELDS)
    if not attempts:
        writer.writeheader()
        fh.flush()

    db_before_first = sha256_db()
    t_start = time.time()
    n = ok = bad = skipped = 0
    try:
        for cell in cells:
            key = (cell["condition"], str(cell["rep"]))
            if key in done:
                skipped += 1
                continue
            if attempts.get(key, 0) >= MAX_ATTEMPTS:
                print(f"  SKIP {key} exhausted {MAX_ATTEMPTS} attempts", file=sys.stderr)
                skipped += 1
                continue
            cell["attempt"] = attempts.get(key, 0) + 1

            row, exc = run_one_cell(cell, args.port0, tag)
            writer.writerow(row)
            fh.flush()
            attempts[key] = cell["attempt"]
            n += 1

            if rm.no_latency_contradiction(row):
                print("FATAL: cell served the offered load but produced no latency "
                      f"sample; stopping at {cell['condition']} rep={cell['rep']}",
                      file=sys.stderr)
                rm.notify(args.notify_url, "failed",
                          f"no latency sample at {cell['condition']}; run halted")
                return 3

            if row["failed"]:
                bad += 1
            else:
                ok += 1
                done.add(key)

            if row["failed"] == 0 and not row["db_unchanged"]:
                print("FATAL: database hash changed mid-run; stopping", file=sys.stderr)
                rm.notify(args.notify_url, "failed",
                          f"db hash changed at {cell['condition']}; run halted")
                return 2

            if row["is_drift"] or n == 1 or n % max(1, args.notify_every) == 0:
                el = time.time() - t_start
                eta = (el / n) * (len(cells) - n) if n else 0
                if row["is_drift"]:
                    print(f"  [{n}/{len(cells)}] DRIFT-REF #{row['drift_index']} "
                          f"after_cell={row['after_cell']} p99={row['http_p99']}ms "
                          f"fid={row['load_fidelity']} elapsed={el/60:.1f}m", flush=True)
                else:
                    print(f"  [{n}/{len(cells)}] {row['condition']} "
                          f"p99={row['http_p99']}ms fid={row['load_fidelity']} "
                          f"{'FAILED ' if row['failed'] else ''}"
                          f"elapsed={el/60:.1f}m eta={eta/60:.0f}m", flush=True)
                rm.notify(args.notify_url, "progress",
                          f"{n}/{len(cells)} {row['condition']} p99={row['http_p99']}ms "
                          f"elapsed={el/60:.0f}m eta={eta/60:.0f}m")

            if args.max_cells and n >= args.max_cells:
                print(f"stopping at --max-cells {n}; {len(done)} of {len(cells)} recorded",
                      flush=True)
                break
    finally:
        fh.close()

    db_after = sha256_db()
    print(f"\ndone  ran={n} ok={ok} failed={bad} skipped={skipped} "
          f"in {(time.time()-t_start)/3600:.2f}h")
    print(f"db    {db_before_first[:16]} -> {db_after[:16]} "
          f"unchanged={db_before_first == db_after}")
    print(f"csv   {csv_path}")

    if ok == 0 and n > 0:
        print("FATAL: every attempted cell failed -- environment fault.", file=sys.stderr)
        return 3
    if bad >= 20 and bad >= 0.5 * n:
        print(f"FATAL: {bad}/{n} cells failed; aborting.", file=sys.stderr)
        return 3
    if bad:
        rm.notify(args.notify_url, "needs_input",
                  f"{bad} cell(s) failed; re-run to retry them")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
