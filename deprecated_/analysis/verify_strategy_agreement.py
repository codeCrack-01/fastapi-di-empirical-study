"""Validate derive_strategy_v03.py against the real extractor/verdict.py code path.

`analysis/derive_strategy_v03.py` re-implements classify() inline so it can run
over raw JSON without importing the extractor. That is a duplication risk, so
this script does the opposite: it loads each frozen schema-0.3 report through
the extractor's own pydantic models and calls `verdict.classify_report`, then
diffs the two label sets per repository.

Any disagreement is a bug in the re-implementation, not a taxonomy question.

Usage:  python analysis/verify_strategy_agreement.py
"""

from __future__ import annotations

import collections
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPORTS = ROOT / "corpus" / "reports_v0.3"
MINE = ROOT / "analysis" / "out" / "strategy_distribution_v03_app_only.csv"

sys.path.insert(0, str(ROOT / "extractor"))
from models import RepoReport  # noqa: E402
from verdict import classify_report  # noqa: E402


def main() -> int:
    mine = {r["repo"]: r["verdict"] for r in csv.DictReader(MINE.open())}

    official: dict[str, str] = {}
    counts: collections.Counter = collections.Counter()
    for path in sorted(REPORTS.glob("*.json")):
        report = RepoReport.model_validate(json.loads(path.read_text()))
        label = classify_report(report).label
        official[path.stem] = label
        counts[label] += 1

    print("verdict.py::classify_report over reports_v0.3:")
    total = sum(counts.values())
    for label in ("S1", "S2", "S3", "S4"):
        print(f"  {label}  {counts[label]:>5}  {counts[label]/total*100:>5.1f}%")
    print(f"  total {total}")

    only_mine = set(mine) - set(official)
    only_official = set(official) - set(mine)
    diffs = [(r, mine[r], official[r]) for r in sorted(set(mine) & set(official))
             if mine[r] != official[r]]

    print(f"\nrepos only in re-implementation: {len(only_mine)}")
    print(f"repos only in verdict.py      : {len(only_official)}")
    print(f"label disagreements           : {len(diffs)}")
    for repo, a, b in diffs[:10]:
        print(f"  {repo}: mine={a} verdict.py={b}")

    ok = not (only_mine or only_official or diffs)
    print(f"\n{'AGREEMENT: PASS' if ok else 'AGREEMENT: FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())