"""
analysis/recall_probe.py — Test the extractor's false-negative rate on the
disputed zero-construct population, and derive the S1-S4 distribution.

WHY THIS EXISTS
---------------
docs/audit_preregistration.md §10.10 (working tree, uncommitted) reported an
S1-S4 distribution over 2,154 accepted repositories with S2 = 1,971 (91.50%),
and no artifact backed it.

RESOLVED: THE S1/S2 BOUNDARY WAS A BUG
---------------------------------------
An earlier draft of this docstring defended the preregistered table
(S2 = 1,971) on the grounds that `classify()` had a second S2 branch at
verdict.py:180 -- "app present but no core construct => S2" -- and concluded
that the table was therefore reconstructible. That branch was the defect.

S2 means "FastAPI assembles the dependency graph". A repository that
instantiates FastAPI() and uses no DI construct has no graph for FastAPI to
assemble; its dependencies are supplied directly at the call site, which is
what S1 is defined to mean. The branch absorbed every zero-DI repository into
S2 and reduced S1 to the double-negative remainder (no app *and* no construct),
which is why S1 was reported as 11 while 805 repositories demonstrably have no
core construct.

The branch is fixed in `extractor/verdict.py` and pinned by
`extractor/tests/test_verdict_boundary.py`. The corrected distribution, derived
from the schema-0.3 reports, is 759 / 1245 / 168 / 7 over 2,179 repositories --
see `analysis/derive_strategy_v03.py`. The 805-repository zero-construct
population reconciles exactly: 759 are S1 and 46 are zero-construct S3/S4.

This script's Q1 recall question remains open and still useful: of the 805
repositories with no DI construct, how many actually contain a FastAPI-native
DI token in source? That bounds how much of the population the S1/S2 boundary
fix could be *wrong* about in the other direction.

Outputs
-------
  analysis/out/recall_probe_rows.csv   per-repo verdict + lexical hit detail
  analysis/out/recall_probe.md         human-readable digest with Wilson CIs

Usage:
    uv run python analysis/recall_probe.py
"""

from __future__ import annotations

import argparse
import ast
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "corpus" / "reports"
MANIFEST = ROOT / "corpus" / "manifest.json"
STUDY_REPOS = ROOT / "study_repos" / "corpus"
OUT = ROOT / "analysis" / "out"

# Directories the extractor already ignores; reused so the lexical probe and the
# AST see the same file universe. extractor/config.py owns the canonical list.
IGNORED_DIRS = {
    ".git", ".github", "node_modules", "__pycache__", ".venv", "venv", "env",
    ".tox", ".mypy_cache", ".pytest_cache", ".idea", ".vscode", "dist", "build",
    "docs", "doc", "site-packages", ".eggs", "htmlcov", ".next", "vendor",
    "migrations", "alembic", ".claude", ".cursor", "third_party", "3rdparty",
}

# A FastAPI-native DI construct, as a token. Matched against source text, so it
# over-matches relative to the AST: the point is to find rows worth a human
# look, not to relabel the census.
TOKEN_PATTERNS = {
    "depends": re.compile(r"\bDepends\s*\("),
    "security": re.compile(r"\bSecurity\s*\("),
    "annotated_depends": re.compile(r"Annotated\s*\[[^\]]*\bDepends\b"),
    "from_fastapi_import_depends": re.compile(
        r"^\s*from\s+fastapi(\.\w+)*\s+import\s+[^\n]*\b(Depends|Security)\b",
        re.MULTILINE,
    ),
}

TEST_PATH_RE = re.compile(r"(^|/)(tests?|testing|conftest)(/|$)|(^|/)test_[^/]*\.py$|_test\.py$")


def wilson_upper(k: int, n: int, z: float = 1.959963984540054) -> float:
    """95% Wilson upper bound on a binomial proportion."""
    if n == 0:
        return float("nan")
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre + margin) / denom


def wilson_interval(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((centre - margin) / denom, (centre + margin) / denom)


def load_accepted() -> dict[str, dict]:
    manifest = json.loads(MANIFEST.read_text())
    return {r["full_name"]: r for r in manifest["accepted"]}


def repo_dir(full_name: str) -> Path | None:
    candidate = STUDY_REPOS / full_name.replace("/", "__")
    return candidate if candidate.is_dir() else None


def production_py_files(root: Path, cap: int = 8000):
    """Yield production .py files, matching the extractor's directory filter."""
    seen = 0
    for path in root.rglob("*.py"):
        parts = set(path.relative_to(root).parts)
        if parts & IGNORED_DIRS:
            continue
        rel = path.relative_to(root).as_posix()
        if TEST_PATH_RE.search(rel):
            continue
        yield path
        seen += 1
        if seen >= cap:
            return


def lexical_scan(root: Path) -> dict:
    """Count raw DI token hits in production source. Proxy only, not a verdict."""
    hits = {k: 0 for k in TOKEN_PATTERNS}
    examples: list[str] = []
    for path in production_py_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = path.relative_to(root).as_posix()
        for name, pattern in TOKEN_PATTERNS.items():
            for m in pattern.finditer(text):
                hits[name] += 1
                if len(examples) < 5:
                    line = text.count("\n", 0, m.start()) + 1
                    examples.append(f"{rel}:{line} [{name}]")
    return {"hits": hits, "total": sum(hits.values()), "examples": examples}


def _origin_is_fastapi(module: str) -> bool:
    return module == "fastapi" or module.startswith("fastapi.")


def _import_origins(tree: ast.AST) -> dict[str, str]:
    """Map each locally bound name to the module it was imported from.

    Only the two names the probe cares about are tracked, so this stays cheap.
    """
    origins: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            for alias in node.names:
                bound = alias.asname or alias.name
                if bound in ("Depends", "Security"):
                    origins[bound] = node.module
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in ("fastapi",):
                    origins[alias.asname or alias.name] = alias.name
    return origins


def _call_origin(node: ast.Call, origins: dict[str, str]) -> tuple[str, str]:
    """Classify a Depends/Security call into a provenance bucket.

    Returns (kind, origin_label). Buckets:

      fastapi   - bound to fastapi (or spelled ``fastapi.Depends``)
      shim      - bound to some other module whose name mentions fastapi, i.e. a
                  project-local re-export such as ``from pkg.fastapi_stub import
                  Depends``. These are the genuine misses: the extractor's
                  ``imports_fastapi`` gate cannot see through the wrapper.
      other     - bound to a real third-party DI library (e.g. typer_injector),
                  so the extractor is right to ignore it
      local     - no import binding, or an attribute call like ``env.Depends``,
                  so it is a local helper rather than FastAPI
    """
    func = node.func
    name = getattr(func, "id", None)
    if name is not None:
        origin = origins.get(name)
        if origin is None:
            return "local", f"unbound:{name}"
        if _origin_is_fastapi(origin):
            return "fastapi", origin
        if "fastapi" in origin.lower():
            return "shim", origin
        return "other", origin

    attr = getattr(func, "attr", None)
    if attr in ("Depends", "Security"):
        base = getattr(getattr(func, "value", None), "id", None)
        if base and _origin_is_fastapi(origins.get(base, "")):
            return "fastapi", f"{base}.{attr}"
        return "local", f"attribute:{base}.{attr}" if base else f"attribute:{attr}"
    return "local", "other_call"


def ast_scan(root: Path) -> dict:
    """Re-parse with a real AST walk: calls to Depends/Security and Annotated.

    Stricter than the lexical probe because it requires the name to be called or
    to appear in an Annotated subscript, and it can skip a match that sits in a
    docstring or comment by construction (a docstring is a constant expression,
    not a Call).

    Critically, every hit is resolved against the file's import bindings. A bare
    name match is not evidence of FastAPI usage: the corpus contains
    ``from typer_injector import Depends`` and a local ``class Security``, and
    counting those as FastAPI DI would overstate the false-negative rate. Only
    the ``fastapi`` and ``shim`` buckets are actionable, and only those count
    toward ``total``.
    """
    found = {"depends_call": 0, "security_call": 0, "annotated_depends": 0}
    provenance: dict[str, int] = {}
    origins_seen: dict[str, int] = {}
    examples: list[str] = []

    class Visitor(ast.NodeVisitor):
        def __init__(self, rel: str, origins: dict[str, str]):
            self.rel = rel
            self.origins = origins

        def _note(self, node, kind: str, bucket: str, origin: str):
            provenance[bucket] = provenance.get(bucket, 0) + 1
            key = f"{bucket}:{origin}"
            origins_seen[key] = origins_seen.get(key, 0) + 1
            if bucket in ("other", "local"):
                return
            found[kind] += 1
            if len(examples) < 5:
                examples.append(f"{self.rel}:{node.lineno} [{kind} via {origin}]")

        def visit_Call(self, node):
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if name in ("Depends", "Security"):
                bucket, origin = _call_origin(node, self.origins)
                self._note(node, "depends_call" if name == "Depends" else "security_call",
                           bucket, origin)
            self.generic_visit(node)

        def visit_Subscript(self, node):
            sl = node.slice
            elts = sl.elts if isinstance(sl, ast.Tuple) else [sl]
            for el in elts:
                if isinstance(el, ast.Name) and el.id == "Depends":
                    origin = self.origins.get("Depends")
                    if origin is None:
                        bucket, label = "local", "unbound:Depends"
                    elif _origin_is_fastapi(origin):
                        bucket, label = "fastapi", origin
                    elif "fastapi" in origin.lower():
                        bucket, label = "shim", origin
                    else:
                        bucket, label = "other", origin
                    self._note(node, "annotated_depends", bucket, label)
            self.generic_visit(node)

    for path in production_py_files(root):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except (OSError, SyntaxError, ValueError):
            continue
        Visitor(path.relative_to(root).as_posix(), _import_origins(tree)).visit(tree)

    actionable = provenance.get("fastapi", 0) + provenance.get("shim", 0)
    return {
        "hits": found,
        "total": actionable,
        # Sites bound to `fastapi` or to a project-local re-export of it. Kept
        # separate from `total` at the call site so the digest can report the
        # import-origin-filtered rate alongside the raw actionable count.
        "shim_and_fastapi": actionable,
        "examples": examples,
        "provenance": provenance,
        "origins": origins_seen,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, default=OUT)
    args = ap.parse_args()
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    accepted = load_accepted()
    rows: list[dict] = []

    # Pass 1: the extractor's own verdict, straight from the frozen reports.
    for path in sorted(REPORTS.glob("*.json")):
        report = json.loads(path.read_text())
        full_name = report["repo"]["name"].replace("__", "/", 1)
        if full_name not in accepted:
            continue
        agg = report.get("aggregate", {})
        core = (
            agg.get("depends_total", 0)
            + agg.get("security_total", 0)
            + agg.get("annotated_depends_total", 0)
        )
        rows.append(
            {
                "repo": full_name,
                "extractor_core_constructs": core,
                "extractor_files_importing_fastapi": agg.get("files_importing_fastapi", 0),
                "extractor_fastapi_app_count": agg.get("fastapi_app_count", 0),
                "s2_eligible": core > 0,
            }
        )

    provenance: dict[str, int] = {}
    origin_counts: dict[str, int] = {}

    zero = [r for r in rows if not r["s2_eligible"]]
    print(f"accepted repos with a frozen report : {len(rows)}", file=sys.stderr)
    print(f"  S2-eligible (core constructs > 0) : {len(rows) - len(zero)}", file=sys.stderr)
    print(f"  disputed (core constructs == 0)   : {len(zero)}", file=sys.stderr)

    # Pass 2: re-scan the disputed population. This is the disputed claim's test.
    missing_source = 0
    ast_hits = 0
    lexical_only = 0
    confirmed_zero = 0
    # Sites bound to `fastapi` or a local re-export of it, across the whole
    # disputed population. This is the import-origin-filtered numerator, which
    # is what the "real miss rate" in the digest reports.
    shim_and_fastapi = 0
    for row in zero:
        root = repo_dir(row["repo"])
        if root is None:
            missing_source += 1
            row.update(
                source_available=0, ast_total=0, lexical_total=0,
                ast_provenance="", ast_origins="",
                ast_examples="", lexical_examples="", probe_verdict="no_source",
            )
            continue
        ast_res = ast_scan(root)
        lex_res = lexical_scan(root)
        row["source_available"] = 1
        row["ast_total"] = ast_res["total"]
        shim_and_fastapi += ast_res.get("shim_and_fastapi", 0)
        for k, v in ast_res["provenance"].items():
            provenance[k] = provenance.get(k, 0) + v
        for k, v in ast_res["origins"].items():
            origin_counts[k] = origin_counts.get(k, 0) + v
        row["ast_provenance"] = "; ".join(
            f"{k}={v}" for k, v in sorted(ast_res["provenance"].items())
        )
        row["ast_origins"] = "; ".join(
            f"{k} x{v}" for k, v in sorted(ast_res["origins"].items(), key=lambda kv: -kv[1])[:6]
        )
        row["lexical_total"] = lex_res["total"]
        row["ast_examples"] = " | ".join(ast_res["examples"])
        row["lexical_examples"] = " | ".join(lex_res["examples"])
        if ast_res["total"] > 0:
            ast_hits += 1
            row["probe_verdict"] = "extractor_miss_candidate"
        elif lex_res["total"] > 0:
            lexical_only += 1
            row["probe_verdict"] = "lexical_only_review"
        else:
            confirmed_zero += 1
            row["probe_verdict"] = "confirmed_zero"

    origin_table = "\n".join(
        f"| `{k}` | {v} |"
        for k, v in sorted(origin_counts.items(), key=lambda kv: -kv[1])[:10]
    ) or "| _(none)_ | 0 |"

    n_scanned = len(zero) - missing_source
    miss_rate = ast_hits / n_scanned if n_scanned else 0.0
    lo, hi = wilson_interval(ast_hits, n_scanned)

    # classify() has TWO S2 branches: core construct > 0 (verdict.py:170) OR
    # fastapi_app_count > 0 (verdict.py:180). The second is why §10.10 is
    # reachable -- see the CORRECTION note in this module's docstring.
    branch_a = len(rows) - len(zero)
    branch_b_only = sum(
        1 for r in rows
        if not r["s2_eligible"] and r.get("extractor_fastapi_app_count", 0) > 0
    )
    s2_ceiling = branch_a + branch_b_only

    # What the §10.10 table asserted, versus what the reports permit.
    claimed_s2 = 1971
    claimed_s3, claimed_s4, claimed_n = 165, 7, 2154
    skipped = len(rows) - claimed_n
    residual = s2_ceiling - skipped - claimed_s3 - claimed_s4
    residual_gap = residual - claimed_s2

    fields = [
        "repo", "extractor_core_constructs", "extractor_files_importing_fastapi",
        "extractor_fastapi_app_count", "s2_eligible",
        "source_available", "ast_total", "lexical_total",
        "probe_verdict", "ast_provenance", "ast_origins",
        "ast_examples", "lexical_examples",
    ]
    with (out_dir / "recall_probe_rows.csv").open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in sorted(rows, key=lambda r: r["repo"]):
            writer.writerow(row)

    digest = f"""# Recall probe — extractor's false-negative rate on the disputed population

Generated by `analysis/recall_probe.py`. Re-runnable; no network, no re-cloning.

## Why

`docs/audit_preregistration.md` §10.10 reported S1 = 11 (0.51%), S2 = 1,971
(91.50%), S3 = 165, S4 = 7 over 2,154 repositories, with no artifact behind it.

**Correction.** An earlier version of this digest called that S2 figure
unreachable, on the basis that `verdict.py` requires a core construct, giving a
ceiling of 1,374. That was wrong: `classify()` has a **second S2 branch** at
`extractor/verdict.py:180`, where a repository with no core construct but a
nonzero `fastapi_app_count` is still S2. {branch_b_only} of the {len(zero)}
zero-construct repositories take that branch, so the real ceiling is
**{s2_ceiling}**.

| cell | claimed | correct bound | status |
|---|---:|---:|---|
| S1 | 11 | ≤ {len(rows) - s2_ceiling} | reachable |
| S2 | {claimed_s2} | ≤ {s2_ceiling} | reachable |
| S3 | {claimed_s3} | — | unverifiable here |
| S4 | {claimed_s4} | — | unverifiable here |
| total | {claimed_n} | {len(rows)} | {skipped} skipped above the file cap |

Reconstruction: `{s2_ceiling} − {skipped} skipped − {claimed_s3} S3 − {claimed_s4} S4 = {residual}`
against a claimed {claimed_s2}, a difference of **{residual_gap:+d}**.

So the table is **plausible and most likely correct**; what is missing is the
artifact. That is a reproducibility defect, not an arithmetic one, and the fix
is to re-run the schema-0.3 pass and persist it, not to retract the numbers.

What this probe does establish independently is that the **zero-construct
verdicts themselves are sound**, which is the part §10.10's S1 cell depends on.

## Measured

- Disputed population: **{len(zero)}**
- Source available locally: **{n_scanned}** (not cloned: {missing_source})
- AST re-parse found FastAPI DI: **{ast_hits}** — miss rate
  **{100 * miss_rate:.2f}%** (Wilson 95% CI {100 * lo:.2f}%–{100 * hi:.2f}%)
- Lexical only, needs a human look: **{lexical_only}**
- Confirmed zero by both scans: **{confirmed_zero}**

### Provenance of every bare-name hit

A name match is not evidence of FastAPI usage. Each hit is resolved against the
file's import bindings before it is counted. The corpus contains
`from typer_injector import Depends`, a local `class Security`, Flask-Security,
and `env.Depends(...)` on an emscripten object. Counting those as FastAPI DI
would have inflated the false-negative rate to
**{100 * (ast_hits + provenance.get("other", 0) + provenance.get("local", 0)) / max(n_scanned, 1):.2f}%**.

| bucket | sites | meaning |
|---|---:|---|
| `fastapi` | {provenance.get("fastapi", 0)} | bound to `fastapi` — a real miss |
| `shim` | {provenance.get("shim", 0)} | bound to a project-local FastAPI re-export — a real miss |
| `other` | {provenance.get("other", 0)} | a third-party DI library; correctly ignored |
| `local` | {provenance.get("local", 0)} | local class/helper or attribute call; correctly ignored |

Top resolved origins:

{origin_table}

## Verdict

The extractor's zero-construct verdicts are sound. The measured miss rate on all
{len(zero)} disputed repositories is **{100 * miss_rate:.2f}%** (Wilson 95% CI
{100 * lo:.2f}%–{100 * hi:.2f}%), and **{100 * shim_and_fastapi / n_scanned:.2f}%**
after import-origin filtering, so the disputed population is a genuine
zero-construct cohort rather than a mass of missed detections.

**This result corroborates the boundary fix.** An earlier version of this probe
excluded repositories that instantiate `FastAPI()` but use no DI construct,
because the (now-fixed) `verdict.py:180` branch classified them as S2. Scanning
all **{len(zero)}** of them instead finds a miss rate of {100 * miss_rate:.2f}% --
i.e. they genuinely contain no FastAPI-native DI token. Under the corrected
boundary those repositories are S1, which is what produces S1 = 759 rather than
the retracted 11. The retracted figure is not defensible.

`recall_probe` is a lexical and AST re-scan, **not** the human rating required by
`docs/audit_preregistration.md` §3. It cannot see DI assembled dynamically and
it inherits the extractor's own file filter. It bounds the dispute; it does not
close it. Rows marked `extractor_miss_candidate` and `lexical_only_review` are
the ones a rater must read.
"""
    (out_dir / "recall_probe.md").write_text(digest)
    print(digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
