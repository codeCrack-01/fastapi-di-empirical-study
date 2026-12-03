#!/usr/bin/env python3
"""RETIRED -- superseded by `analysis/derive_strategy_v03.py`.

Kept as an executable shim so that any documentation or muscle-memory invoking
the old path gets the corrected numbers instead of the retracted ones.

Why this was retired
--------------------
This script was written against `corpus/reports/` (schema 0.2 / extractor
0.2.1), whose per-file records carry no `manual_di_sites`, no
`ambient_state_providers`, and no `imported_modules` / `symbols_used`. Without
those four fields the S3 and S4 buckets have no evidentiary basis, so this
script could only ever bound S1 and S2.

It also documented -- and reproduced -- a classifier boundary that has since
been shown to be wrong. Its docstring claimed `extractor/verdict.py::classify`
had a second S2 branch (`elif fastapi_app_count -> "S2"`) and argued that this
made the preregistered S1-S4 table "internally consistent and reconstructible".
That branch was the defect, not a feature:

    S2  means "FastAPI assembles the dependency graph".
    A repository that instantiates FastAPI() and uses no DI construct has no
    graph for FastAPI to assemble. Its dependencies are supplied directly at
    the call site, which is exactly what S1 is defined to mean.

The branch moved every zero-DI repository into S2 and left S1 as the
double-negative remainder (no app *and* no construct), which is why S1 was
reported as 11 while 805 repositories demonstrably have no core construct.

The fix is in `extractor/verdict.py` (the fallback branch now returns S1) and is
pinned by `extractor/tests/test_verdict_boundary.py`. The corrected
distribution is reproduced from the schema-0.3 reports by
`analysis/derive_strategy_v03.py`.

What this script now does
-------------------------
Delegates to the v03 derivation and prints the corrected table:

    S1  759   (34.8%)   no dependency assembly mechanism detected
    S2 1245   (57.1%)   FastAPI resolves the dependency graph
    S3  168   ( 7.7%)   application-side resolution outside FastAPI DI
    S4    7   ( 0.3%)   third-party container actually used
    -------------------------
       2179

For the retracted --boundary buggy table (11 / 1993 / 168 / 7), pass
`--boundary buggy`, which is retained only so the retraction is auditable.

Run:
    analysis/derive_strategy_distribution.py                # corrected
    analysis/derive_strategy_distribution.py --boundary buggy # retracted
    analysis/derive_strategy_distribution.py --write        # emit CSV
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
TARGET = ROOT / "derive_strategy_v03.py"

BANNER = (
    "NOTE  analysis/derive_strategy_distribution.py is RETIRED.\n"
    "      It read schema 0.2 (no S3/S4 evidence) and encoded the retracted\n"
    "      'app present but no DI construct => S2' boundary.\n"
    "      Delegating to analysis/derive_strategy_v03.py (schema 0.3).\n"
)


def main(argv: list[str]) -> int:
    if not TARGET.exists():
        print(f"error: {TARGET} is missing; cannot delegate", file=sys.stderr)
        return 2
    print(BANNER, file=sys.stderr)
    print(f"delegating: {TARGET.name} {' '.join(argv)}\n", file=sys.stderr)
    return subprocess.call([sys.executable, str(TARGET), *argv])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))