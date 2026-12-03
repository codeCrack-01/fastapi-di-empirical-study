#!/usr/bin/env python3
"""Enrich the 100-row sync-dependency sample with route context.

The existing sample (analysis/out/phase2_sync_sample_100.csv) names a sync
dependency and shows its body, but not the route that uses it. Pattern 1 is
"a sync dependency on an async route", so a hand-check needs the route and its
async/sync declaration.

This pass is read-only. It writes an enriched candidate table and a 30-row
hand-check sheet. It does not change the classifier or the frozen extraction.
"""
from __future__ import annotations

import argparse
import ast
import csv
import random
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "study_repos" / "corpus"
SAMPLE = ROOT / "analysis" / "out" / "phase2_sync_sample_100.csv"
OUT_DIR = ROOT / "scoped_plan" / "handcheck"

SKIP_PARTS = {
    ".git",
    ".venv",
    "venv",
    "site-packages",
    "node_modules",
    "__pycache__",
    "tests",
    "test",
    "migrations",
    "alembic",
}

ROUTE_ATTRS = {
    "get",
    "post",
    "put",
    "delete",
    "patch",
    "head",
    "options",
    "api_route",
    "websocket",
    "websocket_route",
}


def call_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = call_name(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    if isinstance(node, ast.Call):
        return call_name(node.func)
    return None


def dependency_target(call: ast.Call) -> str | None:
    func = call_name(call.func)
    if func is None:
        return None
    last = func.rsplit(".", 1)[-1]
    if last not in {"Depends", "Security"}:
        return None
    if not call.args:
        return None
    first = call.args[0]
    if isinstance(first, ast.Name):
        return first.id
    if isinstance(first, ast.Constant) and isinstance(first.value, str):
        return first.value
    if isinstance(first, ast.Attribute):
        return first.attr
    if isinstance(first, ast.Call):
        return call_name(first.func)
    return None


def decorator_is_route(dec: ast.AST) -> bool:
    if isinstance(dec, ast.Call):
        func = dec.func
        if isinstance(func, ast.Attribute) and func.attr in ROUTE_ATTRS:
            return True
        name = call_name(func)
        if name and name.rsplit(".", 1)[-1] in ROUTE_ATTRS:
            return True
    return False


class UseVisitor(ast.NodeVisitor):
    """Find Depends/Security(target) without descending into nested defs."""

    def __init__(self, target: str) -> None:
        self.target = target
        self.hits: list[ast.Call] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        return

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        return

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        return

    def visit_Call(self, node: ast.Call) -> None:
        if dependency_target(node) == self.target:
            self.hits.append(node)
        self.generic_visit(node)


def parse_file(path: Path) -> ast.AST | None:
    try:
        return ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return None


def repo_python_files(repo_dir: Path):
    for path in repo_dir.rglob("*.py"):
        if any(part in SKIP_PARTS for part in path.parts):
            continue
        yield path


def find_context(repo_dir: Path, target: str) -> dict:
    users: list[dict] = []
    for path in repo_python_files(repo_dir):
        tree = parse_file(path)
        if tree is None:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            visitor = UseVisitor(target)
            for child in node.body:
                visitor.visit(child)
            # Decorators and defaults are outside node.body; scan explicitly.
            for dec in node.decorator_list:
                visitor.visit(dec)
            for arg in list(node.args.args) + list(node.args.kwonlyargs):
                if arg.annotation is not None:
                    visitor.visit(arg.annotation)
            for default in list(node.args.defaults) + [d for d in node.args.kw_defaults if d]:
                visitor.visit(default)
            if not visitor.hits:
                continue
            users.append(
                {
                    "user_file": str(path.relative_to(repo_dir)),
                    "user_line": node.lineno,
                    "user_name": node.name,
                    "user_async": isinstance(node, ast.AsyncFunctionDef),
                    "user_route_like": any(decorator_is_route(d) for d in node.decorator_list),
                    "dep_line": min(hit.lineno for hit in visitor.hits),
                }
            )
    if not users:
        return {
            "route_file": "",
            "route_line": "",
            "route_name": "",
            "route_is_async": "",
            "route_like": "",
            "dep_use_line": "",
            "n_users": 0,
        }

    # Prefer an async route, then any route, then any async user, then anything.
    ranked = sorted(
        users,
        key=lambda u: (
            not (u["user_route_like"] and u["user_async"]),
            not u["user_route_like"],
            not u["user_async"],
            u["user_file"],
            u["user_line"],
        ),
    )
    best = ranked[0]
    return {
        "route_file": best["user_file"],
        "route_line": best["user_line"],
        "route_name": best["user_name"],
        "route_is_async": "yes" if best["user_async"] else "no",
        "route_like": "yes" if best["user_route_like"] else "no",
        "dep_use_line": best["dep_line"],
        "n_users": len(users),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=Path, default=SAMPLE)
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=20261202)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(args.sample.open()))
    enriched: list[dict] = []
    for i, row in enumerate(rows, 1):
        repo = row["repo"]
        repo_dir = REPOS / repo
        ctx = find_context(repo_dir, row["target"])
        out = {**row, **ctx}
        enriched.append(out)
        print(f"[{i}/{len(rows)}] {repo} {row['target']} -> "
              f"async={ctx['route_is_async']} route={ctx['route_like']} "
              f"users={ctx['n_users']}", flush=True)

    all_path = args.out_dir / "pattern1_candidates.csv"
    fieldnames = list(enriched[0].keys())
    with all_path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(enriched)

    positive = [
        r for r in enriched
        if r["route_is_async"] == "yes" and r["route_like"] == "yes"
    ]
    relaxed = [
        r for r in enriched
        if r["route_is_async"] == "yes"
    ]
    pool = positive if len(positive) >= args.n else relaxed
    rng = random.Random(args.seed)
    rng.shuffle(pool)
    chosen = pool[: args.n]

    sheet_path = args.out_dir / "pattern1_sheet.csv"
    sheet_fields = [
        "match_id",
        "repo",
        "target",
        "file",
        "route_file",
        "route_line",
        "route_name",
        "route_is_async",
        "route_like",
        "n_users",
        "snippet",
        "rater1_decision",
        "rater1_reason",
        "rater2_decision",
        "rater2_reason",
        "adjudication",
        "notes",
    ]
    with sheet_path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=sheet_fields)
        writer.writeheader()
        for i, row in enumerate(chosen, 1):
            writer.writerow(
                {
                    "match_id": f"P1-{i:02d}",
                    **{k: row.get(k, "") for k in sheet_fields if k in row},
                    "rater1_decision": "",
                    "rater1_reason": "",
                    "rater2_decision": "",
                    "rater2_reason": "",
                    "adjudication": "",
                    "notes": "",
                }
            )

    print(f"\ncandidates: {len(enriched)} -> {all_path}")
    print(f"async-route candidates: {len(positive)} strong, {len(relaxed)} relaxed")
    print(f"hand-check sheet: {len(chosen)} rows -> {sheet_path}")
    if len(positive) < args.n:
        print("WARNING: fewer than requested strong matches; sheet includes "
              "async users that may not be decorated routes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
