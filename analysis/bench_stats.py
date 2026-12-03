"""Uncertainty analysis for the graded band of the final five-arm benchmark.

The descriptive table reports the median p99 of all 48 measurement cells per
arm inside the graded band (600-900 req/s).  Medians alone cannot support a
statement such as "statistically indistinguishable", so this script adds:

  t12  bootstrap 95% CI for each arm's band median p99
  t13  bootstrap 95% CI for the ratio against the no-DI baseline, with an
       explicit verdict column that never asserts equivalence from a CI alone

Method.  Nonparametric bootstrap over the measurement cells within each
(arm, model) stratum, B = 20000, percentile intervals.  Cells are resampled
independently for the two arms being compared.  Because each cell is an
independent measurement window, this treats within-band repetition as the
resampling unit and deliberately does not adjust for a shared host, which
threats.tex discusses separately.

A ratio is called "indistinguishable" only when the whole 95% interval lies
within 1.00 +/- 0.10.  Any interval touching or crossing 1.00 is reported as
"not separated at this sample size", which is the weaker, defensible claim.

Usage:  python3 analysis/bench_stats.py
"""

from __future__ import annotations

import csv
import io
import math
import statistics
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CELLS = ROOT / "analysis/syncasync/results_5arm_20261002_1653/cells.csv"
TABLES = ROOT / "paper/tables"
TABLES.mkdir(parents=True, exist_ok=True)

GRADED = ("600", "700", "800", "900")
CLEAN = 0.95
B = 20000
SEED = 20261002
BAND_WIDTH = 0.10  # +/- this fraction of 1.00 counts as indistinguishable

ARMS = [
    ("s1_direct", "No DI (direct)"),
    ("s2_depends", "FastAPI Depends"),
    ("s3_middleware", "Middleware / request.state"),
    ("s4_container", "dependency-injector"),
    ("s4_dishka", "Dishka"),
]

rows = [r for r in csv.DictReader(open(CELLS)) if r["failed"] == "0" and r["is_drift"] == "0"]

strata: dict[tuple[str, str], np.ndarray] = {}
for pattern, _ in ARMS:
    for model in ("sync", "async"):
        vals = [float(r["cell_p99"]) for r in rows
                if r["pattern"] == pattern and r["model"] == model
                and r["rate"] in GRADED and r["cell_p99"] not in ("", None)]
        strata[(pattern, model)] = np.array(vals, dtype=float)

assert all(len(v) == 48 for v in strata.values()), {k: len(v) for k, v in strata.items()}

rng = np.random.default_rng(SEED)


def boot_median(values: np.ndarray) -> np.ndarray:
    idx = rng.integers(0, len(values), size=(B, len(values)))
    return np.median(values[idx], axis=1)


BOOT = {k: boot_median(v) for k, v in strata.items()}
MED = {k: statistics.median(v) for k, v in strata.items()}


def pct(a, q):
    return float(np.percentile(a, q))


# ------------------------------------------------------------------ t12
def esc(s):
    return str(s).replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")


def _csv_text(header, rows) -> str:
    """Render a CSV with RFC 4180 quoting. See paper_tables._csv_text.

    Both bootstrap tables in this script emit a "[1.67, 2.60]" cell, so the
    bare-join version shipped a Verdict column that csv.DictReader read as
    "2.60]" -- a wrong value, not a missing one, which is the worst failure mode
    for a reproducibility artifact.
    """
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def emit(name, header, body, caption, label, notes=()):
    (TABLES / f"{name}.csv").write_text(_csv_text(header, body), encoding="utf-8")
    out = [f"% {caption}", r"\begin{table}[t]", r"\centering",
           f"\\caption{{{esc(caption)}}}", f"\\label{{{label}}}", r"\small",
           r"\begin{tabular}{l" + "r" * (len(header) - 1) + "}", r"\toprule",
           " & ".join(esc(h) for h in header) + r" \\", r"\midrule"]
    for r in body:
        out.append(" & ".join(esc(c) for c in r) + r" \\")
    out += [r"\bottomrule", r"\end{tabular}"]
    if notes:
        out.append("\\begin{minipage}{0.95\\linewidth}\\footnotesize " +
                   " ".join(esc(n) for n in notes) + "\\end{minipage}")
    out.append(r"\end{table}")
    (TABLES / f"{name}.tex").write_text("\n".join(out) + "\n")
    md = [f"**{caption}**  ", f"_{label}_", "",
          "| " + " | ".join(str(h) for h in header) + " |",
          "|" + "|".join(["---"] * len(header)) + "|"]
    md += ["| " + " | ".join(str(c) for c in r) + " |" for r in body]
    if notes:
        md += ["", *[f"> {n}" for n in notes]]
    (TABLES / f"{name}.md").write_text("\n".join(md) + "\n")
    return md


t12 = []
for pattern, label in ARMS:
    for model in ("sync", "async"):
        k = (pattern, model)
        t12.append([f"{label} ({model})", f"{MED[k]:.1f}",
                    f"[{pct(BOOT[k], 2.5):.1f}, {pct(BOOT[k], 97.5):.1f}]",
                    f"[{pct(BOOT[k], 16):.1f}, {pct(BOOT[k], 84):.1f}]"])
md12 = emit("t12_band_ci",
            ["Strategy (model)", "Median p99 (ms)", "95% bootstrap CI", "50% central interval"],
            t12,
            "RQ3: bootstrap uncertainty for graded-band p99 latency.",
            "tab:band_ci",
            notes=[f"{B:,} resamples of the 48 measurement cells in the band, "
                   "percentile method. Confidence intervals describe measurement "
                   "repetition only and do not account for the shared host."])

# ------------------------------------------------------------------ t13
t13 = []
for pattern, label in ARMS[1:]:
    for model in ("sync", "async"):
        a, b = strata[(pattern, model)], strata[("s1_direct", model)]
        # paired-index bootstrap on the ratio of medians
        ia = rng.integers(0, len(a), size=(B, len(a)))
        ib = rng.integers(0, len(b), size=(B, len(b)))
        ratio = np.median(a[ia], axis=1) / np.median(b[ib], axis=1)
        point = MED[(pattern, model)] / MED[("s1_direct", model)]
        lo, hi = pct(ratio, 2.5), pct(ratio, 97.5)
        if lo > 1 + BAND_WIDTH:
            verdict = "slower than no DI"
        elif hi < 1 - BAND_WIDTH:
            verdict = "faster than no DI"
        else:
            verdict = "not separated"
        t13.append([f"{label} ({model})", f"{point:.2f}x",
                    f"[{lo:.2f}, {hi:.2f}]", verdict])
md13 = emit("t13_band_ratio_ci",
            ["Strategy (model)", "Ratio to no DI", "95% bootstrap CI", "Verdict"],
            t13,
            "RQ3: relative cost of each strategy against the no-DI baseline.",
            "tab:ratio_ci",
            notes=["Verdict 'not separated' means the interval covers the baseline; "
                   f"it is not a claim of equivalence. Ratios within "
                   f"{BAND_WIDTH:.0%} of 1.00 are treated as overlapping."])

print(f"t12 rows: {len(t12)}   t13 rows: {len(t13)}")
print("\n".join(md12[3:]))
print()
print("\n".join(md13[3:]))