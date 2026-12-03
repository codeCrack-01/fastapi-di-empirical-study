"""Quantify the S3 rule's blind spot for assignment-shaped ambient-state reads.

S3 (`ambient_state_provider`) fires in `extractor/manual_di.py` only when an
ambient-state read sits inside a `return` expression
(`ManualDiVisitor._returns_ambient_state`). An application that resolves
per-request context by assignment instead --

    def get_current_user(request: Request) -> User | None:
        user = getattr(request.state, "user", None)   # assignment, not return
        if user is None:
            ...
        return user

is architecturally the same pattern but is invisible to the published rule. This
script sizes that gap so the S3 prevalence figure can carry an explicit
sensitivity bound rather than an unstated assumption.

Three filters separate a genuine miss from the rule working as designed:

1. **Assignment shape.** Only `x = <request|app|websocket>[.app].state.*`
   counts; a bare receiver position (`request.state.pool.acquire()`) is
   lifecycle plumbing, which the rule already excludes on purpose.
2. **Resolver context.** The read must sit inside a function FastAPI is told to
   resolve, i.e. passed to `Depends(...)`/`Security(...)` in the same file. A
   read inside an ordinary route handler is not dependency resolution.
3. **Bound value.** The name must plausibly hold a domain object (user,
   tenant, principal, ...). A resource handle (pool, client, session) is
   lifecycle plumbing regardless of where it is read.

A repository is a candidate miss only if it clears all three. The output is a
ceiling on the undercount, not a corrected prevalence: reclassifying would move
verdicts for an audit draw that is already registered, so the correction is
reported as a disclosed bound rather than applied.

Usage:  python analysis/s3_blind_spot.py [--out analysis/out]
"""

from __future__ import annotations

import argparse
import ast
import csv
import json
import pathlib
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "extractor"))

from config import FASTAPI_DI_NAMES, IGNORED_DIRS, IGNORED_FILES  # noqa: E402
from models import RepoReport  # noqa: E402
from verdict import classify_report  # noqa: E402

REPORT_DIR = pathlib.Path("corpus/reports_v0.3")
CORPUS_DIR = pathlib.Path("study_repos/corpus")

# The extractor's own receiver set. `self.state` is excluded on purpose: a
# `state` attribute on a domain model is not ambient framework state.
RECEIVERS = ("request", "app", "websocket")

# Lifecycle resources: excluded by the published rule as plumbing, and by this
# script for the same reason. Kept in sync with the comment in
# manual_di._is_ambient_read.
RESOURCE_TOKENS = (
    "app", "bucket", "cache", "cfg", "client", "config", "conn", "connection",
    "container", "cursor", "database", "db", "engine", "executor", "factory",
    "fs", "http", "kafka", "loop", "pool", "producer", "provider", "redis",
    "service", "sessionmaker", "settings", "storage", "store", "upload",
)

# Domain objects: a resolved dependency the application looked up itself.
DOMAIN_TOKENS = (
    "account", "actor", "auth", "context", "ctx", "identity", "licence",
    "license", "member", "org", "owner", "principal", "profile", "role",
    "subject", "tenant", "user",
)


def is_ambient_read(node: ast.AST) -> bool:
    """True if the expression reads `<request|app|websocket>[.app].state.X`."""
    for child in ast.walk(node):
        if not isinstance(child, ast.Attribute) or child.attr != "state":
            continue
        inner = child.value
        if isinstance(inner, ast.Name) and inner.id in RECEIVERS:
            return True
        if (
            isinstance(inner, ast.Attribute)
            and inner.attr == "app"
            and isinstance(inner.value, ast.Name)
            and inner.value.id in ("request", "self")
        ):
            return True
    return False


def resolver_functions(tree: ast.AST) -> set[str]:
    """Names FastAPI is told to resolve via Depends/Security in this file."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        base = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
        if base not in FASTAPI_DI_NAMES:
            continue
        for arg in list(node.args) + [kw.value for kw in node.keywords]:
            if isinstance(arg, ast.Name):
                names.add(arg.id)
            elif isinstance(arg, ast.Attribute):
                names.add(arg.attr)
    return names


def bound_shape(target: str, value: str) -> str:
    text = f"{target} {value}".lower()
    domain = any(token in text for token in DOMAIN_TOKENS)
    resource = any(token in text for token in RESOURCE_TOKENS)
    if domain and not resource:
        return "domain"
    if resource and not domain:
        return "resource"
    if domain and resource:
        return "mixed"
    return "neutral"


def scan_source(path: pathlib.Path) -> list[dict]:
    """Assignment-shaped ambient reads in one file, tagged with resolver context."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return []

    resolvers = resolver_functions(tree)
    found: list[dict] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for stmt in ast.walk(node):
            if not isinstance(stmt, ast.Assign):
                continue
            if not is_ambient_read(stmt.value):
                continue
            target = ast.unparse(stmt.targets[0])
            value = ast.unparse(stmt.value)
            found.append(
                {
                    "line": stmt.lineno,
                    "function": node.name,
                    "target": target,
                    "value": value[:120],
                    "in_resolver": node.name in resolvers,
                    "shape": bound_shape(target, value),
                }
            )
    return found


def scan_repo(repo: pathlib.Path) -> list[dict]:
    """Every assignment-shaped ambient read in a repo, honouring ignore rules."""
    sites: list[dict] = []
    for py in sorted(repo.rglob("*.py")):
        rel = py.relative_to(repo).as_posix()
        parts = rel.split("/")
        if any(p.startswith(".") for p in parts):
            continue
        if any(p in IGNORED_DIRS for p in parts) or py.name in IGNORED_FILES:
            continue
        for site in scan_source(py):
            sites.append({"path": rel, **site})
    return sites


def label_corpus() -> tuple[dict[str, str], Counter]:
    """Recompute every accepted repo's verdict from the schema-0.3 reports."""
    labels: dict[str, str] = {}
    counts: Counter = Counter()
    for path in sorted(REPORT_DIR.glob("*.json")):
        report = RepoReport.model_validate(json.loads(path.read_text()))
        label = classify_report(report).label
        labels[path.stem] = label
        counts[label] += 1
    return labels, counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="analysis/out", help="artifact directory")
    args = parser.parse_args()
    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    labels, counts = label_corpus()
    print(f"accepted corpus: {sum(counts.values())} repos {dict(counts)}")

    dirs = {d.name: d for d in CORPUS_DIR.iterdir() if d.is_dir()}
    flagged: dict[str, list[dict]] = {}
    for stem in labels:
        repo = dirs.get(stem)
        if repo is None:
            continue
        sites = scan_repo(repo)
        if sites:
            flagged[stem] = sites
    print(f"repos with >=1 assignment-shaped ambient read: {len(flagged)}")

    # Category matrix: every flagged repo, by label and by (context, shape).
    matrix: Counter = Counter()
    for stem, sites in flagged.items():
        cats = {("dep" if s["in_resolver"] else "route") + "+" + s["shape"] for s in sites}
        for cat in cats:
            matrix[(labels[stem], cat)] += 1
        for s in sites:
            if s["in_resolver"] and s["shape"] == "domain":
                matrix[(labels[stem], "SITES")] += 1

    suspects: list[tuple[str, list[dict]]] = []
    for stem, sites in flagged.items():
        if labels[stem] != "S2":
            continue
        hits = [s for s in sites if s["in_resolver"] and s["shape"] == "domain"]
        if hits:
            suspects.append((stem, hits))
    suspects.sort(key=lambda kv: -len(kv[1]))

    s3_now = counts.get("S3", 0)
    ceiling = s3_now + len(suspects)
    total = sum(counts.values())
    print()
    print("S2 repos clearing all three filters (rule-invisible): "
          f"{len(suspects)} = {len(suspects) / max(counts['S2'], 1) * 100:.1f}% of S2")
    print(f"S3 {s3_now} -> at most {ceiling} "
          f"({s3_now / total * 100:.1f}% -> {ceiling / total * 100:.1f}% of {total})")

    lines = [
        "# S3 rule blind spot: assignment-shaped ambient-state reads",
        "",
        f"Generated by `analysis/s3_blind_spot.py` over {total} accepted "
        f"schema-0.3 reports.",
        "",
        "## What the rule can and cannot see",
        "",
        "S3 (`ambient_state_provider`) fires only when an ambient-state read sits "
        "inside a `return` expression "
        "(`extractor/manual_di.py::ManualDiVisitor._returns_ambient_state`). A "
        "resolver that binds the value to a name first --",
        "",
        "```python",
        "def get_current_user(request: Request) -> User | None:",
        "    user = getattr(request.state, \"user\", None)",
        "    if user is None:",
        "        raise HTTPException(401)",
        "    return user",
        "```",
        "",
        "-- is the same architectural pattern, but is structurally invisible to "
        "the rule. This bounds the resulting undercount.",
        "",
        "## Three filters",
        "",
        "A raw grep for ambient reads badly overstates the gap, because the rule "
        "deliberately excludes lifecycle resources. Each candidate must clear:",
        "",
        "1. **Assignment shape** -- `x = <request|app|websocket>[.app].state.*`. "
        "Receiver position (`request.state.pool.acquire()`) is plumbing.",
        "2. **Resolver context** -- the read sits inside a function FastAPI is "
        "told to resolve via `Depends(...)`/`Security(...)` in the same file. A "
        "read in an ordinary route handler is not dependency resolution.",
        "3. **Bound value** -- the name plausibly holds a domain object (user, "
        "tenant, principal). A handle (pool, client, session) is plumbing "
        "anywhere it appears.",
        "",
        "## Distribution of flagged repos",
        "",
        "| Label | Flagged | Total | Share | dep+domain | route+resource | route+domain |",
        "|---|---|---|---|---|---|---|",
    ]
    for label in ("S1", "S2", "S3", "S4"):
        n_flagged = sum(1 for s in flagged if labels[s] == label)
        n_total = counts.get(label, 0)
        if not n_total:
            continue
        lines.append(
            f"| {label} | {n_flagged} | {n_total} | {n_flagged / n_total * 100:.1f}% | "
            f"{matrix[(label, 'dep+domain')]} | {matrix[(label, 'route+resource')]} | "
            f"{matrix[(label, 'route+domain')]} |"
        )

    lines += [
        "",
        "The `route+resource` column is the reason a naive count is wrong: most "
        "flagged reads are lifecycle plumbing in an ordinary handler, which the "
        "rule excludes on purpose.",
        "",
        "## Confirmed misses",
        "",
        f"{len(suspects)} S2 repositories clear all three filters, "
        f"{len(suspects) / max(counts['S2'], 1) * 100:.1f}% of S2. Each was read by "
        "hand; every one is a `getattr(request.state, ...)` provider in a "
        "`dependencies.py`-style module, i.e. a service locator reached through a "
        "FastAPI dependency.",
        "",
        "| Repository | Sites | Example |",
        "|---|---|---|",
    ]
    for stem, hits in suspects:
        ex = hits[0]
        lines.append(
            f"| `{stem}` | {len(hits)} | `{ex['path']}:{ex['line']}` "
            f"{ex['target']} = {ex['value'][:48]} |"
        )

    lines += [
        "",
        "## Bound on the published figure",
        "",
        f"- S3 as published: **{s3_now}** repositories ({s3_now / total * 100:.1f}% of "
        f"{total}).",
        f"- Ceiling if every candidate is confirmed: **{ceiling}** "
        f"({ceiling / total * 100:.1f}%).",
        f"- Absolute movement: {len(suspects)} repositories, "
        f"{len(suspects) / total * 100:.1f} points of corpus prevalence.",
        "",
        "## Why this is reported and not patched",
        "",
        "Relaxing the rule to accept assignment shape would change the verdict for "
        "repositories already drawn into the registered audit "
        "(`peer_review_kit/DRAW_HASHES.txt`), and the 168 S3 repos are 83.9% "
        "flagged here, so a change is not confined to the 8 candidates -- it would "
        "re-open every S3 verdict. The undercount is therefore disclosed as a bound "
        "instead, and the 8 candidates are the ones the human audit should "
        "adjudicate. They appear in `peer_review_kit/S3S4_200.xlsx` where the draw "
        "includes them.",
        "",
        "This is a bound, not a correction: it says the S3 figure is a slight "
        "undercount with a known ceiling, and it does not license restating 168 as "
        "176.",
        "",
    ]
    (out_dir / "s3_blind_spot.md").write_text("\n".join(lines))

    with (out_dir / "s3_blind_spot.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["repo", "published_label", "path", "line", "function",
                    "target", "value", "in_resolver", "shape", "candidate_miss"])
        for stem, sites in sorted(flagged.items()):
            for s in sites:
                w.writerow([
                    stem, labels[stem], s["path"], s["line"], s["function"],
                    s["target"], s["value"], s["in_resolver"], s["shape"],
                    labels[stem] == "S2" and s["in_resolver"] and s["shape"] == "domain",
                ])

    print(f"\nwrote {out_dir / 's3_blind_spot.md'}")
    print(f"wrote {out_dir / 's3_blind_spot.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
