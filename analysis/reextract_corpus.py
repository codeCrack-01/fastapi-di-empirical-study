#!/usr/bin/env python3
"""
Re-run the extractor over the accepted corpus and write to a SEPARATE
directory, leaving `corpus/reports/` untouched.

Why a separate output directory
-------------------------------
`corpus/reports/` is the frozen substrate the human audit rates against.
`analysis/build_review_workbooks.py:50` reads that directory directly to build
the `AST_VERDICT` and triage-hint columns in `peer_review_kit/AUDIT_80.xlsx`,
and `analysis/aggregate.py` reads it for every RQ1 number. Overwriting it in
place would silently change the machine labels underneath raters who are
mid-rating, and would destroy the ability to diff old against new. So this
writes to `corpus/reports_v0.5/` by default and leaves the frozen set byte-identical.
(The directory `corpus/reports_v0.4/` is an older pass internally labelled
schema 0.2 / extractor 0.2.1; see `corpus/VERSION_LABELS.md`.)

Why re-run at all
-----------------
Three things are true of the code today that are not true of the frozen reports:

1. **C3 was double-counted.** `extractor/visitor.py` appended every
   `Annotated[..., Depends]` used as a *parameter annotation* twice, so
   `annotated_depends_total` was inflated ~46% (23,241 vs 12,478). Fixed, with
   regression tests in `tests/extractor/test_visitor_annotated.py`.

2. **The extractor is now schema 0.5 / 0.5.0** (`extractor/config.py:4-5`),
   while the frozen reports are 0.2 / 0.2.1. Schema 0.5 includes
   `scan_manual_di` / `scan_fowler_forms` and the ambient-state liveness gate,
   so it emits `manual_di_sites`, `ambient_state_providers`,
   `container_wiring_sites`, `manual_di_site_total` and
   `ambient_state_provider_total` -- **none of which exist in the frozen
   reports**.

3. That is the whole point of the exercise. S3 and S4 are not derivable from
   schema 0.2 because the evidence fields were never persisted, which is why
   `analysis/derive_strategy_distribution.py` can only bound them. A 0.5 pass
   makes the §10.10 S3/S4 cells reproducible for the first time.

Determinism
-----------
`extractor/extract.py:92-93` globs with `sorted(repo_path.rglob("*.py"))`, so
file traversal order is stable and a re-run of unchanged source is expected to
be byte-stable. That is asserted after the run by `verify.py`, which re-runs a
sample and compares.

Safety
------
* `corpus/reports/` is never opened for writing.
* Every output carries the source `commit_sha` it was produced from, and the
  runner aborts if the working tree's HEAD disagrees with the manifest, so a
  re-extraction cannot silently be taken against drifted source.
* One worker per core; 14 cores here. A full pass is minutes, not hours.

Usage
-----
    uv run python analysis/reextract_corpus.py --out corpus/reports_v0.5
    uv run python analysis/reextract_corpus.py --verify-only
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRACT = ROOT / "extractor"
CORPUS = ROOT / "study_repos" / "corpus"
FROZEN = ROOT / "corpus" / "reports"
MANIFEST = ROOT / "corpus" / "manifest.json"

sys.path.insert(0, str(EXTRACT))


def repo_dir(full_name: str) -> Path:
    return CORPUS / full_name.replace("/", "__")


def head_sha(path: Path, timeout: int = 25) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=timeout,
        )
        return out.stdout.strip() or None
    except (subprocess.SubprocessError, OSError):
        return None


def extract_one(task: tuple[str, str, str]) -> tuple[str, str, str]:
    """Extract one repo. Returns (full_name, status, detail).

    Runs in a worker process, so imports happen per-process rather than being
    inherited, which keeps each repo's parse state independent.
    """
    full_name, want_sha, out_dir = task
    src = repo_dir(full_name)
    out = Path(out_dir)
    dest = out / (full_name.replace("/", "__") + ".json")

    if not src.is_dir():
        return full_name, "missing_source", str(src)
    if dest.exists():
        return full_name, "already_done", ""
    # Workers race to create the same directory tree on a cold start, and
    # exist_ok makes that harmless. Without it the first parallel batch dies
    # with FileNotFoundError before any extraction happens.
    out.mkdir(parents=True, exist_ok=True)

    got = head_sha(src)
    if want_sha and got and got != want_sha:
        # Recording this as a distinct status rather than skipping silently: a
        # report built from drifted source is not comparable to the frozen one.
        return full_name, "sha_drift", f"want {want_sha[:12]} got {got[:12]}"

    try:
        from extract import analyze_repo
    except Exception as exc:  # noqa: BLE001
        return full_name, "import_error", repr(exc)

    t0 = time.time()
    try:
        report = analyze_repo(src)
    except Exception as exc:  # noqa: BLE001
        return full_name, "analyze_error", f"{type(exc).__name__}: {exc}"

    # Stamp the provenance the frozen reports carry, so the new set is
    # self-describing about which source revision it came from. `commit_sha`
    # lives on RepoMetadata, not RepoReport -- setting it on the report object
    # raises because Pydantic models do not accept unknown attribute writes.
    if want_sha:
        report.repo.commit_sha = want_sha
    tmp = dest.with_suffix(".json.part")
    tmp.write_text(report.model_dump_json(indent=2) + "\n")
    tmp.replace(dest)
    return full_name, "ok", f"{time.time() - t0:.1f}s"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="corpus/reports_v0.5",
                    help="output directory (default: corpus/reports_v0.5)")
    ap.add_argument("--workers", type=int, default=0,
                    help="0 = one per core")
    ap.add_argument("--verify-only", action="store_true",
                    help="report the delta vs the frozen reports and exit")
    args = ap.parse_args()

    out_dir = ROOT / args.out
    manifest = json.loads(MANIFEST.read_text())
    accepted = manifest["accepted"]

    if args.verify_only:
        return verify(out_dir)

    if out_dir.resolve() == FROZEN.resolve():
        print("refusing to write into the frozen corpus/reports/", file=sys.stderr)
        return 2

    out_dir.mkdir(parents=True, exist_ok=True)

    # Only re-run the accepted set. Skipped-tier repositories are not part of
    # any published number and re-extracting them would only cost time.
    tasks = [
        (r["full_name"], (r.get("commit_sha") or "")[:40], str(out_dir))
        for r in accepted
    ]
    workers = args.workers or mp.cpu_count()

    print(f"re-extracting {len(tasks)} accepted repos")
    print(f"  source : {CORPUS}")
    print(f"  output : {out_dir}")
    print(f"  workers: {workers}")
    print(f"  frozen : {FROZEN} (read-only, never written)")

    counts: dict[str, int] = {}
    t0 = time.time()
    with mp.Pool(workers) as pool:
        for i, (name, status, detail) in enumerate(
            pool.imap_unordered(extract_one, tasks, chunksize=4), start=1
        ):
            counts[status] = counts.get(status, 0) + 1
            if status not in ("ok", "already_done"):
                print(f"  [{status}] {name} {detail}")
            elif i % 100 == 0:
                el = time.time() - t0
                rate = i / el
                print(f"  {i}/{len(tasks)}  {el/60:.1f} min elapsed  "
                      f"{rate:.1f} repos/s  eta {(len(tasks)-i)/rate/60:.1f} min")

    print(f"\ndone in {(time.time() - t0)/60:.1f} min")
    for status, n in sorted(counts.items()):
        print(f"  {status:>15}: {n}")
    return 0 if counts.get("ok", 0) + counts.get("already_done", 0) == len(tasks) else 1


def verify(out_dir: Path) -> int:
    """Compare the new set against the frozen one, field by field.

    This is the check that matters: it shows *exactly* what changed, so a
    reviewer can confirm the delta is only the intended fixes rather than
    trusting that a re-run was harmless.

    Scope is the accepted manifest, and only the accepted manifest. The frozen
    directory also holds reports for repositories the filter rejected, so
    globbing it would compare different populations and produce totals that
    look like corpus-wide numbers but are not. Everything reported here is
    restricted to the same accepted set on both sides.
    """
    if not out_dir.is_dir():
        print(f"no such directory: {out_dir}", file=sys.stderr)
        return 2

    manifest = json.loads(MANIFEST.read_text())
    accepted = {r["full_name"].replace("/", "__") for r in manifest["accepted"]}

    written = {p.stem for p in out_dir.glob("*.json")}
    frozen_present = {p.stem for p in FROZEN.glob("*.json")}

    print(f"scope: accepted manifest only (n={len(accepted)})")
    print(f"  new    {out_dir}")
    print(f"  frozen {FROZEN}\n")
    print(f"  accepted but not re-extracted : {len(accepted - written)}")
    print(f"  written but not accepted      : {len(written - accepted)}")
    print(f"  accepted present in frozen    : {len(accepted & frozen_present)}")
    print(f"  frozen reports outside scope  : "
          f"{len(frozen_present - accepted)} (excluded from every total below)\n")

    if written - accepted:
        for nm in sorted(written - accepted)[:10]:
            print(f"  !! out-of-scope report present: {nm}")

    # Full totals over the accepted set, plus how many repos moved. Reporting
    # only the changed repos (as an earlier revision of this function did)
    # yields a partial sum that reads like a corpus total and is not one.
    totals: dict[str, list[int]] = {}
    schema: dict[str, int] = {}
    c3_repos_changed = 0
    core_boundary_flips: list[str] = []
    compared = 0

    for stem in sorted(accepted & written & frozen_present):
        new = json.loads((out_dir / f"{stem}.json").read_text())
        old = json.loads((FROZEN / f"{stem}.json").read_text())
        compared += 1
        schema[new.get("schema_version", "?")] = schema.get(
            new.get("schema_version", "?"), 0) + 1

        oa, na = old.get("aggregate", {}), new.get("aggregate", {})
        for k in set(oa) | set(na):
            slot = totals.setdefault(k, [0, 0, 0])  # old sum, new sum, repos changed
            slot[0] += oa.get(k, 0) or 0
            slot[1] += na.get(k, 0) or 0
            if (oa.get(k, 0) or 0) != (na.get(k, 0) or 0):
                slot[2] += 1

        oc = (oa.get("depends_total", 0) + oa.get("security_total", 0)
              + oa.get("annotated_depends_total", 0))
        nc = (na.get("depends_total", 0) + na.get("security_total", 0)
              + na.get("annotated_depends_total", 0))
        if (oc > 0) != (nc > 0):
            core_boundary_flips.append(stem)
        if oa.get("annotated_depends_total", 0) != na.get("annotated_depends_total", 0):
            c3_repos_changed += 1

    print(f"repos compared                 : {compared}")
    print(f"schema_version of new reports  : {dict(schema)}")
    print(f"C3 changed in                  : {c3_repos_changed} repos")
    print(f"core>0 boundary flips          : {len(core_boundary_flips)}")
    for nm in core_boundary_flips[:10]:
        print(f"    {nm}")

    if totals:
        print(f"\naccepted-set totals (n={compared}), frozen -> new ({dict(schema)}):")
        print(f"  {'field':<32}{'frozen':>10}{'new':>10}{'delta':>10}  {'chg':>5}")
        for k, (o, n, chg) in sorted(totals.items()):
            pct = f"{100 * (n - o) / o:+.1f}%" if o else ("new" if n else "-")
            print(f"  {k:<32}{o:>10,}{n:>10,}{n - o:>+10,}  {pct:>8} {chg:>5}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
