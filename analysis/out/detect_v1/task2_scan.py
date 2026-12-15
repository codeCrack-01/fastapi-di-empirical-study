#!/usr/bin/env python3
"""Task 2: replicate zift and baseline rules over production files.

Writes only under analysis/out/detect_v1/.
"""
from __future__ import annotations

import ast
import csv
import hashlib
import importlib.util
import json
import multiprocessing as mp
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "analysis" / "out" / "detect_v1"
V4 = ROOT / "corpus" / "reports_v0.4"
V5 = ROOT / "corpus" / "reports_v0.5"
SOURCE = ROOT / "study_repos" / "corpus"
SEED = 42
TERMS = ["user", "auth", "permission", "admin", "role", "token", "security", "scope"]

# Load the alias-aware reference module read-only.
spec = importlib.util.spec_from_file_location(
    "rq1conf", ROOT / "analysis" / "rq1_confound_pass.py"
)
rq1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rq1)


def expr_name(node: ast.AST | None) -> str:
    if node is None:
        return "<empty>"
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = expr_name(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    if isinstance(node, ast.Call):
        return expr_name(node.func)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return "..."


def zift_matches(tree: ast.Module, rel: str) -> list[dict[str, Any]]:
    """Exact zift query: typed/default parameter, value call, function identifier Depends."""
    out: list[dict[str, Any]] = []

    def walk(node: ast.AST, context: str) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            positional = list(node.args.posonlyargs) + list(node.args.args)
            defaults = list(node.args.defaults)
            offset = len(positional) - len(defaults)
            pairs: list[tuple[ast.arg, ast.expr | None]] = []
            for i, arg in enumerate(positional):
                idx = i - offset
                pairs.append((arg, defaults[idx] if 0 <= idx < len(defaults) else None))
            for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults):
                pairs.append((arg, default))
            for arg, default in pairs:
                if isinstance(default, ast.Call):
                    fn = default.func
                    if isinstance(fn, ast.Name) and fn.id == "Depends":
                        target = expr_name(default.args[0]) if default.args else "<empty>"
                        out.append({
                            "repo": context_repo,
                            "file": rel,
                            "line": default.lineno,
                            "col": default.col_offset,
                            "context_function": node.name,
                            "parameter": arg.arg,
                            "provider": target,
                        })
            for child in ast.iter_child_nodes(node):
                walk(child, node.name)
            return
        for child in ast.iter_child_nodes(node):
            walk(child, context)

    context_repo = ""
    walk(tree, "")
    return out


def zift_worker(task: tuple[str, list[str]]) -> tuple[str, list[dict[str, Any]], list[str]]:
    stem, prod = task
    sites: list[dict[str, Any]] = []
    failures: list[str] = []
    for rel in prod:
        path = SOURCE / stem / rel
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(text)
        except (OSError, SyntaxError) as exc:
            failures.append(f"{stem}\t{rel}\t{type(exc).__name__}")
            continue
        for s in zift_matches(tree, rel):
            s["repo"] = stem
            sites.append(s)
    return stem, sites, failures


def alias_worker(task: tuple[str, list[str]]) -> tuple[str, list[dict[str, Any]], list[str]]:
    stem, prod = task
    failures: list[str] = []
    try:
        scan = rq1.scan_repo((stem, prod, []))
        by = rq1.build_by_name(scan)
        raw = json.loads((V4 / f"{stem}.json").read_text(encoding="utf-8"))
        files = []
        for fr in raw.get("file_details", []):
            rel = rq1.rel_from_abs(fr.get("path", ""), stem)
            if rel is None:
                continue
            files.append({
                "rel": rel,
                "is_test": bool(fr.get("is_test")),
                "route_handlers": fr.get("route_handlers", []),
            })
        base = rq1.load_handler_records({stem: {"files": files}})
        alias = rq1.augment_handlers(base, {stem: scan}, {stem: by}, "alias")
        out = []
        for h in alias.get(stem, []):
            for target in h["deps"]:
                if target in {"<empty>", "..."}:
                    continue
                out.append({
                    "repo": stem,
                    "file": h["file"],
                    "line": h["line"],
                    "handler": h["name"],
                    "is_async": h["is_async"],
                    "provider": target,
                })
        return stem, out, failures
    except Exception as exc:  # noqa: BLE001 - logged, not repaired
        failures.append(f"{stem}\talias\t{type(exc).__name__}: {exc}")
        return stem, [], failures


def load_v5_sites() -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
    primary: list[dict[str, Any]] = []
    secondary: list[dict[str, Any]] = []
    files = 0
    for path in sorted(V5.glob("*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        stem = d["repo"]["name"]
        for fr in d.get("file_details", []):
            if fr.get("is_test"):
                continue
            rel = rq1.rel_from_abs(fr.get("path", ""), stem)
            if rel is None:
                continue
            files += 1
            for dc in fr.get("depends_calls", []):
                if not dc.get("in_signature"):
                    continue
                row = {
                    "repo": stem, "file": rel, "line": int(dc.get("line", 0)),
                    "context_function": dc.get("context_function") or "",
                    "parameter": "",
                    "provider": dc.get("argument") or "<empty>",
                }
                primary.append(row)
                secondary.append(row)
            for ad in fr.get("annotated_depends", []):
                secondary.append({
                    "repo": stem, "file": rel, "line": int(ad.get("line", 0)),
                    "context_function": ad.get("context_function") or "",
                    "parameter": "",
                    "provider": ad.get("depends_argument") or "<empty>",
                })
            for sc in fr.get("security_calls", []):
                arg = (sc.get("argument") or "<empty>").split(",")[0].strip()
                secondary.append({
                    "repo": stem, "file": rel, "line": int(sc.get("line", 0)),
                    "context_function": sc.get("context_function") or "",
                    "parameter": "",
                    "provider": arg,
                })
            for rc in fr.get("router_dep_calls", []):
                for dep in rc.get("dependencies", []):
                    secondary.append({
                        "repo": stem, "file": rel, "line": int(rc.get("line", 0)),
                        "context_function": rc.get("router_name") or "",
                        "parameter": "",
                        "provider": dep,
                    })
            for ac in fr.get("app_dep_calls", []):
                for dep in ac.get("dependencies", []):
                    secondary.append({
                        "repo": stem, "file": rel, "line": int(ac.get("line", 0)),
                        "context_function": ac.get("app_name") or "",
                        "parameter": "",
                        "provider": dep,
                    })
    return primary, secondary, files


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str] | None = None) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = fields or list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def count_rule(sites: list[dict[str, Any]], handlers: set[tuple[str, str, str]], repos: set[str]) -> dict[str, Any]:
    keys = {(s["repo"], s["file"], s["context_function"], s["provider"]) for s in sites}
    handler_keys = {(s["repo"], s["file"], s["context_function"]) for s in sites}
    handler_keys &= handlers
    return {
        "sites": len(sites),
        "handler_target_sites": len(keys),
        "handlers": len(handler_keys),
        "repos": len(repos),
        "repos_with_any_site": len({s["repo"] for s in sites}),
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    run_date = datetime.now(timezone.utc).date().isoformat()
    commit = rq1.git_commit()
    v4 = rq1.load_reports("v4", need_handlers=True)
    tasks = []
    for stem in sorted(v4):
        prod = sorted({f["rel"] for f in v4[stem]["files"] if not f["is_test"]})
        tasks.append((stem, prod))

    workers = min(8, mp.cpu_count() or 1)
    ctx = mp.get_context("fork")
    with ctx.Pool(processes=workers) as pool:
        zift_results = pool.map(zift_worker, tasks, chunksize=1)
        alias_results = pool.map(alias_worker, tasks, chunksize=1)

    zift_sites: list[dict[str, Any]] = []
    alias_sites: list[dict[str, Any]] = []
    failures: list[str] = []
    for _, s, f in zift_results:
        zift_sites += s
        failures += f
    for _, s, f in alias_results:
        alias_sites += s
        failures += f

    primary_sites, secondary_sites, n_files = load_v5_sites()

    # route-handler keys for handler counts
    route_handlers: set[tuple[str, str, str]] = set()
    handler_meta: dict[tuple[str, str, str], dict[str, Any]] = {}
    for stem, rep in v4.items():
        for fr in rep["files"]:
            if fr["is_test"]:
                continue
            for rh in fr["route_handlers"]:
                k = (stem, fr["rel"], rh.get("name", ""))
                route_handlers.add(k)
                handler_meta[k] = {"line": int(rh.get("line", 0)), "is_async": bool(rh.get("is_async"))}

    # zift 0.1.9 is byte-identical; record identical counts and one site table.
    zift_rows = sorted(zift_sites, key=lambda r: (r["repo"], r["file"], r["line"], r["context_function"], r["provider"]))
    write_csv(OUT / "task2_sites_zift_0.2.1.csv", zift_rows)
    write_csv(OUT / "task2_sites_zift_0.1.9.csv", zift_rows)
    write_csv(OUT / "task2_sites_baseline_primary.csv", sorted(primary_sites, key=lambda r: (r["repo"], r["file"], r["line"], r["context_function"], r["provider"])))
    write_csv(OUT / "task2_sites_baseline_secondary.csv", sorted(secondary_sites, key=lambda r: (r["repo"], r["file"], r["line"], r["context_function"], r["provider"])))

    # alias-aware handler-target universe
    alias_keys = {(s["repo"], s["file"], s["handler"], s["provider"]) for s in alias_sites}
    alias_handlers = {(s["repo"], s["file"], s["handler"]) for s in alias_sites}
    alias_repos = {s["repo"] for s in alias_sites}

    def compare(rule_sites: list[dict[str, Any]], context_key: str) -> dict[str, Any]:
        rule_keys = {(s["repo"], s["file"], s[context_key], s["provider"]) for s in rule_sites}
        missed = alias_keys - rule_keys
        missed_handlers = alias_handlers - {(s["repo"], s["file"], s[context_key]) for s in rule_sites}
        missed_repos = alias_repos - {s["repo"] for s in rule_sites}
        terms = Counter()
        for _, _, _, provider in missed:
            low = provider.lower()
            for term in TERMS:
                if term in low:
                    terms[term] += 1
        return {
            "rule_sites": len(rule_sites),
            "rule_handler_target_sites": len(rule_keys),
            "alias_sites": len(alias_keys),
            "missed_sites": len(missed),
            "missed_share_pct": (100.0 * len(missed) / len(alias_keys)) if alias_keys else 0.0,
            "missed_handlers": len(missed_handlers),
            "missed_handler_share_pct": (100.0 * len(missed_handlers) / len(alias_handlers)) if alias_handlers else 0.0,
            "missed_repos": len(missed_repos),
            "missed_term_counts": dict(terms),
        }

    zift_compare = compare(zift_sites, "context_function")
    primary_compare = compare(primary_sites, "context_function")
    secondary_compare = compare(secondary_sites, "context_function")

    summary = []
    for rule, sites, cmp in [
        ("zift 0.2.1 py-fastapi-depends", zift_sites, zift_compare),
        ("zift 0.1.9 py-fastapi-depends (text identical)", zift_sites, zift_compare),
        ("baseline primary default-param Depends", primary_sites, primary_compare),
        ("baseline secondary full incl Annotated", secondary_sites, secondary_compare),
    ]:
        cnt = count_rule(sites, route_handlers, {s["repo"] for s in sites})
        summary.append({
            "rule": rule,
            "mechanical": "yes",
            "sites": cnt["sites"],
            "handler_target_sites": cnt["handler_target_sites"],
            "handlers_with_ge1": cnt["handlers"],
            "repos_with_ge1": cnt["repos"],
            **{k: v for k, v in cmp.items() if k not in {"missed_term_counts"}},
            "missed_terms": "; ".join(f"{k}={v}" for k, v in sorted(cmp["missed_term_counts"].items())),
        })
    write_csv(OUT / "task2_summary.csv", summary)

    term_rows = []
    for rule, cmp in [
        ("zift 0.2.1", zift_compare),
        ("zift 0.1.9 (identical)", zift_compare),
        ("baseline primary", primary_compare),
        ("baseline secondary", secondary_compare),
    ]:
        for term in TERMS:
            term_rows.append({
                "rule": rule,
                "term": term,
                "missed_sites_with_term": cmp["missed_term_counts"].get(term, 0),
                "mechanical": "yes",
            })
    write_csv(OUT / "task2_missed_terms.csv", term_rows)

    metadata = {
        "task": 2,
        "date": run_date,
        "commit": commit,
        "python": sys.version.split()[0],
        "seed": SEED,
        "production_files": n_files,
        "zift_versions": ["0.2.1", "0.1.9"],
        "zift_rule_sha256": {
            "0.2.1": hashlib.sha256((OUT / "task2_zift_0.2.1.toml").read_bytes()).hexdigest(),
            "0.1.9": hashlib.sha256((OUT / "task2_zift_0.1.9.toml").read_bytes()).hexdigest(),
        },
        "inputs": {
            "v4_reports": str(V4),
            "v5_reports": str(V5),
            "source": str(SOURCE),
            "alias_aware_script": str(ROOT / "analysis" / "rq1_confound_pass.py"),
        },
        "mechanical": "all numbers mechanical; no human check",
        "failures": failures[:100],
        "failure_count": len(failures),
    }
    (OUT / "task2_metadata.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    with (OUT / "task2_failures.md").open("w", encoding="utf-8") as fh:
        fh.write("# Task 2 failures and skips\n\n")
        if failures:
            for f in failures:
                fh.write(f"- {f}\n")
        else:
            fh.write("- None.\n")
        fh.write("\nZift 0.1.9 is byte-identical to 0.2.1; the same matcher and\n")
        fh.write("site table are used for both, and the summary records identical counts.\n")

    print(json.dumps({"summary": summary, "failures": len(failures)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
