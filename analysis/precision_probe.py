"""
analysis/precision_probe.py — Measure the construct extractor's precision and
within-file recall on the population it *claims* has DI.

WHY THIS EXISTS
---------------
Two gaps in the current evidence base:

1. `docs/audit_preregistration.md` §7 argues the construct extractor's false
   positives are handled "by structural argument... not by a separate sampling
   audit." So C1–C4 precision has never been measured on real repositories.
   §10.10 separately measured the *S3 manual-DI* detector at precision 0.667
   (n=15), which is below a 90% bar.

2. Recall has been probed only outside the extractor (see
   `analysis/recall_probe.py`, which re-scans the zero-construct population).
   Recall *within* files the extractor already processed is unmeasured: if the
   extractor records 3 `Depends` calls in a file that actually contains 5, the
   census under-counts silently.

Both are measurable without human raters, because the frozen reports record the
exact call site of every construct (line, column, argument, context function,
and whether it sits in a signature). This script reads the real source back.

  Precision.  For every recorded call site, does the source at that line really
              contain a FastAPI DI construct? A recorded site that does not is
              a false positive. This is the unit the census actually counts, so
              it is the unit worth reporting.

  Recall.     Re-parse the *same* files with an independent AST walk and compare
              call counts against the recorded counts. A file where the AST finds
              more DI constructs than were recorded is a within-file miss.

Caveats, stated because they bound what this can claim:
  - The recall side re-implements the same syntactic class the extractor targets,
    so it detects *count* disagreements, not constructs written in a style this
    walk also misses. It cannot see DI built dynamically.
  - Line numbers can drift if the working tree changed since extraction. A
    mismatched line is reported as `line_drift`, not as a false positive, and is
    excluded from the precision denominator.
  - Neither number is a substitute for the human rating in
    `docs/audit_preregistration.md` §3. This is a screening measurement that
    decides whether human rating is needed at all.

Outputs
-------
  analysis/out/precision_probe.csv    per-call-site verdicts
  analysis/out/precision_probe.md      digest with Wilson 95% intervals

Usage:
    uv run python analysis/precision_probe.py --sample 120
"""

from __future__ import annotations

import argparse
import ast
import csv
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "corpus" / "reports"
MANIFEST = ROOT / "corpus" / "manifest.json"
OUT = ROOT / "analysis" / "out"
SAMPLE_SEED = 20261001

DI_NAMES = {"Depends", "Security"}


def wilson_interval(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((centre - margin) / denom, (centre + margin) / denom)


def load_accepted() -> set[str]:
    return {r["full_name"] for r in json.loads(MANIFEST.read_text())["accepted"]}


def repo_dir(full_name: str) -> Path | None:
    candidate = ROOT / "study_repos" / "corpus" / full_name.replace("/", "__")
    return candidate if candidate.is_dir() else None


def count_constructs(tree: ast.AST) -> Counter:
    """Independent AST walk: count Depends/Security calls and Annotated[..., Depends].

    `Annotated[X, Depends(g)]` puts a *Call* in the subscript tuple, not a bare
    Name, so the walk has to look for a Depends/Security call among the slice
    elements of an Annotated subscript. A bare `Name` check silently reports 0
    for the type-alias form `Dep = Annotated[X, Depends(g)]`, which is a common
    C3 spelling -- that mistake reads as a recall failure when it is not one.
    """
    counts: Counter = Counter()

    def _call_name(node: ast.AST) -> str | None:
        if isinstance(node, ast.Call):
            return getattr(node.func, "id", None) or getattr(node.func, "attr", None)
        if isinstance(node, ast.Name):
            return node.id
        return None

    class V(ast.NodeVisitor):
        def visit_Call(self, node):
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if name in DI_NAMES:
                counts[name] += 1
            self.generic_visit(node)

        def visit_Subscript(self, node):
            base = getattr(node.value, "id", None)
            if base == "Annotated":
                sl = node.slice
                for el in (sl.elts if isinstance(sl, ast.Tuple) else [sl]):
                    if _call_name(el) in DI_NAMES:
                        counts["AnnotatedDepends"] += 1
                        break
            self.generic_visit(node)

    V().visit(tree)
    return counts


def line_looks_like_di(line_text: str, kind: str) -> bool:
    """Does this source line really hold the construct the report recorded?"""
    stripped = line_text.strip()
    if stripped.startswith("#"):
        return False
    if kind == "AnnotatedDepends":
        return "Annotated" in line_text and "Depends" in line_text
    return f"{kind}(" in line_text.replace(" ", "")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sample", type=int, default=120, help="repositories to sample")
    ap.add_argument("--seed", type=int, default=SAMPLE_SEED)
    ap.add_argument("--out-dir", type=Path, default=OUT)
    args = ap.parse_args()
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    accepted = load_accepted()

    # Collect every recorded call site in the accepted corpus.
    sites: list[dict] = []
    eligible: list[str] = []
    for path in sorted(REPORTS.glob("*.json")):
        report = json.loads(path.read_text())
        full_name = report["repo"]["name"].replace("__", "/", 1)
        if full_name not in accepted:
            continue
        agg = report.get("aggregate", {})
        if not (
            agg.get("depends_total", 0)
            or agg.get("security_total", 0)
            or agg.get("annotated_depends_total", 0)
        ):
            continue
        eligible.append(full_name)
        for fd in report.get("file_details", []):
            if fd.get("is_test") or not fd.get("imports_fastapi"):
                continue
            abs_path = fd.get("path", "")
            # Reports store absolute paths of the form
            #   <root>/study_repos/corpus/<owner>__<name>/<path in repo>
            # so everything after study_repos/ is already repo-directory-relative.
            rel = abs_path.split("/study_repos/", 1)[-1] if "/study_repos/" in abs_path else abs_path
            for kind, key in (
                ("Depends", "depends_calls"),
                ("Security", "security_calls"),
            ):
                for call in fd.get(key, []) or []:
                    sites.append(
                        {
                            "repo": full_name,
                            "rel_path": rel,
                            "kind": kind,
                            "line": call.get("line"),
                            "argument": call.get("argument"),
                            "in_signature": call.get("in_signature"),
                        }
                    )
            for call in fd.get("annotated_depends", []) or []:
                sites.append(
                    {
                        "repo": full_name,
                        "rel_path": rel,
                        "kind": "AnnotatedDepends",
                        "line": call.get("line") if isinstance(call, dict) else None,
                        "argument": call.get("type") if isinstance(call, dict) else None,
                        "in_signature": None,
                    }
                )

    print(f"repositories claiming DI : {len(eligible)}", file=sys.stderr)
    print(f"recorded call sites      : {len(sites)}", file=sys.stderr)

    rng = random.Random(args.seed)
    sample = sorted(rng.sample(eligible, min(args.sample, len(eligible))))
    by_repo: dict[str, list[dict]] = {}
    for s in sites:
        by_repo.setdefault(s["repo"], []).append(s)

    verdicts: list[dict] = []
    cache: dict[str, list[str]] = {}
    recall_rows: list[dict] = []

    for repo in sample:
        root = repo_dir(repo)
        if root is None:
            continue
        for site in by_repo.get(repo, []):
            src = ROOT / "study_repos" / site["rel_path"]
            if src in cache:
                lines = cache[src]
            else:
                try:
                    lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
                    cache[src] = lines
                except OSError:
                    lines = []
                    cache[src] = lines
            ln = site["line"]
            text = lines[ln - 1] if isinstance(ln, int) and 0 < ln <= len(lines) else None
            if text is None:
                verdict = "line_drift"
            elif line_looks_like_di(text, site["kind"]):
                verdict = "confirmed"
            else:
                # The line may be part of a multi-line call whose head is above.
                window = "\n".join(lines[max(0, ln - 4) : ln]) if isinstance(ln, int) else ""
                verdict = "confirmed_multiline" if line_looks_like_di(window, site["kind"]) else "false_positive"
            site = dict(site, verdict=verdict, source_line=(text or "").strip()[:100])
            verdicts.append(site)

        # Within-file recall: re-parse each production file exactly once and
        # compare the recorded count for that file against a fresh AST walk.
        per_file_recorded: Counter = Counter()
        files_touched: list[str] = []
        for site in by_repo.get(repo, []):
            per_file_recorded[(site["rel_path"], site["kind"])] += 1
            if site["rel_path"] not in files_touched:
                files_touched.append(site["rel_path"])

        for rel_path in files_touched:
            src = ROOT / "study_repos" / rel_path
            if not src.exists():
                continue
            try:
                tree = ast.parse(src.read_text(encoding="utf-8", errors="replace"))
            except (OSError, SyntaxError, ValueError):
                continue
            fresh = count_constructs(tree)
            for kind in ("Depends", "Security", "AnnotatedDepends"):
                recorded_here = per_file_recorded[(rel_path, kind)]
                if recorded_here != fresh[kind]:
                    recall_rows.append(
                        {
                            "repo": repo,
                            "rel_path": rel_path,
                            "kind": kind,
                            "recorded": recorded_here,
                            "ast_found": fresh[kind],
                        }
                    )

    fields = ["repo", "rel_path", "kind", "line", "argument", "in_signature", "verdict", "source_line"]
    with (out_dir / "precision_probe.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for v in sorted(verdicts, key=lambda r: (r["repo"], r["rel_path"], r["line"] or 0)):
            w.writerow(v)

    counts = Counter(v["verdict"] for v in verdicts)
    confirmed = counts["confirmed"] + counts["confirmed_multiline"]
    checkable = confirmed + counts["false_positive"]
    p_lo, p_hi = wilson_interval(confirmed, checkable) if checkable else (float("nan"),) * 2

    # Within-file recall denominator: files whose recorded count matched.
    files_compared = len({(r["repo"], r["rel_path"]) for r in recall_rows}) or 0
    all_files = len({(s["repo"], s["rel_path"]) for s in verdicts})
    agreeing_files = all_files - files_compared

    digest = f"""# Precision probe — C1–C4 construct extractor

Generated by `analysis/precision_probe.py --sample {len(sample)}` (seed {args.seed}).

## Precision: are recorded call sites real?

- Sampled repositories claiming DI: **{len(sample)}** of {len(eligible)}
- Recorded call sites examined: **{len(verdicts)}**
- Confirmed at the recorded line: **{confirmed}**
- False positives: **{counts['false_positive']}**
- Line drift (source moved since extraction, excluded): **{counts['line_drift']}**

**Precision = {confirmed}/{checkable} = {100 * confirmed / checkable:.2f}%**
(Wilson 95% CI {100 * p_lo:.2f}%–{100 * p_hi:.2f}%) over {checkable} checkable sites.

Verdict against a 90% bar: **{'PASS' if p_lo >= 0.90 else ('MARGINAL' if confirmed / checkable >= 0.90 else 'FAIL')}**.
A CI lower bound at or above 0.90 is required to state precision ≥ 90% without
qualification.

## Recall: within files the extractor already processed

- Files compared: **{all_files}**
- Files where a fresh AST walk agreed with the recorded count: **{agreeing_files}**
- Files with a count disagreement: **{files_compared}**

{('Disagreements:' if recall_rows else 'No count disagreements.')}
"""
    if recall_rows:
        digest += "\n| repo | file | kind | recorded | AST found |\n|---|---|---|---:|---:|\n"
        for r in sorted(recall_rows, key=lambda r: (r["repo"], r["rel_path"], r["kind"]))[:40]:
            digest += f"| {r['repo']} | `{r['rel_path'][-48:]}` | {r['kind']} | {r['recorded']} | {r['ast_found']} |\n"
        if len(recall_rows) > 40:
            digest += f"\n_{len(recall_rows) - 40} more in `analysis/out/precision_probe.csv`._\n"

    digest += f"""
## What this does not establish

This is a screening measurement, not the human rating in
`docs/audit_preregistration.md` §3. The recall side re-implements the same
syntactic class the extractor targets, so it detects count disagreements only,
not styles both walks miss. The S3 manual-DI detector's precision (0.667, n=15,
`docs/audit_preregistration.md` §10.10) is **not** re-measured here and remains
below a 90% bar.
"""
    (out_dir / "precision_probe.md").write_text(digest)
    print(digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
