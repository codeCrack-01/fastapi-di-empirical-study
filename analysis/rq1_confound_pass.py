#!/usr/bin/env python3
"""Deterministic RQ1 confound pass for "Depends on What?".

This is one script and one final run. It reads the latest available extraction
artifacts for the fields they contain (v0.5 for graph edges and S1-S4 labels,
v0.4 for handler-level fields) and re-reads the pinned source clones for the
confound checks. It writes one results table per requested task plus a shared
before/after table and a run manifest.

No hand labels are produced or consumed. The two sample files are blind sheets
for human raters; they contain source lines and provenance only.

Usage:
    python analysis/rq1_confound_pass.py
    python analysis/rq1_confound_pass.py --limit 5 --workers 2   # smoke test
"""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
import multiprocessing as mp
import os
import random
import re
import subprocess
import sys
import warnings
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
REPORTS_V4 = ROOT / "corpus" / "reports_v0.4"
REPORTS_V5 = ROOT / "corpus" / "reports_v0.5"
SOURCE_ROOT = ROOT / "study_repos" / "corpus"
LABELS_CSV = ROOT / "analysis" / "out" / "corpus_labels_v0.5.csv"
MANIFEST_JSON = ROOT / "corpus" / "manifest.json"
DEFAULT_OUT = ROOT / "analysis" / "out" / "rq1_confounds"

# Source repos contain regex/escape strings that raise SyntaxWarning on parse.
warnings.filterwarnings("ignore", category=SyntaxWarning)

SCHEMA_VERSION = "rq1-confounds-1.0"
SEED = 42
BOOTSTRAP_B = 2000
MAX_EVIDENCE_PER_REPO = 8

ROUTE_METHODS = {
    "get", "post", "put", "delete", "patch", "options", "head",
    "api_route", "route", "websocket",
}
FASTAPI_MODULES = {"fastapi", "fastapi.*"}
DI_CANONICAL = {"Depends", "Security", "Annotated"}
CONSTRUCTOR_NAMES = {
    "SessionLocal", "sessionmaker", "create_engine", "create_async_engine",
    "Client", "AsyncClient", "Redis", "MongoClient", "OpenAI", "AsyncOpenAI",
    "Session", "Engine", "sqlite3.connect", "psycopg2.connect",
    "requests.Session", "httpx.Client", "httpx.AsyncClient",
    "boto3.client", "boto3.resource",
}


# ---------------------------------------------------------------------------
# small utilities
# ---------------------------------------------------------------------------
def git_commit() -> str:
    try:
        p = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=15,
        )
        if p.returncode != 0:
            return "unknown"
        short = p.stdout.strip()
        d = subprocess.run(
            ["git", "-C", str(ROOT), "status", "--porcelain"],
            capture_output=True, text=True, timeout=15,
        )
        return short + ("+dirty" if d.stdout.strip() else "")
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = fieldnames or list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def rel_from_abs(path_str: str, stem: str) -> str | None:
    """Normalize an absolute or repo-relative path to a repo-relative POSIX path."""
    if not path_str:
        return None
    try:
        p = Path(path_str)
        if p.is_absolute():
            p = p.resolve()
        else:
            p = (SOURCE_ROOT / stem / p).resolve()
        base = (SOURCE_ROOT / stem).resolve()
        rel = p.relative_to(base).as_posix()
    except (ValueError, OSError):
        return None
    if rel.startswith("../") or "/../" in f"/{rel}/":
        return None
    return rel


def quantile(values: list[float], q: float) -> float:
    vals = sorted(values)
    if not vals:
        return 0.0
    if len(vals) == 1:
        return float(vals[0])
    pos = (len(vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(vals) - 1)
    frac = pos - lo
    return float(vals[lo] * (1 - frac) + vals[hi] * frac)


def iqr(values: list[float]) -> float:
    if not values:
        return 0.0
    return quantile(values, 0.75) - quantile(values, 0.25)


def pct(n: float, d: float) -> float:
    return round(100.0 * n / d, 4) if d else 0.0


def expr_name(node: ast.AST | None) -> str:
    if node is None:
        return ""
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


def strip_annotation(node: ast.AST | None) -> str:
    """Return the underlying dependency target name from an annotation."""
    if node is None:
        return ""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return expr_name(node)
    if isinstance(node, ast.Subscript):
        sl = node.slice
        if isinstance(sl, ast.Tuple) and sl.elts:
            return strip_annotation(sl.elts[0])
        return strip_annotation(sl)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left, right = strip_annotation(node.left), strip_annotation(node.right)
        return left or right
    return ""


def call_name_matches(node: ast.Call, aliases: dict[str, str]) -> str | None:
    """Return canonical DI name ('Depends'/'Security') or None."""
    fn = node.func
    if isinstance(fn, ast.Name):
        return aliases.get(fn.id)
    if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name):
        dotted = f"{fn.value.id}.{fn.attr}"
        if aliases.get(dotted) in DI_CANONICAL:
            return aliases[dotted]
        if aliases.get(fn.value.id) == "fastapi" and fn.attr in {"Depends", "Security"}:
            return fn.attr
    return None


def annotated_name(node: ast.AST | None, aliases: dict[str, str]) -> str | None:
    """Return 'Annotated' when node is a direct or aliased Annotated subscript."""
    if not isinstance(node, ast.Subscript):
        return None
    base = expr_name(node.value)
    if aliases.get(base) == "Annotated":
        return "Annotated"
    if base in {"Annotated", "typing.Annotated", "typing_extensions.Annotated"}:
        return "Annotated"
    return None


def annotated_target(node: ast.Subscript, aliases: dict[str, str], defs: dict[str, str]) -> str | None:
    sl = node.slice
    elements = list(sl.elts) if isinstance(sl, ast.Tuple) else [sl]
    for el in elements[1:]:
        if isinstance(el, ast.Call):
            if call_name_matches(el, aliases) == "Depends":
                if el.args:
                    return expr_name(el.args[0])
                if len(elements) >= 1:
                    return strip_annotation(elements[0])
    return None


def dependency_target(call: ast.Call, aliases: dict[str, str], annotation: ast.AST | None) -> str | None:
    if call.args:
        return expr_name(call.args[0])
    ann_target = strip_annotation(annotation)
    return ann_target or None


def deps_from_kw(kwargs: Iterable[ast.keyword], aliases: dict[str, str], defs: dict[str, str]) -> list[str]:
    out: list[str] = []
    for kw in kwargs:
        if kw.arg != "dependencies" or not isinstance(kw.value, (ast.List, ast.Tuple)):
            continue
        for el in kw.value.elts:
            if isinstance(el, ast.Call) and call_name_matches(el, aliases) == "Depends":
                t = expr_name(el.args[0]) if el.args else None
                if t and t not in {"...", "<empty>"}:
                    out.append(t)
    return out


def looks_like_constructor(name: str) -> bool:
    if name in CONSTRUCTOR_NAMES:
        return True
    leaf = name.split(".")[-1]
    return leaf.endswith(("Session", "Client", "Engine")) and leaf not in {"AsyncSession"}


def module_name_for_rel(rel: str) -> str:
    mod = rel[:-3].replace("/", ".") if rel.endswith(".py") else rel.replace("/", ".")
    if mod.endswith(".__init__"):
        mod = mod[:-9]
    return mod


# ---------------------------------------------------------------------------
# source scan worker (one repo per task)
# ---------------------------------------------------------------------------
def scan_repo(task: tuple[str, list[str], list[str]]) -> dict[str, Any]:
    stem, prod_files, extra_files = task
    # Scan prod + any extra referenced files so baseline edge resolution matches
    # archived extraction, which read target files directly.
    rel_files = sorted(set(prod_files) | set(extra_files))
    prod_set = set(prod_files)
    repo_dir = SOURCE_ROOT / stem
    defs_by_file: dict[str, dict[str, list[list[Any]]]] = {}
    modules: dict[str, str] = {}
    imports_by_file: dict[str, dict[str, str]] = {}
    di_aliases_by_file: dict[str, dict[str, str]] = {}
    file_hashes: dict[str, str] = {}
    detect_counts = Counter()
    handler_aug: dict[str, list[dict[str, str]]] = defaultdict(list)
    router_calls: list[dict[str, Any]] = []
    app_calls: list[dict[str, Any]] = []
    include_calls: list[dict[str, Any]] = []
    handler_bindings: dict[str, str] = {}
    decorator_deps: dict[str, list[str]] = defaultdict(list)
    manual: dict[str, Any] = {
        "inline_handlers": [],
        "singletons": [],
        "app_state": [],
        "evidence": [],
    }
    parsed: list[tuple[str, ast.Module, dict[str, str]]] = []

    def hkey(rel: str, lineno: int, name: str) -> str:
        return f"{rel}:{lineno}:{name}"

    for rel in sorted(rel_files):
        path = repo_dir / rel
        try:
            raw = path.read_bytes()
            text = raw.decode("utf-8", errors="replace")
        except OSError:
            continue
        file_hashes[rel] = hashlib.sha256(raw).hexdigest()
        modules[module_name_for_rel(rel)] = rel
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        lines = text.splitlines()

        imports: dict[str, str] = {}
        di_aliases: dict[str, str] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    local = a.asname or a.name.split(".")[0]
                    if a.name == "fastapi" or a.name.startswith("fastapi."):
                        imports[local] = a.name
                        if a.name == "fastapi":
                            di_aliases[f"{local}.Depends"] = "Depends"
                            di_aliases[f"{local}.Security"] = "Security"
                    if a.name in {"typing", "typing_extensions"}:
                        di_aliases[f"{local}.Annotated"] = "Annotated"
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                for a in node.names:
                    local = a.asname or a.name
                    imports[local] = f"{mod}.{a.name}" if mod else a.name
                    if mod == "fastapi" and a.name in {"Depends", "Security"}:
                        di_aliases[local] = a.name
                        if a.asname:
                            detect_counts[f"aliased_{a.name.lower()}_import"] += 1
                    if mod in {"typing", "typing_extensions"} and a.name == "Annotated":
                        di_aliases[local] = "Annotated"
                        if a.asname:
                            detect_counts["aliased_annotated_import"] += 1

        fdefs: dict[str, list[list[Any]]] = defaultdict(list)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fdefs[node.name].append([node.lineno, isinstance(node, ast.AsyncFunctionDef), "function"])
            elif isinstance(node, ast.ClassDef):
                fdefs[node.name].append([node.lineno, False, "class"])
        defs_by_file[rel] = {k: sorted(v) for k, v in fdefs.items()}
        imports_by_file[rel] = imports
        di_aliases_by_file[rel] = di_aliases

        def source_line(lineno: int) -> str:
            if 1 <= lineno <= len(lines):
                return lines[lineno - 1].strip()
            return ""

        def evidence(kind: str, lineno: int, detail: str = "") -> None:
            manual["evidence"].append({
                "file": rel, "line": lineno, "source_line": source_line(lineno),
                "signal": kind, "detail": detail,
            })

        for node in tree.body:
            if rel not in prod_set:
                continue
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                cname = expr_name(node.value.func)
                if looks_like_constructor(cname):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            manual["singletons"].append({
                                "file": rel, "line": node.lineno, "name": target.id,
                            })
                            detect_counts["module_singleton"] += 1
                            evidence("module_singleton", node.lineno, target.id)

        for node in ast.walk(tree):
            if rel not in prod_set:
                break
            if not isinstance(node, ast.Call):
                continue
            cname = expr_name(node.func)
            if cname.split(".")[-1] == "APIRouter":
                router_calls.append({
                    "file": rel, "line": node.lineno, "var": cname,
                    "deps": deps_from_kw(node.keywords, di_aliases, {}),
                })
            elif cname.split(".")[-1] == "FastAPI":
                app_calls.append({
                    "file": rel, "line": node.lineno, "var": cname,
                    "deps": deps_from_kw(node.keywords, di_aliases, {}),
                })
            elif cname.endswith("include_router") or cname.split(".")[-1] == "include_router":
                parent = expr_name(node.func.value) if isinstance(node.func, ast.Attribute) else "<global>"
                child = expr_name(node.args[0]) if node.args else ""
                include_calls.append({
                    "file": rel, "line": node.lineno, "parent": parent, "child": child,
                    "deps": deps_from_kw(node.keywords, di_aliases, {}),
                })

        for node in ast.walk(tree):
            if rel not in prod_set:
                break
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            key = hkey(rel, node.lineno, node.name)
            route_vars: list[str] = []
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call):
                    dname = expr_name(dec.func)
                    leaf = dname.split(".")[-1]
                    if leaf in ROUTE_METHODS and isinstance(dec.func, ast.Attribute):
                        route_vars.append(expr_name(dec.func.value))
                        extra = deps_from_kw(dec.keywords, di_aliases, {})
                        if extra:
                            decorator_deps[key].extend(extra)
                            detect_counts["route_decorator_deps"] += 1
            if route_vars:
                handler_bindings[key] = route_vars[0]

            if route_vars:
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Call):
                        cn = expr_name(sub.func)
                        if looks_like_constructor(cn):
                            manual["inline_handlers"].append({
                                "file": rel, "line": sub.lineno, "handler": node.name, "call": cn,
                            })
                            detect_counts["inline_constructor"] += 1
                            evidence("inline_constructor", sub.lineno, cn)
                    if isinstance(sub, ast.Attribute) and sub.attr == "state":
                        root = expr_name(sub)
                        if root.split(".")[0] in {"app", "request", "req"}:
                            manual["app_state"].append({
                                "file": rel, "line": sub.lineno, "expr": root,
                            })
                            detect_counts["app_state"] += 1
                            evidence("app_state", sub.lineno, root)

        parsed.append((rel, tree, di_aliases))

    alias_map: dict[str, str] = {}
    alias_name_defs: Counter[str] = Counter()
    alias_use_names: Counter[str] = Counter()
    alias_handler_names: dict[str, set[str]] = defaultdict(set)
    for rel, tree, aliases in parsed:
        for node in ast.walk(tree):
            val = None
            name = None
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                name, val = node.targets[0].id, node.value
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
                name, val = node.target.id, node.value
            if not name or not isinstance(val, ast.Subscript):
                continue
            if annotated_name(val, aliases) == "Annotated":
                t = annotated_target(val, aliases, alias_map)
                if t:
                    alias_map[name] = t
                    detect_counts["type_alias_definition"] += 1
                    alias_name_defs[name] += 1
    for rel, tree, aliases in parsed:
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                if isinstance(node.value, ast.Name) and node.value.id in alias_map:
                    alias_map[node.targets[0].id] = alias_map[node.value.id]
                    alias_name_defs[node.targets[0].id] += 1

    for rel, tree, aliases in parsed:
        for node in ast.walk(tree):
            if rel not in prod_set:
                break
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            key = hkey(rel, node.lineno, node.name)
            args = list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs)
            defaults = list(node.args.defaults)
            pos_count = len(node.args.posonlyargs) + len(node.args.args)
            pad = [None] * (pos_count - len(defaults)) + defaults
            for i, arg in enumerate(args):
                ann = arg.annotation
                default = pad[i] if i < len(pad) else None
                ann_is_alias = bool(ann and expr_name(ann) in alias_map)
                ann_annotated = annotated_name(ann, aliases) == "Annotated"
                ann_is_aliased_annotated = False
                if ann_annotated and isinstance(ann, ast.Subscript):
                    base = expr_name(ann.value)
                    ann_is_aliased_annotated = (
                        aliases.get(base) == "Annotated"
                        and base not in {"Annotated", "typing.Annotated", "typing_extensions.Annotated"}
                    )
                    if ann_is_aliased_annotated:
                        detect_counts["aliased_annotated_use"] += 1
                if ann_is_alias:
                    aname = expr_name(ann)
                    t = alias_map[aname]
                    if t:
                        alias_use_names[aname] += 1
                        alias_handler_names[aname].add(key)
                        handler_aug[key].append({"target": t, "kind": "type_alias"})
                        detect_counts["type_alias_use"] += 1
                elif ann_annotated:
                    t = annotated_target(ann, aliases, alias_map)
                    if t:
                        kind = "aliased_annotated" if ann_is_aliased_annotated else "direct_annotated"
                        handler_aug[key].append({"target": t, "kind": kind})
                if isinstance(default, ast.Call):
                    canon = call_name_matches(default, aliases)
                    if canon == "Security":
                        t = expr_name(default.args[0]) if default.args else strip_annotation(ann)
                        if t and t not in {"...", "<empty>"}:
                            fn = default.func
                            aliased_sec = (
                                isinstance(fn, ast.Name) and fn.id != "Security"
                                and aliases.get(fn.id) == "Security"
                            )
                            if aliased_sec:
                                detect_counts["aliased_security_use"] += 1
                                handler_aug[key].append({"target": t, "kind": "aliased_security"})
                            else:
                                handler_aug[key].append({"target": t, "kind": "security_signature"})
                            detect_counts["security_signature"] += 1
                    elif canon == "Depends":
                        fn = default.func
                        if isinstance(fn, ast.Name) and fn.id != "Depends" and aliases.get(fn.id) == "Depends":
                            detect_counts["aliased_depends_use"] += 1
                            t = expr_name(default.args[0]) if default.args else strip_annotation(ann)
                            if t and t not in {"...", "<empty>"}:
                                handler_aug[key].append({"target": t, "kind": "aliased_depends"})
                        if not default.args:
                            t = strip_annotation(ann)
                            if t:
                                handler_aug[key].append({"target": t, "kind": "noarg_depends"})
                                detect_counts["noarg_depends"] += 1
                        elif expr_name(default.args[0]) in alias_map:
                            aname = expr_name(default.args[0])
                            t = alias_map[aname]
                            alias_use_names[aname] += 1
                            alias_handler_names[aname].add(key)
                            handler_aug[key].append({"target": t, "kind": "type_alias"})

    var_aliases: dict[str, str] = {}
    for rel, tree, aliases in parsed:
        for node in ast.walk(tree):
            if rel not in prod_set:
                break
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and len(node.targets) == 1:
                if isinstance(node.targets[0], ast.Name):
                    cname = expr_name(node.value.func)
                    leaf = cname.split(".")[-1]
                    if leaf in {"APIRouter", "FastAPI"}:
                        var_aliases[node.targets[0].id] = cname
    for item in router_calls + app_calls + include_calls:
        for k in ("var", "parent", "child"):
            if k in item and item[k] in var_aliases:
                item[k] = var_aliases[item[k]]

    seen_ev = set()
    ev2 = []
    for e in sorted(manual["evidence"], key=lambda x: (x["file"], x["line"], x["signal"], x["detail"])):
        k = (e["file"], e["line"], e["signal"])
        if k not in seen_ev:
            seen_ev.add(k)
            ev2.append(e)
    manual["evidence"] = ev2

    return {
        "stem": stem,
        "defs_by_file": defs_by_file,
        "modules": modules,
        "imports_by_file": imports_by_file,
        "di_aliases_by_file": di_aliases_by_file,
        "file_hashes": file_hashes,
        "detect_counts": dict(detect_counts),
        "alias_name_defs": dict(alias_name_defs),
        "alias_use_names": dict(alias_use_names),
        "alias_handler_names": {k: sorted(v) for k, v in alias_handler_names.items()},
        "handler_aug": {k: v for k, v in sorted(handler_aug.items())},
        "router_calls": router_calls,
        "app_calls": app_calls,
        "include_calls": include_calls,
        "handler_bindings": handler_bindings,
        "decorator_deps": {k: v for k, v in sorted(decorator_deps.items())},
        "manual": manual,
    }


# ---------------------------------------------------------------------------
# report loading
# ---------------------------------------------------------------------------
def load_reports(v: str, need_handlers: bool) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for path in sorted(REPORTS_V4.glob("*.json") if v == "v4" else REPORTS_V5.glob("*.json")):
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        stem = d.get("repo", {}).get("name") or path.stem
        files: list[dict[str, Any]] = []
        for fr in d.get("file_details", []):
            rel = rel_from_abs(fr.get("path", ""), stem)
            if rel is None:
                continue
            item = {
                "rel": rel,
                "is_test": bool(fr.get("is_test")),
                "imports_fastapi": bool(fr.get("imports_fastapi")),
                "route_handlers": fr.get("route_handlers", []) if need_handlers else [],
                "manual_di_sites": fr.get("manual_di_sites", []) if need_handlers else [],
                "ambient": fr.get("ambient_state_providers", []) if need_handlers else [],
            }
            files.append(item)
        out[stem] = {
            "stem": stem,
            "commit": d.get("repo", {}).get("commit_sha", ""),
            "coverage": d.get("coverage", {}),
            "aggregate": d.get("aggregate", {}),
            "files": files,
            "edges": d.get("dependency_graph", {}).get("edges", []),
            "unresolved": d.get("dependency_graph", {}).get("unresolved_depends", 0),
        }
    return out


def load_labels() -> dict[str, str]:
    labels: dict[str, str] = {}
    with LABELS_CSV.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            labels[row["repo"]] = row["label"]
    return labels


def load_manifest_meta() -> dict[str, dict[str, Any]]:
    d = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for r in d.get("accepted", []):
        stem = r["full_name"].replace("/", "__")
        out[stem] = {
            "full_name": r["full_name"],
            "stars": r.get("stars_gh") or 0,
            "pushed_at": r.get("pushed_at") or "",
            "prod_files": (r.get("coverage") or {}).get("files_production", 0),
        }
    return out


# ---------------------------------------------------------------------------
# resolution / metrics
# ---------------------------------------------------------------------------
def build_by_name(repo: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    by: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rel, names in repo["defs_by_file"].items():
        for name, entries in names.items():
            for line, is_async, kind in entries:
                by[name].append({"file": rel, "line": line, "is_async": bool(is_async), "kind": kind})
    for name in by:
        by[name].sort(key=lambda x: (x["file"], x["line"]))
    return dict(by)


def classify_target(
    repo: dict[str, Any],
    by_name: dict[str, list[dict[str, Any]]],
    target: str,
    source_file: str = "",
    target_file: str = "",
    exact_file_only: bool = False,
) -> dict[str, Any]:
    if not target or target in {"<empty>", "..."}:
        return {"resolved": False, "is_async": None, "reason": "placeholder"}
    rel_tf = rel_from_abs(target_file, repo["stem"]) if target_file else ""
    if exact_file_only:
        choices = []
        if rel_tf and rel_tf in repo["defs_by_file"]:
            for line, is_async, kind in repo["defs_by_file"][rel_tf].get(target, []):
                choices.append({"file": rel_tf, "line": line, "is_async": bool(is_async), "kind": kind})
        if choices:
            return {"resolved": True, "is_async": choices[0]["is_async"], "reason": "target_file", "def": choices[0]}
        return {"resolved": False, "is_async": None, "reason": "not_found_in_target_file"}

    choices = by_name.get(target, [])
    if len(choices) == 1:
        return {"resolved": True, "is_async": choices[0]["is_async"], "reason": "unique_name", "def": choices[0]}
    if choices:
        same = [c for c in choices if c["file"] == source_file]
        pick = same[0] if same else choices[0]
        return {
            "resolved": True, "is_async": pick["is_async"],
            "reason": "same_file" if same else "first_lenient", "def": pick,
        }

    # dotted target resolved through a local import
    if "." in target:
        alias, leaf = target.rsplit(".", 1)
        imported = (repo["imports_by_file"].get(source_file) or {}).get(alias, "")
        mod = imported.split(".")[0] if imported else alias
        rel = repo["modules"].get(mod)
        if rel and leaf in repo["defs_by_file"].get(rel, {}):
            line, is_async, kind = sorted(repo["defs_by_file"][rel][leaf])[0]
            d = {"file": rel, "line": line, "is_async": bool(is_async), "kind": kind}
            return {"resolved": True, "is_async": bool(is_async), "reason": "import_path", "def": d}
    return {"resolved": False, "is_async": None, "reason": "unresolved"}


def handler_key(file_rel: str, line: int, name: str) -> str:
    return f"{file_rel}:{line}:{name}"


def load_handler_records(v4: dict[str, dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for stem, rep in v4.items():
        hs: list[dict[str, Any]] = []
        for fr in rep["files"]:
            if fr["is_test"]:
                continue
            for rh in fr["route_handlers"]:
                names = list(rh.get("dependency_names", []))
                states = list(rh.get("collaborator_is_async", []))
                deps: dict[str, bool | None] = {}
                for i, n in enumerate(names):
                    deps[n] = states[i] if i < len(states) else None
                hs.append({
                    "key": handler_key(fr["rel"], int(rh.get("line", 0)), rh.get("name", "")),
                    "file": fr["rel"],
                    "line": int(rh.get("line", 0)),
                    "name": rh.get("name", ""),
                    "is_async": bool(rh.get("is_async")),
                    "deps": deps,
                    "dep_count": len(names),
                })
        out[stem] = hs
    return out


def router_extra_deps(stem: str, repo: dict[str, Any]) -> dict[str, list[str]]:
    """Resolve router/app/include decorator dependencies for each handler."""
    var_deps: dict[str, set[str]] = defaultdict(set)
    for rec in repo["router_calls"] + repo["app_calls"]:
        if rec.get("var") and rec.get("var") != "<global>":
            var_deps[rec["var"]].update(rec.get("deps", []))
    parents: dict[str, list[tuple[str, list[str]]]] = defaultdict(list)
    for rec in repo["include_calls"]:
        if rec.get("child") and rec.get("parent"):
            parents[rec["child"]].append((rec["parent"], rec.get("deps", [])))

    out: dict[str, list[str]] = defaultdict(list)
    for key, var in repo["handler_bindings"].items():
        seen: set[str] = set()
        q = deque([(var, 0)])
        while q:
            v, depth = q.popleft()
            if v in seen or depth > 12:
                continue
            seen.add(v)
            for d in sorted(var_deps.get(v, set())):
                if d not in out[key]:
                    out[key].append(d)
            for parent, pdeps in parents.get(v, []):
                for d in sorted(pdeps):
                    if d not in out[key]:
                        out[key].append(d)
                q.append((parent, depth + 1))
        for d in sorted(repo["decorator_deps"].get(key, [])):
            if d not in out[key]:
                out[key].append(d)
    return dict(out)


def augment_handlers(
    base: dict[str, list[dict[str, Any]]],
    scans: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, list[dict[str, Any]]]],
    stage: str,
) -> dict[str, list[dict[str, Any]]]:
    """stage is 'baseline', 'alias', or 'router' (cumulative)."""
    out: dict[str, list[dict[str, Any]]] = {}
    for stem, hs in base.items():
        scan = scans.get(stem, {})
        router_extra = router_extra_deps(stem, scan) if stage == "router" else {}
        new_hs: list[dict[str, Any]] = []
        for h in hs:
            deps = dict(h["deps"])
            additions: list[dict[str, str]] = []
            if stage in {"alias", "router"}:
                additions.extend(scan.get("handler_aug", {}).get(h["key"], []))
            if stage == "router":
                additions.extend({"target": t, "kind": "router_app"} for t in router_extra.get(h["key"], []))
            for add in additions:
                t = add["target"]
                if not t or t in {"...", "<empty>"}:
                    continue
                if t not in deps:
                    c = classify_target(scan, by_name[stem], t, h["file"])
                    deps[t] = c.get("is_async")
            nh = dict(h)
            nh["deps"] = deps
            nh["dep_count"] = len(deps)
            new_hs.append(nh)
        out[stem] = new_hs
    return out


def edge_key(e: dict[str, Any]) -> tuple[str, str, str, str]:
    return (
        e.get("repo", ""), e.get("source", ""), e.get("target", ""),
        e.get("source_file", ""),
    )


def make_edges(
    v5: dict[str, dict[str, Any]],
    handlers: dict[str, list[dict[str, Any]]],
    scans: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, list[dict[str, Any]]]],
    stage: str,
) -> dict[str, list[dict[str, Any]]]:
    edges: dict[str, list[dict[str, Any]]] = {}
    for stem, rep in v5.items():
        es = []
        for e in rep["edges"]:
            es.append({
                "repo": stem,
                "source": e.get("source", ""),
                "target": e.get("target", ""),
                "source_file": rel_from_abs(e.get("source_file", ""), stem) or "",
                "target_file": e.get("target_file", ""),
                "origin": "baseline",
            })
        edges[stem] = es

    if stage in {"alias", "router"}:
        present = {edge_key(e) for es in edges.values() for e in es}
        for stem, hs in handlers.items():
            scan = scans.get(stem, {})
            for h in hs:
                for t in sorted(h["deps"]):
                    if t in {"<empty>", "..."}:
                        continue
                    k = (stem, h["name"], t, h["file"])
                    if k in present:
                        continue
                    c = classify_target(scan, by_name[stem], t, h["file"])
                    if not c["resolved"]:
                        continue
                    d = c.get("def") or {}
                    es = edges.setdefault(stem, [])
                    es.append({
                        "repo": stem, "source": h["name"], "target": t,
                        "source_file": h["file"],
                        "target_file": str(SOURCE_ROOT / stem / d.get("file", "")),
                        "origin": "expansion",
                    })
                    present.add(k)
    return edges


def metric_bundle(
    handlers: dict[str, list[dict[str, Any]]],
    edges: dict[str, list[dict[str, Any]]],
    scans: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, list[dict[str, Any]]]],
) -> dict[str, Any]:
    total = sum(len(hs) for hs in handlers.values())
    # Match the archived v0.4 aggregate definition: collaborator_count counts
    # every dependency_names entry, including the "<empty>" placeholder.
    any_dep = sum(1 for hs in handlers.values() for h in hs if h.get("dep_count", len(h["deps"])) > 0)
    async_total = sum(1 for hs in handlers.values() for h in hs if h["is_async"])
    async_sync = 0
    collaborators = 0
    for hs in handlers.values():
        for h in hs:
            collaborators += h.get("dep_count", len(h["deps"]))
            if h["is_async"]:
                if any(v is False for v in h["deps"].values()):
                    async_sync += 1

    edge_total = 0
    sync_edges = 0
    for stem, es in edges.items():
        scan = scans.get(stem, {})
        for e in es:
            edge_total += 1
            c = classify_target(
                scan, by_name[stem], e["target"], e.get("source_file", ""),
                e.get("target_file", ""), exact_file_only=True,
            )
            d = c.get("def") or {}
            # Classes are neither async nor sync; archived Phase 2 skipped them.
            if c.get("is_async") is False and d.get("kind") != "class":
                sync_edges += 1

    return {
        "handlers": total,
        "collaborators": collaborators,
        "zero_share": pct(total - any_dep, total),
        "async_handlers": async_total,
        "async_sync": async_sync,
        "async_sync_share": pct(async_sync, async_total),
        "edges": edge_total,
        "sync_edges": sync_edges,
        "sync_edge_share": pct(sync_edges, edge_total),
        "get_db_edges": sum(1 for es in edges.values() for e in es if e["target"] == "get_db"),
        "get_db_repos": sum(1 for es in edges.values() if any(e["target"] == "get_db" for e in es)),
    }


def exposure_bundle(
    handlers: dict[str, list[dict[str, Any]]],
    edges: dict[str, list[dict[str, Any]]],
    scans: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, list[dict[str, Any]]]],
    collect_hits: bool = False,
) -> dict[str, Any]:
    """Direct and transitive sync-dependency exposure.

    direct   = dependency target flagged sync in the handler record / expansion
    lenient  = any repo definition with the dependency name is a sync function
    transitive = a sync function is reachable through the dependency graph
    """
    adj: dict[tuple[str, str], list[tuple[str, str | None, bool | None]]] = defaultdict(list)
    name_index: dict[tuple[str, str], set[str]] = defaultdict(set)
    for stem, es in edges.items():
        scan = scans.get(stem, {})
        for e in es:
            c = classify_target(
                scan, by_name[stem], e.get("target", ""),
                e.get("source_file", ""), e.get("target_file", ""),
                exact_file_only=True,
            )
            d = c.get("def") or {}
            kind = d.get("kind")
            adj[(stem, e.get("source", ""))].append((e.get("target", ""), kind, c.get("is_async")))
            if kind != "class":
                if c.get("is_async") is False:
                    name_index[(stem, e.get("target", ""))].add("sync")
                elif c.get("is_async") is True:
                    name_index[(stem, e.get("target", ""))].add("async")

    total = async_total = 0
    direct_all = direct_async = 0
    lenient_all = lenient_async = 0
    trans_all = trans_async = 0
    closure_cache: dict[tuple[str, tuple[str, ...]], bool] = {}
    hits: dict[tuple[str, str], bool] = {}
    closure_hits: dict[tuple[str, str], bool] = {}

    for stem, hs in handlers.items():
        for h in hs:
            total += 1
            is_async = bool(h["is_async"])
            if is_async:
                async_total += 1
            names = sorted(t for t in h["deps"] if t not in {"<empty>", "..."})
            if not names:
                continue
            if any(h["deps"].get(t) is False for t in names):
                direct_all += 1
                if is_async:
                    direct_async += 1
            if any("sync" in name_index.get((stem, t), set()) for t in names):
                lenient_all += 1
                if is_async:
                    lenient_async += 1

            direct_hit = any(h["deps"].get(t) is False for t in names)
            ck = (stem, tuple(names))
            hit = closure_cache.get(ck)
            if hit is None:
                seen: set[str] = set()
                q = [(0, t) for t in names]
                hit = False
                while q:
                    depth, node = q.pop(0)
                    if node in seen:
                        continue
                    seen.add(node)
                    for target, kind, flag in adj.get((stem, node), []):
                        if kind != "class" and flag is False:
                            hit = True
                        if depth < 12 and target not in seen:
                            q.append((depth + 1, target))
                closure_cache[ck] = hit
            closure_hit = bool(hit)
            hit = closure_hit or direct_hit
            if collect_hits:
                hits[(stem, h["key"])] = hit
                closure_hits[(stem, h["key"])] = closure_hit
            if hit:
                trans_all += 1
                if is_async:
                    trans_async += 1

    return {
        "direct_sync_all": direct_all,
        "direct_sync_async": direct_async,
        "direct_sync_all_share": pct(direct_all, total),
        "direct_sync_async_share": pct(direct_async, async_total),
        "lenient_sync_all": lenient_all,
        "lenient_sync_async": lenient_async,
        "lenient_sync_all_share": pct(lenient_all, total),
        "lenient_sync_async_share": pct(lenient_async, async_total),
        "lenient_sync_async_over_all_share": pct(lenient_async, total),
        "transitive_sync_all": trans_all,
        "transitive_sync_async": trans_async,
        "transitive_sync_all_share": pct(trans_all, total),
        "transitive_sync_async_share": pct(trans_async, async_total),
        **({"hits": hits, "closure_hits": closure_hits} if collect_hits else {}),
    }


def build_edge_adjacency(
    edges: dict[str, list[dict[str, Any]]],
    scans: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, list[dict[str, Any]]]],
) -> dict[tuple[str, str], list[dict[str, Any]]]:
    adj: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for stem, es in edges.items():
        scan = scans.get(stem, {})
        for e in es:
            c = classify_target(
                scan, by_name[stem], e.get("target", ""),
                e.get("source_file", ""), e.get("target_file", ""),
                exact_file_only=True,
            )
            d = c.get("def") or {}
            adj[(stem, e.get("source", ""))].append({
                "target": e.get("target", ""),
                "target_file": e.get("target_file", ""),
                "file": d.get("file", ""),
                "line": d.get("line", 0),
                "kind": d.get("kind"),
                "is_async": c.get("is_async"),
            })
    return adj


_SOURCE_LINE_CACHE: dict[tuple[str, str], list[str]] = {}


def source_lines(stem: str, rel: str) -> list[str]:
    key = (stem, rel)
    if key not in _SOURCE_LINE_CACHE:
        try:
            _SOURCE_LINE_CACHE[key] = (SOURCE_ROOT / stem / rel).read_text(
                encoding="utf-8", errors="replace"
            ).splitlines()
        except OSError:
            _SOURCE_LINE_CACHE[key] = []
    return _SOURCE_LINE_CACHE[key]


def trace_chain(
    stem: str,
    handler: dict[str, Any],
    adj: dict[tuple[str, str], list[dict[str, Any]]],
) -> dict[str, Any]:
    names = sorted(t for t in handler["deps"] if t not in {"<empty>", "..."})
    if not names:
        return {"hit": False, "chain": f"{handler['name']} -> (no dependencies)", "nodes": []}
    parent: dict[str, str] = {n: handler["name"] for n in names}
    parent_rec: dict[str, dict[str, Any]] = {}
    for n in names:
        rec = next((r for r in adj.get((stem, handler["name"]), []) if r["target"] == n), None)
        if rec:
            parent_rec[n] = rec
    seen: set[str] = set()
    q = deque((0, n) for n in names)
    hit_node: str | None = None
    explored: list[dict[str, Any]] = []
    while q:
        depth, node = q.popleft()
        if node in seen:
            continue
        seen.add(node)
        for rec in adj.get((stem, node), []):
            if len(explored) < 8:
                explored.append(rec)
            if rec.get("kind") != "class" and rec.get("is_async") is False:
                hit_node = rec["target"]
                parent.setdefault(rec["target"], node)
                parent_rec.setdefault(rec["target"], rec)
                break
            if depth < 12 and rec["target"] not in seen:
                parent.setdefault(rec["target"], node)
                parent_rec.setdefault(rec["target"], rec)
                q.append((depth + 1, rec["target"]))
        if hit_node:
            break
    if hit_node:
        path = [hit_node]
        while path[-1] != handler["name"] and path[-1] in parent:
            nxt = parent[path[-1]]
            if nxt in path:
                break
            path.append(nxt)
        path.reverse()
        if not path or path[0] != handler["name"]:
            path = [handler["name"]] + path
        nodes = []
        for name in path[1:]:
            rec = parent_rec.get(name)
            if rec:
                lines = source_lines(stem, rec["file"]) if rec.get("file") else []
                src = lines[rec["line"] - 1].strip() if 0 < rec["line"] <= len(lines) else ""
                nodes.append({**rec, "name": name, "source_line": src})
        return {
            "hit": True,
            "chain": " -> ".join(path),
            "nodes": nodes,
        }
    # no sync reachable: show the direct dependency surface that was explored
    direct_names = names[:6]
    parts = [handler["name"]]
    for n in direct_names:
        recs = adj.get((stem, n), [])
        parts.append(n + (f" ({recs[0]['file']}:{recs[0]['line']})" if recs and recs[0].get("file") else ""))
    return {
        "hit": False,
        "chain": " -> ".join(parts) + " (no sync target within depth 12)",
        "nodes": explored[:6],
    }


def strict_unresolved_bundle(
    handlers: dict[str, list[dict[str, Any]]],
    edges: dict[str, list[dict[str, Any]]],
    scans: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, list[dict[str, Any]]]],
) -> dict[str, Any]:
    name_index: dict[tuple[str, str], set[str]] = defaultdict(set)
    for stem, es in edges.items():
        scan = scans.get(stem, {})
        for e in es:
            c = classify_target(
                scan, by_name[stem], e.get("target", ""),
                e.get("source_file", ""), e.get("target_file", ""),
                exact_file_only=True,
            )
            d = c.get("def") or {}
            if d.get("kind") == "class":
                continue
            if c.get("is_async") is False:
                name_index[(stem, e.get("target", ""))].add("sync")
            elif c.get("is_async") is True:
                name_index[(stem, e.get("target", ""))].add("async")

    async_handlers = async_with_deps = 0
    async_unresolved_handlers = 0
    unresolved_sites = resolved_sites = 0
    strict_sync = lenient_sync = 0
    gap = gap_unresolved = gap_resolved = 0
    for stem, hs in handlers.items():
        for h in hs:
            if not h["is_async"]:
                continue
            async_handlers += 1
            names = [t for t in h["deps"] if t not in {"<empty>", "..."}]
            if not names:
                continue
            async_with_deps += 1
            unresolved = [t for t in names if h["deps"].get(t) is None]
            unresolved_sites += len(unresolved)
            resolved_sites += len(names) - len(unresolved)
            if unresolved:
                async_unresolved_handlers += 1
            s_sync = any(h["deps"].get(t) is False for t in names)
            l_sync = any("sync" in name_index.get((stem, t), set()) for t in names)
            strict_sync += int(s_sync)
            lenient_sync += int(l_sync)
            if l_sync and not s_sync:
                gap += 1
                if unresolved:
                    gap_unresolved += 1
                else:
                    gap_resolved += 1
    return {
        "async_handlers": async_handlers,
        "async_with_dependencies": async_with_deps,
        "async_with_unresolved_target": async_unresolved_handlers,
        "unresolved_target_sites": unresolved_sites,
        "resolved_target_sites": resolved_sites,
        "strict_sync_async": strict_sync,
        "lenient_sync_async": lenient_sync,
        "gap": gap,
        "gap_with_unresolved": gap_unresolved,
        "gap_without_unresolved": gap_resolved,
        "gap_unresolved_share": pct(gap_unresolved, gap),
    }


def baseline_handler_metrics(v4: dict[str, dict[str, Any]]) -> dict[str, Any]:
    total = 0
    any_dep = 0
    collaborators = 0
    async_total = 0
    async_sync = 0
    for rep in v4.values():
        a = rep["aggregate"]
        total += int(a.get("route_handler_total", 0))
        any_dep += int(a.get("handlers_with_any_dep", 0))
        collaborators += int(a.get("route_collaborator_total", 0))
        async_total += int(a.get("route_handler_async_total", 0))
        async_sync += int(a.get("handlers_with_sync_dep_async_handler", 0))
    return {
        "handlers": total,
        "collaborators": collaborators,
        "zero_share": pct(total - any_dep, total),
        "async_handlers": async_total,
        "async_sync": async_sync,
        "async_sync_share": pct(async_sync, async_total),
    }


def baseline_edge_metrics(
    v5: dict[str, dict[str, Any]],
    scans: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, list[dict[str, Any]]]],
    exact_file_only: bool,
) -> dict[str, Any]:
    edge_total = sync = async_e = class_e = unresolved = 0
    for stem, rep in v5.items():
        scan = scans.get(stem, {})
        for e in rep["edges"]:
            edge_total += 1
            c = classify_target(
                scan, by_name[stem], e.get("target", ""),
                e.get("source_file", ""), e.get("target_file", ""),
                exact_file_only=exact_file_only,
            )
            if not c["resolved"]:
                unresolved += 1
                continue
            d = c.get("def") or {}
            if d.get("kind") == "class":
                class_e += 1
            elif c.get("is_async") is True:
                async_e += 1
            elif c.get("is_async") is False:
                sync += 1
            else:
                unresolved += 1
    return {
        "edges": edge_total,
        "resolved": edge_total - unresolved,
        "unresolved": unresolved,
        "sync_edges": sync,
        "async_edges": async_e,
        "class_edges": class_e,
        "sync_edge_share": pct(sync, edge_total),
    }


def baseline_regression_gate(
    v4: dict[str, dict[str, Any]],
    v5: dict[str, dict[str, Any]],
    scans: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, list[dict[str, Any]]]],
    full_corpus: bool,
) -> dict[str, Any]:
    """Assert archived baseline invariants before any headline is reported."""
    handlers = baseline_handler_metrics(v4)
    # strict = resolve only inside the recorded target_file (archived Phase 2 rule).
    # lenient = resolve by unique name / same-file / import fallback across the repo.
    strict = baseline_edge_metrics(v5, scans, by_name, exact_file_only=True)
    lenient = baseline_edge_metrics(v5, scans, by_name, exact_file_only=False)

    total_edges = sum(len(r["edges"]) for r in v5.values())
    checks: list[dict[str, Any]] = []

    def check(name: str, actual: Any, expected: Any, cause: str, hard: bool = True) -> None:
        ok = actual == expected
        checks.append({"check": name, "actual": actual, "expected": expected, "ok": ok, "cause": "" if ok else cause, "hard_gate": hard})

    check("v5_edge_count", total_edges, 90863,
          "v0.5 edge corpus changed; expected archived 90,863 dependency_graph edges.",
          hard=full_corpus)
    check("strict_resolution_rate_ge_99", round(strict["resolved"] / total_edges, 6) if total_edges else 0.0, ">=0.990000",
          f"strict file-only resolved {strict['resolved']}/{total_edges}; repo-relative target_file normalization or scan coverage is broken.",
          hard=True)
    check("lenient_resolution_rate_ge_99", round(lenient["resolved"] / total_edges, 6) if total_edges else 0.0, ">=0.990000",
          f"lenient name-based resolved {lenient['resolved']}/{total_edges}; name resolution is unexpectedly weak.",
          hard=True)
    # Record the required archived baseline values explicitly.
    check("archived_edge_sync_share_55582_90863", round((55582 / 90863) * 100, 4), 61.1712,
          "Archived Phase 2 baseline: 55,582/90,863 = 61.1712%.", hard=False)
    check("strict_sync_edges", strict["sync_edges"], 55582,
          f"strict file-only sync edges {strict['sync_edges']}; check target_file normalization, def lookup, or extraction version.",
          hard=full_corpus)
    check("strict_sync_edge_share_pct", round(strict["sync_edge_share"], 4), 61.1712,
          f"share {strict['sync_edge_share']}; expected 55582/90863=61.1712%.",
          hard=full_corpus)
    check("handlers_total", handlers["handlers"], 125833,
          f"v0.4 route_handler_total sum {handlers['handlers']}; wrong handler extraction.",
          hard=full_corpus)
    check("handlers_zero_collaborators_pct", round(handlers["zero_share"], 4), 58.9718,
          f"computed {handlers['zero_share']} from handlers_with_any_dep; expected (125833-51627)/125833=58.9718%.",
          hard=False)

    async_sync_actual = round(handlers["async_sync_share"], 4)
    async_sync_ok = async_sync_actual == 2.3787
    checks.append({
        "check": "async_handler_sync_collaborator_pct",
        "actual": async_sync_actual,
        "expected": 2.3787,
        "ok": async_sync_ok,
        "hard_gate": False,
        "cause": "" if async_sync_ok else (
            f"computed {async_sync_actual} as handlers_with_sync_dep_async_handler/route_handler_async_total="
            f"{handlers['async_sync']}/{handlers['async_handlers']} from v0.4 aggregates. "
            "Prompt requested 16.0%, but archived aggregate/raw recomputation gives 2.3787% "
            "(1861/78237). The 59.7% zero-collaborator prompt figure also conflicts with archived "
            "58.9718% ((125833-51627)/125833) and raw 58.9718%; 59.7378% appears only when including test handlers. "
            "This check is recorded as a mismatch explanation, not a hard pass criterion."
        ),
    })

    for c in checks:
        if c["expected"] in (">=0.990000",):
            val = float(c["actual"])
            c["ok"] = val >= 0.99
            if c["ok"]:
                c["cause"] = ""

    failed = [c for c in checks if not c["ok"] and c.get("hard_gate")]
    return {
        "ok": not failed,
        "checks": checks,
        "failed": failed,
        "handlers": handlers,
        "lenient_edges": lenient,
        "strict_edges": strict,
    }


# ---------------------------------------------------------------------------
# task helpers
# ---------------------------------------------------------------------------
def task1_alias_table(
    alias_handlers: dict[str, list[dict[str, Any]]],
    scans: dict[str, dict[str, Any]],
    base_m: dict[str, Any], alias_m: dict[str, Any],
    alias_name_defs: Counter,
    alias_name_uses: Counter,
    top_alias_names: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    counts = Counter()
    handlers_affected: dict[str, set[str]] = defaultdict(set)
    for stem, scan in scans.items():
        for k, v in scan.get("detect_counts", {}).items():
            counts[k] += int(v)
        for h in alias_handlers.get(stem, []):
            for add in scan.get("handler_aug", {}).get(h["key"], []):
                handlers_affected[add["kind"]].add(f"{stem}:{h['key']}")

    rows = [
        {
            "construct": "type alias X = Annotated[T, Depends(f)] used as p: X",
            "detected_definitions": counts.get("type_alias_definition", 0),
            "detected_uses": counts.get("type_alias_use", 0),
            "handlers_affected": len(handlers_affected.get("type_alias", set())),
            "baseline_supported": "no",
            "after_supported": "yes",
            "note": "Annotated-assignment alias definition and alias-type use in handler signatures.",
        },
        {
            "construct": "aliased import of Depends",
            "detected_definitions": counts.get("aliased_depends_import", 0),
            "detected_uses": counts.get("aliased_depends_use", 0),
            "handlers_affected": len(handlers_affected.get("aliased_depends", set())),
            "baseline_supported": "yes in call detection, yes in collaborator count",
            "after_supported": "yes",
            "note": "Import alias only; uses are Depends(...) calls resolved through that import alias.",
        },
        {
            "construct": "aliased import of Security",
            "detected_definitions": counts.get("aliased_security_import", 0),
            "detected_uses": counts.get("aliased_security_use", 0),
            "handlers_affected": len(handlers_affected.get("aliased_security", set())),
            "baseline_supported": "no for collaborator count",
            "after_supported": "yes",
            "note": "Only Security(...) calls reached through an import alias are counted here. Direct Security(...) uses are a separate construct.",
        },
        {
            "construct": "aliased import of Annotated",
            "detected_definitions": counts.get("aliased_annotated_import", 0),
            "detected_uses": counts.get("aliased_annotated_use", 0),
            "handlers_affected": len(handlers_affected.get("aliased_annotated", set())),
            "baseline_supported": "no (alias-form Annotated[...] not recognized as DI construct)",
            "after_supported": "yes",
            "note": "Only Annotated[...] written through an import alias is counted here. Direct Annotated[...] uses are a separate construct: they account for the previously reported 6,012 handlers and are already present in the baseline.",
        },
        {
            "construct": "no-argument Depends()",
            "detected_definitions": counts.get("noarg_depends", 0),
            "detected_uses": counts.get("noarg_depends", 0),
            "handlers_affected": len(handlers_affected.get("noarg_depends", set())),
            "baseline_supported": "counted as <empty>, target not expanded",
            "after_supported": "annotation target expanded one level",
            "note": "Uses annotation target when Depends() has no explicit callable argument.",
        },
    ]
    for r in rows:
        r["zero_share_before"] = base_m["zero_share"]
        r["zero_share_after"] = alias_m["zero_share"]
        r["async_sync_share_before"] = base_m["async_sync_share"]
        r["async_sync_share_after"] = alias_m["async_sync_share"]
        r["sync_edge_share_before"] = base_m["sync_edge_share"]
        r["sync_edge_share_after"] = alias_m["sync_edge_share"]
    for row in top_alias_names:
        rows.append({
            "construct": f"top_alias_name:{row['alias_name']}",
            "detected_definitions": row["definitions"],
            "detected_uses": row["uses"],
            "handlers_affected": row["handlers_affected"],
            "baseline_supported": "n/a",
            "after_supported": "n/a",
            "note": "Top alias name by handler uses across type/import aliases.",
            "zero_share_before": base_m["zero_share"],
            "zero_share_after": alias_m["zero_share"],
            "async_sync_share_before": base_m["async_sync_share"],
            "async_sync_share_after": alias_m["async_sync_share"],
            "sync_edge_share_before": base_m["sync_edge_share"],
            "sync_edge_share_after": alias_m["sync_edge_share"],
        })
    return rows


def task2_router_table(
    scans: dict[str, dict[str, Any]],
    alias_m: dict[str, Any], router_m: dict[str, Any],
) -> list[dict[str, Any]]:
    counts = Counter()
    for scan in scans.values():
        counts["router_calls"] += len(scan["router_calls"])
        counts["app_calls"] += len(scan["app_calls"])
        counts["include_calls"] += len(scan["include_calls"])
        counts["route_decorator_calls"] += scan["detect_counts"].get("route_decorator_deps", 0)
        counts["router_deps"] += sum(len(r.get("deps", [])) for r in scan["router_calls"])
        counts["app_deps"] += sum(len(r.get("deps", [])) for r in scan["app_calls"])
        counts["include_deps"] += sum(len(r.get("deps", [])) for r in scan["include_calls"])
        counts["decorator_deps"] += sum(len(v) for v in scan["decorator_deps"].values())
    rows = []
    for src, call_k, dep_k, call_note in [
        ("APIRouter(dependencies=...)", "router_calls", "router_deps", "APIRouter constructor calls scanned; dependency_sites counts dependency entries in dependencies=[...]."),
        ("include_router(..., dependencies=...)", "include_calls", "include_deps", "include_router calls scanned; dependency_sites counts dependency entries."),
        ("FastAPI(dependencies=...)", "app_calls", "app_deps", "FastAPI constructor calls scanned; dependency_sites counts dependency entries."),
        ("route decorator dependencies=[...]", "route_decorator_calls", "decorator_deps", "route decorator calls carrying dependencies; dependency_sites counts dependency entries."),
    ]:
        rows.append({
            "source": src,
            "calls_scanned": counts[call_k],
            "dependency_sites": counts[dep_k],
            "zero_share_before": alias_m["zero_share"],
            "zero_share_after": router_m["zero_share"],
            "async_sync_share_before": alias_m["async_sync_share"],
            "async_sync_share_after": router_m["async_sync_share"],
            "sync_edge_share_before": alias_m["sync_edge_share"],
            "sync_edge_share_after": router_m["sync_edge_share"],
            "note": call_note,
        })
    return rows


def repo_handler_stats(
    handlers: dict[str, list[dict[str, Any]]],
    edges: dict[str, list[dict[str, Any]]],
    scans: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, list[dict[str, Any]]]],
) -> dict[str, dict[str, Any]]:
    stats: dict[str, dict[str, Any]] = {}
    for stem, hs in handlers.items():
        total = len(hs)
        zero = sum(1 for h in hs if not h["deps"])
        async_hs = [h for h in hs if h["is_async"]]
        async_sync = sum(1 for h in async_hs if any(v is False for v in h["deps"].values()))
        es = edges.get(stem, [])
        sync_e = 0
        for e in es:
            c = classify_target(
                scans.get(stem, {}), by_name[stem], e["target"],
                e.get("source_file", ""), e.get("target_file", ""), exact_file_only=True)
            d = c.get("def") or {}
            if c.get("is_async") is False and d.get("kind") != "class":
                sync_e += 1
        stats[stem] = {
            "handlers": total,
            "zero_num": zero,
            "async_handlers": len(async_hs),
            "async_sync_num": async_sync,
            "edges": len(es),
            "sync_edges": sync_e,
        }
    return stats


def weighting_rows(
    stats: dict[str, dict[str, Any]],
    top10_removed: bool,
) -> list[dict[str, Any]]:
    stems = sorted(stats)
    if top10_removed:
        drop = set(sorted(stems, key=lambda s: (-stats[s]["handlers"], s))[:10])
        stems = [s for s in stems if s not in drop]
    rng = random.Random(SEED)

    def share_rows(share: str, den_key: str, num_key: str) -> dict[str, Any]:
        vals = [s for s in stems if stats[s][den_key] > 0]
        pool_num = sum(stats[s][num_key] for s in vals)
        pool_den = sum(stats[s][den_key] for s in vals)
        per = [stats[s][num_key] / stats[s][den_key] for s in vals]
        boots = []
        for _ in range(BOOTSTRAP_B):
            sample = [rng.choice(vals) for _ in range(len(vals))] if vals else []
            n = sum(stats[s][num_key] for s in sample)
            d = sum(stats[s][den_key] for s in sample)
            boots.append(n / d if d else 0.0)
        boots.sort()
        return {
            "share": share,
            "universe": "top10_removed" if top10_removed else "all",
            "repos": len(vals),
            "pooled_denominator": pool_den,
            "pooled_share": round(pool_num / pool_den, 6) if pool_den else 0.0,
            "repo_median": round(quantile(per, 0.5), 6),
            "repo_iqr": round(iqr(per), 6),
            "bootstrap_lo": round(boots[int(0.025 * BOOTSTRAP_B)], 6) if boots else 0.0,
            "bootstrap_hi": round(boots[int(0.975 * BOOTSTRAP_B) - 1], 6) if boots else 0.0,
        }

    return [
        share_rows("handlers_with_zero_collaborators", "handlers", "zero_num"),
        share_rows("async_handlers_with_sync_collaborator", "async_handlers", "async_sync_num"),
        share_rows("sync_dependency_edges", "edges", "sync_edges"),
    ]


def size_quartile(value: int, cuts: list[float]) -> int:
    for i, c in enumerate(cuts, start=1):
        if value <= c:
            return i
    return 4


def quartile_cuts(values: list[int]) -> list[float]:
    vs = sorted(values)
    if not vs:
        return [0.0, 0.0, 0.0]
    return [quantile([float(x) for x in vs], q) for q in (0.25, 0.5, 0.75)]


def manual_repo_flags(scan: dict[str, Any]) -> dict[str, Any]:
    return {
        "inline_sessions_clients": bool(scan["manual"]["inline_handlers"]),
        "module_singletons": bool(scan["manual"]["singletons"]),
        "app_state": bool(scan["manual"]["app_state"]),
    }


_COMMIT_YEAR_CACHE: dict[str, int | None] = {}


def repo_last_commit_year(stem: str) -> int | None:
    if stem in _COMMIT_YEAR_CACHE:
        return _COMMIT_YEAR_CACHE[stem]
    repo_dir = SOURCE_ROOT / stem
    year = None
    if repo_dir.exists():
        try:
            p = subprocess.run(
                ["git", "-C", str(repo_dir), "log", "-1", "--format=%cs"],
                capture_output=True, text=True, timeout=10,
            )
            if p.returncode == 0 and p.stdout.strip():
                year = int(p.stdout.strip()[:4])
        except (OSError, subprocess.SubprocessError, ValueError):
            year = None
    _COMMIT_YEAR_CACHE[stem] = year
    return year


def task4_summary_rows(
    groups: dict[str, list[str]],
    v4: dict[str, dict[str, Any]],
    scans: dict[str, dict[str, Any]],
    meta: dict[str, dict[str, Any]],
    label_map: dict[str, str],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for gname, stems in groups.items():
        hs, pf, stars, years = [], [], [], []
        tests = inline = singletons = appstate = 0
        missing_commit = 0
        for stem in stems:
            rep = v4.get(stem, {})
            hs.append(int(rep.get("aggregate", {}).get("route_handler_total", 0)))
            m = meta.get(stem, {})
            pf.append(int(m.get("prod_files") or rep.get("coverage", {}).get("files_production", 0)))
            stars.append(int(m.get("stars") or 0))
            y = repo_last_commit_year(stem)
            if y is None:
                missing_commit += 1
            else:
                years.append(y)
            files = rep.get("files", [])
            if any(f["is_test"] for f in files):
                tests += 1
            flags = manual_repo_flags(scans.get(stem, {"manual": {"inline_handlers": [], "singletons": [], "app_state": []}}))
            inline += int(flags["inline_sessions_clients"])
            singletons += int(flags["module_singletons"])
            appstate += int(flags["app_state"])
        n = len(stems)
        rows.append({
            "group": gname,
            "repos": n,
            "handler_median": quantile([float(x) for x in hs], 0.5),
            "handler_iqr": iqr([float(x) for x in hs]),
            "prod_files_median": quantile([float(x) for x in pf], 0.5),
            "prod_files_iqr": iqr([float(x) for x in pf]),
            "stars_median": quantile([float(x) for x in stars], 0.5),
            "stars_iqr": iqr([float(x) for x in stars]),
            "last_commit_year_median": quantile([float(x) for x in years], 0.5) if years else 0.0,
            "last_commit_year_source": "git log -1 --format=%cs in study_repos/corpus/<stem>",
            "last_commit_year_missing": missing_commit,
            "tests_present_pct": pct(tests, n),
            "inline_session_client_pct": pct(inline, n),
            "module_singleton_pct": pct(singletons, n),
            "app_state_pct": pct(appstate, n),
        })
    return rows


def task4_blind_sheet(
    pool: list[str],
    v4: dict[str, dict[str, Any]],
    scans: dict[str, dict[str, Any]],
    meta: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    cuts = quartile_cuts([int(meta.get(s, {}).get("prod_files") or 0) for s in pool])
    by_q: dict[int, list[str]] = defaultdict(list)
    for stem in pool:
        by_q[size_quartile(int(meta.get(stem, {}).get("prod_files") or 0), cuts)].append(stem)
    rng = random.Random(SEED)
    sample: list[tuple[int, str]] = []
    for q in sorted(by_q):
        picks = sorted(by_q[q])
        rng.shuffle(picks)
        for stem in picks[:10]:
            sample.append((q, stem))

    rows: list[dict[str, Any]] = []
    sid = 0
    for q, stem in sorted(sample, key=lambda x: (x[0], x[1])):
        evidence: list[dict[str, Any]] = []
        for fr in v4.get(stem, {}).get("files", []):
            for site in fr.get("manual_di_sites", []):
                evidence.append({
                    "file": fr["rel"], "line": int(site.get("line", 0)),
                    "source_line": str(site.get("detail", "")),
                    "signal": str(site.get("kind", "")),
                })
        evidence.extend(scans.get(stem, {}).get("manual", {}).get("evidence", []))
        seen = set()
        clean = []
        for e in sorted(evidence, key=lambda x: (x["file"], x["line"], x["signal"])):
            k = (e["file"], e["line"])
            if k in seen or not e.get("source_line"):
                continue
            seen.add(k)
            clean.append(e)
        if not clean:
            # Fallback: show a reviewable production line instead of an empty row.
            keywords = (
                "Depends(", "Security(", "APIRouter", "FastAPI(", "include_router",
                "app.state", "sessionmaker", "create_engine", "MongoClient", "Client(",
            )
            candidates = []
            for fr in v4.get(stem, {}).get("files", []):
                if fr["is_test"]:
                    continue
                p = SOURCE_ROOT / stem / fr["rel"]
                try:
                    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
                except OSError:
                    continue
                for i, line in enumerate(lines, start=1):
                    s = line.strip()
                    if s and any(k in s for k in keywords):
                        clean = [{"file": fr["rel"], "line": i, "source_line": s,
                                  "signal": "fallback_keyword"}]
                        break
                if clean:
                    break
                candidates.append((len(lines), fr["rel"], lines))
            if not clean:
                candidates.sort(reverse=True)
                for _, rel, lines in candidates:
                    for i, line in enumerate(lines, start=1):
                        if line.strip():
                            clean = [{"file": rel, "line": i, "source_line": line.strip(),
                                      "signal": "fallback_first_line"}]
                            break
                    if clean:
                        break
            if not clean:
                clean = [{"file": "(no source line found)", "line": 0,
                          "source_line": "NO_EVIDENCE_LINE", "signal": "none"}]
        for e in clean[:MAX_EVIDENCE_PER_REPO]:
            sid += 1
            rows.append({
                "sample_id": sid,
                "repo": stem,
                "size_quartile": q,
                "file": e["file"],
                "line": e["line"],
                "source_line": e["source_line"],
                "signal": e["signal"],
                "selection_seed": SEED,
                "label_hidden": "yes",
            })
    return rows


def cluster_duplicates(
    stems: list[str],
    scans: dict[str, dict[str, Any]],
    handlers: dict[str, list[dict[str, Any]]],
) -> tuple[dict[str, str], dict[str, Any]]:
    parent = {s: s for s in stems}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra == rb:
            return
        if ra < rb:
            parent[rb] = ra
        else:
            parent[ra] = rb

    file_sets = {s: set(scans.get(s, {}).get("file_hashes", {}).values()) for s in stems}
    sig_sets = {
        s: {
            (h["name"], h["is_async"], tuple(sorted(t for t in h["deps"] if t not in {"<empty>", "..."})))
            for h in handlers.get(s, [])
        }
        for s in stems
    }
    sig_to_stems: dict[frozenset[Any], list[str]] = defaultdict(list)
    for s in stems:
        if sig_sets[s]:
            sig_to_stems[frozenset(sig_sets[s])].append(s)
    for members in sig_to_stems.values():
        if len(members) > 1:
            for other in members[1:]:
                union(members[0], other)

    # candidate file-hash pairs: bucket by hash, only compare repos sharing a hash
    hash_to_repos: dict[str, list[str]] = defaultdict(list)
    for s in stems:
        for h in file_sets[s]:
            hash_to_repos[h].append(s)
    candidate_pairs: set[tuple[str, str]] = set()
    for members in hash_to_repos.values():
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                a, b = members[i], members[j]
                if a > b:
                    a, b = b, a
                candidate_pairs.add((a, b))

    jaccard_pairs = 0
    for a, b in candidate_pairs:
        if find(a) == find(b):
            continue
        sa, sb = file_sets[a], file_sets[b]
        if not sa or not sb:
            continue
        ratio = min(len(sa), len(sb)) / max(len(sa), len(sb))
        if ratio < 0.70:
            continue
        inter = len(sa & sb)
        if inter / max(1, len(sa | sb)) >= 0.70:
            union(a, b)
            jaccard_pairs += 1

    reps: dict[str, str] = {}
    clusters: dict[str, list[str]] = defaultdict(list)
    for s in stems:
        clusters[find(s)].append(s)
    for root, members in clusters.items():
        keep = sorted(members)[0]
        for s in members:
            reps[s] = keep
    return reps, {
        "clusters": len(clusters),
        "multi_repos": sum(len(m) for m in clusters.values() if len(m) > 1),
        "jaccard_pairs": jaccard_pairs,
        "signature_clusters": sum(1 for m in sig_to_stems.values() if len(m) > 1),
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0, help="smoke test: first N repos only")
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    run_date = datetime.now(timezone.utc).date().isoformat()
    commit = git_commit()

    v4_all = load_reports("v4", need_handlers=True)
    v5_all = load_reports("v5", need_handlers=False)
    labels = load_labels()
    meta = load_manifest_meta()

    stems = sorted(set(v4_all) & set(v5_all) & set(meta))
    if args.limit:
        stems = stems[: args.limit]
    v4 = {s: v4_all[s] for s in stems}
    v5 = {s: v5_all[s] for s in stems}

    tasks = []
    for stem in stems:
        prod = sorted({f["rel"] for f in v4[stem]["files"] if not f["is_test"]})
        prod_set = set(prod)
        # Scan production files plus only the non-production files referenced by
        # baseline edges. Parsing every test file is unnecessary and very slow.
        extra: set[str] = set()
        for e in v5.get(stem, {}).get("edges", []):
            for k in ("source_file", "target_file"):
                r = rel_from_abs(e.get(k, ""), stem)
                if r and r not in prod_set:
                    extra.add(r)
        tasks.append((stem, prod, sorted(extra)))
    workers = args.workers or min(8, os.cpu_count() or 1)
    with mp.Pool(processes=workers) as pool:
        scan_list = pool.map(scan_repo, tasks, chunksize=1)
    scans = {s["stem"]: s for s in scan_list}
    by_name = {stem: build_by_name(scans.get(stem, {})) for stem in stems}

    # Baseline regression gate (must pass before headline numbers are reported).
    gate = baseline_regression_gate(v4, v5, scans, by_name, full_corpus=not args.limit)
    write_json(out_dir / "baseline_regression.json", gate)
    print(json.dumps({"baseline_gate_ok": gate["ok"], "failed": gate["failed"]}, indent=2))
    if not gate["ok"]:
        print("BASELINE REGRESSION FAILED; no headline tables written.", file=sys.stderr)
        return 2

    base_handlers = load_handler_records(v4)
    alias_handlers = augment_handlers(base_handlers, scans, by_name, "alias")
    router_handlers = augment_handlers(base_handlers, scans, by_name, "router")

    base_edges = make_edges(v5, base_handlers, scans, by_name, "baseline")
    alias_edges = make_edges(v5, alias_handlers, scans, by_name, "alias")
    router_edges = make_edges(v5, router_handlers, scans, by_name, "router")

    # Baseline is recomputed from raw v0.4 handlers + v0.5 edges (no archived overwrite).
    base_m = metric_bundle(base_handlers, base_edges, scans, by_name)
    alias_m = metric_bundle(alias_handlers, alias_edges, scans, by_name)
    router_m = metric_bundle(router_handlers, router_edges, scans, by_name)
    base_x = exposure_bundle(base_handlers, base_edges, scans, by_name)
    alias_x = exposure_bundle(alias_handlers, alias_edges, scans, by_name)
    router_x = exposure_bundle(router_handlers, router_edges, scans, by_name, collect_hits=True)
    router_adj = build_edge_adjacency(router_edges, scans, by_name)
    unresolved_x = strict_unresolved_bundle(router_handlers, router_edges, scans, by_name)

    # The reported baseline must equal the archived baseline the gate checked.
    headline_checks = [
        ("baseline_handlers", base_m["handlers"], gate["handlers"]["handlers"]),
        ("baseline_collaborators", base_m["collaborators"], gate["handlers"]["collaborators"]),
        ("baseline_zero_share", round(base_m["zero_share"], 4), round(gate["handlers"]["zero_share"], 4)),
        ("baseline_sync_edges", base_m["sync_edges"], gate["strict_edges"]["sync_edges"]),
        ("baseline_sync_edge_share", round(base_m["sync_edge_share"], 4), round(gate["strict_edges"]["sync_edge_share"], 4)),
        ("baseline_edges", base_m["edges"], gate["strict_edges"]["edges"]),
    ]
    headline_failed = [{"check": n, "actual": a, "expected": e} for n, a, e in headline_checks if a != e]
    write_json(out_dir / "baseline_regression_headline.json", {
        "ok": not headline_failed,
        "checks": [{"check": n, "actual": a, "expected": e, "ok": a == e} for n, a, e in headline_checks],
        "failed": headline_failed,
    })
    if headline_failed:
        print(json.dumps({"headline_baseline_ok": False, "failed": headline_failed}, indent=2), file=sys.stderr)
        print("HEADLINE BASELINE MISMATCH; no headline tables written.", file=sys.stderr)
        return 2

    # ---- task 1
    alias_name_defs: Counter[str] = Counter()
    alias_name_uses: Counter[str] = Counter()
    alias_handler_affected: dict[str, set[str]] = defaultdict(set)
    for stem, scan in scans.items():
        for name, n in scan.get("alias_name_defs", {}).items():
            alias_name_defs[name] += int(n)
        for name, n in scan.get("alias_use_names", {}).items():
            alias_name_uses[name] += int(n)
        for name, keys in scan.get("alias_handler_names", {}).items():
            for k in keys:
                alias_handler_affected[name].add(f"{stem}:{k}")
    top_alias_rows = []
    for name, uses in alias_name_uses.most_common(10):
        top_alias_rows.append({
            "alias_name": name,
            "definitions": alias_name_defs.get(name, 0),
            "uses": uses,
            "handlers_affected": len(alias_handler_affected.get(name, set())),
        })
    write_csv(out_dir / "task1_aliases.csv", task1_alias_table(
        alias_handlers, scans, base_m, alias_m, alias_name_defs, alias_name_uses, top_alias_rows))

    # alias share / top names summary
    alias_kinds = {"type_alias", "aliased_depends", "aliased_security", "aliased_annotated", "noarg_depends"}
    per_kind: dict[str, set[str]] = defaultdict(set)
    handler_kind_sets: dict[str, set[str]] = {}
    alias_union: set[str] = set()
    total_handlers = sum(len(v) for v in alias_handlers.values())
    for stem, hs in alias_handlers.items():
        scan = scans.get(stem, {})
        for h in hs:
            hk = f"{stem}:{h['key']}"
            kinds = {
                a.get("kind") for a in scan.get("handler_aug", {}).get(h["key"], [])
                if a.get("kind") in alias_kinds
            }
            if kinds:
                handler_kind_sets[hk] = kinds
                alias_union.add(hk)
            for k in kinds:
                per_kind[k].add(hk)
    handlers_with_alias_dep = len(alias_union)
    type_alias_only = sum(1 for ks in handler_kind_sets.values() if ks == {"type_alias"})
    other_alias_only = sum(1 for ks in handler_kind_sets.values() if "type_alias" not in ks)
    type_alias_with_other = sum(1 for ks in handler_kind_sets.values() if "type_alias" in ks and len(ks) > 1)
    breakdown_rows = []
    for k in sorted(alias_kinds):
        breakdown_rows.append({
            "group": k,
            "handlers": len(per_kind.get(k, set())),
            "definition": "Handlers with at least one dependency added by this construct.",
        })
    breakdown_rows += [
        {"group": "type_alias_only", "handlers": type_alias_only,
         "definition": "Handlers whose only alias-declared dependency comes from a type alias."},
        {"group": "type_alias_with_other", "handlers": type_alias_with_other,
         "definition": "Handlers with a type alias plus at least one other alias construct."},
        {"group": "other_alias_only", "handlers": other_alias_only,
         "definition": "Handlers with an alias-declared dependency but no type-alias dependency."},
        {"group": "any_alias_declared", "handlers": len(alias_union),
         "definition": "Union of all true alias/type-alias/no-arg constructs."},
        {"group": "legacy_summary_including_direct_annotated_security",
         "handlers": sum(1 for stem, hs in alias_handlers.items() for h in hs if any(
             a.get("kind") in {"type_alias", "annotated_alias", "security_signature", "noarg_depends"}
             for a in scans.get(stem, {}).get("handler_aug", {}).get(h["key"], []))),
         "definition": "Old summary definition; also counted direct Annotated and Security handlers, not only aliases."},
    ]
    write_csv(out_dir / "task1_alias_handler_breakdown.csv", breakdown_rows)
    bd = {r["group"]: r["handlers"] for r in breakdown_rows}
    type_n = bd.get("type_alias", 0)
    other_n = bd.get("other_alias_only", 0)
    any_n = bd.get("any_alias_declared", 0)
    legacy_n = bd.get("legacy_summary_including_direct_annotated_security", 0)
    direct_only_n = legacy_n - any_n
    alias_recon = [
        "# Task 1 - alias-declared handler reconciliation",
        "",
        f"- Handlers with a type-alias dependency: **{type_n:,}**.",
        f"- Handlers whose only alias-declared dependency is another alias construct: **{other_n:,}**.",
        f"- True alias-declared union (type alias or other alias construct): **{any_n:,}**.",
        f"- Old summary also counted direct `Annotated[...]`/`Security(...)` handlers with no alias construct: **{direct_only_n:,}**.",
        f"- Old summary total: **{legacy_n:,}** = {type_n:,} + {other_n:,} + {direct_only_n:,}.",
        "",
        "So 11,226 is the type-alias subset, not the whole alias-declared set. The corrected alias-declared count is "
        f"{any_n:,}; the old 11,635 figure mixed in direct Annotated/Security handlers.",
    ]
    (out_dir / "task1_alias_reconciliation.md").write_text("\n".join(alias_recon) + "\n", encoding="utf-8")
    total_sites = 0
    alias_sites = 0
    for stem, hs in base_handlers.items():
        for h in hs:
            base_targets = {t for t in h["deps"] if t not in {"<empty>", "..."}}
            total_sites += len(base_targets)
    for stem, hs in alias_handlers.items():
        base_map = {h["key"]: h for h in base_handlers.get(stem, [])}
        for h in hs:
            base_targets = {t for t in base_map.get(h["key"], {}).get("deps", {}) if t not in {"<empty>", "..."}}
            now_targets = {t for t in h["deps"] if t not in {"<empty>", "..."}}
            alias_sites += len(now_targets - base_targets)
    write_csv(out_dir / "task1_alias_summary.csv", [{
        "total_handlers": total_handlers,
        "handlers_with_alias_declared_dependency": handlers_with_alias_dep,
        "handlers_share_pct": pct(handlers_with_alias_dep, total_handlers),
        "baseline_dependency_sites": total_sites,
        "alias_added_dependency_sites": alias_sites,
        "dependency_sites_share_pct": pct(alias_sites, total_sites + alias_sites),
        "note": "Alias-declared means type alias, aliased import of Annotated, aliased Security signature, or no-arg Depends expanded to an annotation target. An alias-added site is a distinct (handler, dependency target) pair present after alias expansion but absent from that handler's baseline dependency list; each target is counted once per handler. baseline_dependency_sites excludes <empty> placeholders.",
    }])
    write_csv(out_dir / "task1_top_alias_names.csv", top_alias_rows or [{"alias_name":"","definitions":"","uses":0,"handlers_affected":0}])

    # Task 1 blind check: 20 random handlers with source line next to extracted collaborator list
    rng_t1 = random.Random(SEED)
    all_h = []
    for stem, hs in base_handlers.items():
        for h in hs:
            all_h.append((stem, h))
    all_h = sorted(all_h, key=lambda x: (x[0], x[1]["file"], x[1]["line"], x[1]["name"]))
    rng_t1.shuffle(all_h)
    t1_rows = []
    for i, (stem, h) in enumerate(all_h[:20], start=1):
        src_path = SOURCE_ROOT / stem / h["file"]
        src_line = ""
        try:
            lines = src_path.read_text(encoding="utf-8", errors="replace").splitlines()
            if 1 <= h["line"] <= len(lines):
                src_line = lines[h["line"] - 1].strip()
        except OSError:
            src_line = ""
        t1_rows.append({
            "sample_id": i,
            "repo": stem,
            "file": h["file"],
            "line": h["line"],
            "handler": h["name"],
            "source_line": src_line,
            "extracted_collaborators": json.dumps(sorted([k for k in h["deps"].keys() if k not in {"<empty>", "..."}]), ensure_ascii=False),
            "selection_seed": SEED,
            "label_hidden": "yes",
        })
    write_csv(out_dir / "task1_blind_20_handlers.csv", t1_rows)

    # ---- task 2
    write_csv(out_dir / "task2_router_app.csv", task2_router_table(scans, alias_m, router_m))

    # ---- task 3
    final_stats = repo_handler_stats(router_handlers, router_edges, scans, by_name)
    weighting = weighting_rows(final_stats, False) + weighting_rows(final_stats, True)
    write_csv(out_dir / "task3_weighting.csv", weighting)

    # ---- task 4
    no_native = [s for s in stems if labels.get(s) in {"S1", "S3"}]
    native = [s for s in stems if labels.get(s) == "S2"]
    task4_rows = task4_summary_rows(
        {"no_fastapi_native_di_S1_S3": no_native, "fastapi_native_di_S2": native},
        v4, scans, meta, labels)
    write_csv(out_dir / "task4_804_vs_1368.csv", task4_rows)
    blind4 = task4_blind_sheet(no_native, v4, scans, meta)
    write_csv(out_dir / "task4_blind_40.csv", blind4)

    sig_counts = Counter()
    for r in blind4:
        sig_counts[r["signal"]] += 1
    report4 = [
        "# Task 4 - no-native vs FastAPI-native DI",
        "",
        "Groups follow the v0.5 labels: `S1`+`S3` (no native DI) vs `S2` (native DI).",
        "",
        "| group | repos | handlers median [IQR] | prod files median [IQR] | stars median [IQR] | last commit year | tests present | inline session/client | module singleton | app.state |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in task4_rows:
        report4.append(
            f"| {r['group']} | {r['repos']} | {r['handler_median']:.1f} [{r['handler_iqr']:.1f}] | "
            f"{r['prod_files_median']:.1f} [{r['prod_files_iqr']:.1f}] | {r['stars_median']:.1f} [{r['stars_iqr']:.1f}] | "
            f"{r['last_commit_year_median']:.0f} | {r['tests_present_pct']:.2f}% | {r['inline_session_client_pct']:.2f}% | "
            f"{r['module_singleton_pct']:.2f}% | {r['app_state_pct']:.2f}% |"
        )
    report4 += [
        "",
        "Commit year is the last commit date from `git log -1 --format=%cs` in the pinned clone, not `manifest.pushed_at`.",
        "",
        "## 40-repo blind sheet",
        "",
        f"- Rows: {len(blind4)} evidence lines across {len({r['repo'] for r in blind4})} repositories.",
        "- Selection: 10 repositories from each production-file quartile of the no-native group (S1+S3), seed 42.",
        "- Each row has one source line, its file/line, and a signal tag; no group label or expected answer is shown.",
        "- Signals: " + ", ".join(f"`{k}` {v}" for k, v in sorted(sig_counts.items())) + ".",
        "",
        "The sheet is `task4_blind_40.csv`; it is for hand review of whether the S1/S3 split is visible in source.",
    ]
    (out_dir / "task4_report.md").write_text("\n".join(report4) + "\n", encoding="utf-8")

    # ---- task 5
    pf_values = [int(meta.get(s, {}).get("prod_files") or 0) for s in stems]
    cuts = quartile_cuts(pf_values)
    q_rows: list[dict[str, Any]] = []
    for q in (1, 2, 3, 4):
        qs = [s for s in stems if size_quartile(int(meta.get(s, {}).get("prod_files") or 0), cuts) == q]
        hs = {s: router_handlers[s] for s in qs}
        es = {s: router_edges[s] for s in qs}
        sc = {s: scans[s] for s in qs}
        bn = {s: by_name[s] for s in qs}
        m = metric_bundle(hs, es, sc, bn)
        q_rows.append({
            "size_quartile": q,
            "repos": len(qs),
            "prod_files_cut": cuts[q - 1] if q - 1 < len(cuts) else 0.0,
            "handlers": m["handlers"],
            "zero_collaborator_share": m["zero_share"],
            "async_handler_sync_share": m["async_sync_share"],
            "sync_edge_share": m["sync_edge_share"],
            "get_db_edges": m["get_db_edges"],
        })
    write_csv(out_dir / "task5_strata.csv", q_rows)

    reps, cluster_info = cluster_duplicates(stems, scans, router_handlers)
    kept = sorted(set(reps[s] for s in stems if s in reps)) if reps else stems
    kept_handlers = {s: router_handlers[s] for s in kept}
    kept_edges = {s: router_edges[s] for s in kept}
    kept_scans = {s: scans[s] for s in kept}
    kept_bn = {s: by_name[s] for s in kept}
    dedup_m = metric_bundle(kept_handlers, kept_edges, kept_scans, kept_bn)
    write_csv(out_dir / "task5_duplicates.csv", [
        {
            "stage": "before_dedup", "repos": len(stems), "handlers": router_m["handlers"],
            "zero_collaborator_share": router_m["zero_share"],
            "async_handler_sync_share": router_m["async_sync_share"],
            "sync_edge_share": router_m["sync_edge_share"],
            "get_db_edges": router_m["get_db_edges"], "get_db_repos": router_m["get_db_repos"],
            **cluster_info,
        },
        {
            "stage": "after_dedup", "repos": len(kept), "handlers": dedup_m["handlers"],
            "zero_collaborator_share": dedup_m["zero_share"],
            "async_handler_sync_share": dedup_m["async_sync_share"],
            "sync_edge_share": dedup_m["sync_edge_share"],
            "get_db_edges": dedup_m["get_db_edges"], "get_db_repos": dedup_m["get_db_repos"],
            **cluster_info,
        },
    ])

    # ---- task 6
    def edge_outcome(c: dict[str, Any]) -> str:
        if not c.get("resolved"):
            return "unresolved"
        d = c.get("def") or {}
        if d.get("kind") == "class":
            return "class"
        if c.get("is_async") is True:
            return "async"
        if c.get("is_async") is False:
            return "sync"
        return "unresolved"

    res_rows: list[dict[str, Any]] = []
    disagreements: list[dict[str, Any]] = []
    agreements: list[dict[str, Any]] = []
    for mode in ("lenient", "strict"):
        for origin in ("baseline", "expansion"):
            counts = Counter()
            for stem, es in router_edges.items():
                scan = scans[stem]
                for e in es:
                    if e.get("origin", "baseline") != origin:
                        continue
                    if mode == "strict":
                        c = classify_target(scan, by_name[stem], e.get("target", ""),
                                            e.get("source_file", ""), e.get("target_file", ""),
                                            exact_file_only=True)
                    else:
                        c = classify_target(scan, by_name[stem], e.get("target", ""),
                                            e.get("source_file", ""), e.get("target_file", ""),
                                            exact_file_only=False)
                    counts[edge_outcome(c)] += 1
            total = sum(counts.values())
            for outcome in ("sync", "async", "class", "unresolved"):
                res_rows.append({
                    "edge_origin": origin,
                    "resolution_mode": mode,
                    "outcome": outcome,
                    "count": counts.get(outcome, 0),
                    "total": total,
                    "share_pct": pct(counts.get(outcome, 0), total),
                })

    # baseline disagreements/agreements between lenient and strict on sync/async outcome
    for stem, es in router_edges.items():
        scan = scans[stem]
        for e in es:
            if e.get("origin", "baseline") != "baseline":
                continue
            # lenient = first-choice name fallback; strict = exact target_file only.
            lc = classify_target(scan, by_name[stem], e.get("target", ""),
                                 e.get("source_file", ""), e.get("target_file", ""),
                                 exact_file_only=False)
            sc = classify_target(scan, by_name[stem], e.get("target", ""),
                                 e.get("source_file", ""), e.get("target_file", ""),
                                 exact_file_only=True)
            lo = edge_outcome(lc)
            so = edge_outcome(sc)
            row = {
                "repo": stem,
                "source": e.get("source", ""),
                "target": e.get("target", ""),
                "source_file": e.get("source_file", ""),
                "target_file": e.get("target_file", ""),
                "lenient_outcome": lo,
                "strict_outcome": so,
                "lenient_reason": lc.get("reason", ""),
                "strict_reason": sc.get("reason", ""),
                "lenient_resolved_file": (lc.get("def") or {}).get("file", ""),
                "lenient_resolved_line": (lc.get("def") or {}).get("line", ""),
                "strict_resolved_file": (sc.get("def") or {}).get("file", ""),
                "strict_resolved_line": (sc.get("def") or {}).get("line", ""),
            }
            if lo in {"sync", "async"} and so in {"sync", "async"} and lo != so:
                disagreements.append(row)
            elif lo in {"sync", "async"} and so in {"sync", "async"} and lo == so:
                agreements.append(row)
    write_csv(out_dir / "task6_resolution.csv", res_rows)
    write_csv(out_dir / "task6_baseline_disagreements.csv", sorted(disagreements, key=lambda r: (r["repo"], r["source_file"], str(r["source"]), str(r["target"]))))

    rng = random.Random(SEED)
    dis_pick = sorted(disagreements, key=lambda r: (r["repo"], r["source_file"], str(r["source"]), str(r["target"])))
    agr_pick = sorted(agreements, key=lambda r: (r["repo"], r["source_file"], str(r["source"]), str(r["target"])))
    rng.shuffle(dis_pick)
    rng.shuffle(agr_pick)
    picked = dis_pick[:50] + agr_pick[:50]
    # If not enough disagreements, fill from agreements but record.
    if len(dis_pick) < 50:
        picked = dis_pick + agr_pick[: (100 - len(dis_pick))]
    sample_rows = []
    for i, e in enumerate(picked, start=1):
        row = dict(e)
        row["sample_id"] = i
        row["selection_seed"] = SEED
        row["label_hidden"] = "yes"
        row["sample_group"] = "disagreement" if i <= min(50, len(dis_pick)) else "agreement"
        sample_rows.append(row)
    # Blind: sort by sample_id only (randomized already) and do not expose outcomes in file name context beyond columns needed? keep blind by removing outcomes? user says blind.
    blind_rows = []
    for r in sample_rows:
        blind_rows.append({
            "sample_id": r["sample_id"],
            "repo": r["repo"],
            "source": r["source"],
            "target": r["target"],
            "source_file": r["source_file"],
            "target_file": r["target_file"],
            "selection_seed": SEED,
            "label_hidden": "yes",
        })
    write_csv(out_dir / "task6_edge_check_100.csv", blind_rows)
    write_json(out_dir / "task6_edge_check_key.json", sample_rows)

    # ---- task 7
    reconcile_rows = [
        {
            "count": 90863,
            "value": sum(len(r["edges"]) for r in v5_all.values()),
            "definition": "Sum of dependency_graph.edges in the v0.5 extraction; resolved dependency edges after the Annotated de-duplication, and the denominator of the 61.2% edge-level sync share.",
            "source": "corpus/reports_v0.5/*.json",
        },
        {
            "count": 90910,
            "value": sum(len(r["edges"]) for r in v4_all.values()),
            "definition": "Sum of dependency_graph.edges in the v0.4 extraction; the older graph retained only because it is the latest extraction with handler-level fields.",
            "source": "corpus/reports_v0.4/*.json",
        },
        {
            "count": 76622,
            "value": sum(int(r["aggregate"].get("route_collaborator_total", 0)) for r in v4_all.values()),
            "definition": "Sum of aggregate.route_collaborator_total in v0.4; signature Depends collaborators on production route handlers, excluding Security, Annotated, and unresolved no-argument targets.",
            "source": "corpus/reports_v0.4/*.json",
        },
    ]
    write_csv(out_dir / "task7_reconcile.csv", reconcile_rows)

    # ---- baseline reconciliation: archived v0.4 figures vs direct/lenient/transitive
    prod_total = prod_zero = test_total = test_zero = 0
    for rep in v4.values():
        for fr in rep["files"]:
            for h in fr["route_handlers"]:
                if fr["is_test"]:
                    test_total += 1
                    if not h.get("dependency_names"):
                        test_zero += 1
                else:
                    prod_total += 1
                    if not h.get("dependency_names"):
                        prod_zero += 1
    production_async = base_m["async_handlers"]
    reconciliation = [
        {
            "metric": "zero_collaborators_production",
            "value_pct": pct(prod_zero, prod_total),
            "numerator": prod_zero,
            "denominator": prod_total,
            "archived_claim": "",
            "status": "baseline",
            "explanation": "Production route handlers only; <empty> placeholders still count as a dependency_names entry.",
        },
        {
            "metric": "zero_collaborators_test_inclusive",
            "value_pct": pct(prod_zero + test_zero, prod_total + test_total),
            "numerator": prod_zero + test_zero,
            "denominator": prod_total + test_total,
            "archived_claim": "59.7",
            "status": "reproduced",
            "explanation": "Adding test route handlers gives the archived 59.7% figure. Production-only is the script baseline.",
        },
        {
            "metric": "async_handlers_direct_strict_sync_pct",
            "value_pct": round(base_m["async_sync_share"], 4),
            "numerator": base_m["async_sync"],
            "denominator": production_async,
            "archived_claim": "",
            "status": "direct-only",
            "explanation": "collaborator_is_async is False on the handler record, with target_file resolution for expansion.",
        },
        {
            "metric": "async_handlers_direct_lenient_name_sync_pct",
            "value_pct": round(base_x["lenient_sync_async_share"], 4),
            "numerator": base_x["lenient_sync_async"],
            "denominator": production_async,
            "archived_claim": "16.0",
            "status": "reproduced",
            "explanation": "Any repo definition with the dependency name is a sync function. This is direct name-based resolution, not transitive closure.",
        },
        {
            "metric": "all_handlers_direct_lenient_name_sync_pct",
            "value_pct": round(base_x["lenient_sync_all_share"], 4),
            "numerator": base_x["lenient_sync_all"],
            "denominator": base_m["handlers"],
            "archived_claim": "24.3",
            "status": "reproduced_old_handoff",
            "explanation": "All handlers with a lenient sync dependency; this is the old 24.3% figure, not the 9.9% figure.",
        },
        {
            "metric": "async_lenient_numerator_over_all_handlers_pct",
            "value_pct": round(base_x["lenient_sync_async_over_all_share"], 4),
            "numerator": base_x["lenient_sync_async"],
            "denominator": base_m["handlers"],
            "archived_claim": "9.9",
            "status": "close",
            "explanation": "The archived 9.9% is the async lenient numerator divided by all handlers, not the all-handler exposure share. It is 10.06% here.",
        },
        {
            "metric": "async_handlers_transitive_sync_chain_pct",
            "value_pct": round(base_x["transitive_sync_async_share"], 4),
            "numerator": base_x["transitive_sync_async"],
            "denominator": production_async,
            "archived_claim": "",
            "status": "transitive",
            "explanation": "Sync function reachable through the dependency graph, depth <= 12. This is not the archived 16.0% definition.",
        },
        {
            "metric": "all_handlers_transitive_sync_chain_pct",
            "value_pct": round(base_x["transitive_sync_all_share"], 4),
            "numerator": base_x["transitive_sync_all"],
            "denominator": base_m["handlers"],
            "archived_claim": "",
            "status": "transitive",
            "explanation": "Sync function reachable through the dependency graph, depth <= 12.",
        },
    ]
    write_csv(out_dir / "baseline_reconciliation.csv", reconciliation)

    dedup_x = exposure_bundle(kept_handlers, kept_edges, kept_scans, kept_bn)

    # ---- expanded exposure side by side
    exposure_rows = []
    for resolution, async_key, all_key in [
        ("direct lenient", "lenient_sync_async", "lenient_sync_all"),
        ("direct strict", "direct_sync_async", "direct_sync_all"),
        ("transitive strict", "transitive_sync_async", "transitive_sync_all"),
    ]:
        exposure_rows.append({
            "resolution": resolution,
            "denominator": "async handlers",
            "numerator": router_x[async_key],
            "denominator_count": router_m["async_handlers"],
            "share_pct": pct(router_x[async_key], router_m["async_handlers"]),
        })
        exposure_rows.append({
            "resolution": resolution,
            "denominator": "all handlers",
            "numerator": router_x[all_key],
            "denominator_count": router_m["handlers"],
            "share_pct": pct(router_x[all_key], router_m["handlers"]),
        })
    write_csv(out_dir / "exposure_expanded.csv", exposure_rows)

    # ---- direct-strict unresolved targets among async handlers
    write_csv(out_dir / "strict_unresolved.csv", [{
        **unresolved_x,
        "note": ("A target is unresolved when the handler record or expansion has no sync/async "
                 "resolution for it. The lenient figure can turn those into sync by name lookup."),
    }])

    # ---- blind 30-handler transitive chain sheet (20 flagged + 10 unflagged)
    flagged: list[tuple[str, dict[str, Any]]] = []
    unflagged: list[tuple[str, dict[str, Any]]] = []
    for stem, hs in router_handlers.items():
        for h in hs:
            if not h["is_async"]:
                continue
            if not any(t not in {"<empty>", "..."} for t in h["deps"]):
                continue
            hit = router_x["closure_hits"].get((stem, h["key"]), False)
            (flagged if hit else unflagged).append((stem, h))
    flagged.sort(key=lambda x: (x[0], x[1]["file"], x[1]["line"], x[1]["name"]))
    unflagged.sort(key=lambda x: (x[0], x[1]["file"], x[1]["line"], x[1]["name"]))
    rng_t = random.Random(SEED)
    rng_t.shuffle(flagged)
    rng_t.shuffle(unflagged)
    picked_t = flagged[:20] + unflagged[:10]
    if len(picked_t) < 30:
        picked_t += unflagged[10:30 - len(picked_t)]
    blind_rows = []
    key_rows = []
    for i, (stem, h) in enumerate(picked_t, start=1):
        trace = trace_chain(stem, h, router_adj)
        if not trace["nodes"]:
            direct = [t for t in h["deps"] if t not in {"<empty>", "..."}]
            fallback_nodes = []
            for name in direct[:6]:
                choices = by_name.get(stem, {}).get(name, [])
                if not choices:
                    continue
                c = choices[0]
                lines = source_lines(stem, c["file"]) if c.get("file") else []
                src = lines[c["line"] - 1].strip() if 0 < c["line"] <= len(lines) else ""
                fallback_nodes.append({
                    "name": name, "file": c.get("file", ""), "line": c.get("line", 0),
                    "target": name, "target_file": c.get("file", ""),
                    "kind": c.get("kind"), "is_async": c.get("is_async"),
                    "source_line": src,
                })
            trace = {**trace, "nodes": fallback_nodes}
        lines = source_lines(stem, h["file"])
        snippet = " | ".join(
            line.strip() for line in lines[h["line"] - 1:h["line"] + 10] if line.strip()
        )[:1200]
        blind_nodes = [
            {k: n.get(k, "") for k in ("name", "file", "line", "source_line")}
            for n in trace["nodes"]
        ]
        blind_rows.append({
            "sample_id": i,
            "repo": stem,
            "file": h["file"],
            "line": h["line"],
            "handler": h["name"],
            "handler_source": snippet,
            "direct_dependencies": json.dumps(sorted(t for t in h["deps"] if t not in {"<empty>", "..."})),
            "chain": trace["chain"].replace(" (no sync target within depth 12)", ""),
            "chain_nodes": json.dumps(blind_nodes, ensure_ascii=False),
            "selection_seed": SEED,
            "label_hidden": "yes",
        })
        key_rows.append({
            "sample_id": i,
            "repo": stem,
            "file": h["file"],
            "line": h["line"],
            "handler": h["name"],
            "transitive_strict_flagged": trace["hit"],
            "chain": trace["chain"],
            "chain_nodes": trace["nodes"],
        })
    write_csv(out_dir / "transitive_blind_30.csv", blind_rows)
    write_json(out_dir / "transitive_blind_30_key.json", key_rows)

    headline_defs = {
        "handlers": "Count of production route handlers in the v0.4 extraction.",
        "route_collaborator_total": "Count of direct dependency entries recorded on production route handlers.",
        "handlers_with_zero_collaborators_pct": "Share of production handlers whose dependency list has no entries.",
        "async_handlers_with_direct_sync_collaborator_pct": "Share of async handlers with at least one direct dependency flagged sync.",
        "sync_dependency_edges_pct": "Share of dependency-graph edges whose target resolves to a synchronous function.",
        "graph_edges": "Count of dependency-graph edges after the current expansion.",
        "get_db_edges": "Count of graph edges whose target is named get_db.",
        "handlers_with_direct_sync_collaborator_pct": "Share of all handlers with at least one direct dependency flagged sync.",
        "handlers_with_lenient_name_sync_collaborator_pct": "Share of all handlers with at least one dependency name that has a sync definition anywhere in the repo.",
        "handlers_with_transitive_sync_chain_pct": "Share of all handlers with at least one sync function reachable through the dependency graph, depth at most 12.",
        "async_handlers_with_lenient_name_sync_collaborator_pct": "Share of async handlers with at least one dependency name that has a sync definition anywhere in the repo.",
        "async_lenient_sync_numerator_over_all_handlers_pct": "Async handlers with a lenient sync dependency divided by all handlers, the archived 9.9% denominator.",
        "async_handlers_with_transitive_sync_chain_pct": "Share of async handlers with at least one sync function reachable through the dependency graph, depth at most 12.",
    }
    headline_rows = []
    for name, key, better_high in [
        ("handlers", "handlers", True),
        ("route_collaborator_total", "collaborators", True),
        ("handlers_with_zero_collaborators_pct", "zero_share", False),
        ("async_handlers_with_direct_sync_collaborator_pct", "async_sync_share", False),
        ("sync_dependency_edges_pct", "sync_edge_share", False),
        ("graph_edges", "edges", True),
        ("get_db_edges", "get_db_edges", True),
    ]:
        headline_rows.append({
            "headline": name,
            "baseline": base_m.get(key, ""),
            "after_aliases": alias_m.get(key, ""),
            "after_router_app": router_m.get(key, ""),
            "after_dedup": dedup_m.get(key, ""),
            "preferred_direction": "higher" if better_high else "lower",
            "definition": headline_defs.get(name, ""),
        })
    for name, key in [
        ("handlers_with_direct_sync_collaborator_pct", "direct_sync_all_share"),
        ("handlers_with_lenient_name_sync_collaborator_pct", "lenient_sync_all_share"),
        ("handlers_with_transitive_sync_chain_pct", "transitive_sync_all_share"),
        ("async_handlers_with_lenient_name_sync_collaborator_pct", "lenient_sync_async_share"),
        ("async_lenient_sync_numerator_over_all_handlers_pct", "lenient_sync_async_over_all_share"),
        ("async_handlers_with_transitive_sync_chain_pct", "transitive_sync_async_share"),
    ]:
        headline_rows.append({
            "headline": name,
            "baseline": base_x.get(key, ""),
            "after_aliases": alias_x.get(key, ""),
            "after_router_app": router_x.get(key, ""),
            "after_dedup": dedup_x.get(key, ""),
            "preferred_direction": "lower",
            "definition": headline_defs.get(name, ""),
        })
    write_csv(out_dir / "headline_before_after.csv", headline_rows)

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "run_date": run_date,
        "commit": commit,
        "seed": SEED,
        "bootstrap_resamples": BOOTSTRAP_B,
        "repos_in_final_run": len(stems),
        "baseline_gate": {
            "ok": gate["ok"],
            "checks": gate["checks"],
        },
        "inputs": {
            "graph_and_labels": "corpus/reports_v0.5 + analysis/out/corpus_labels_v0.5.csv",
            "handler_fields": "corpus/reports_v0.4",
            "source": "study_repos/corpus (pinned commit per report)",
            "covariates": "corpus/manifest.json",
        },
        "counts": {
            "v5_edges": sum(len(r["edges"]) for r in v5.values()),
            "v4_edges": sum(len(r["edges"]) for r in v4.values()),
            "v4_route_collaborators": sum(int(r["aggregate"].get("route_collaborator_total", 0)) for r in v4.values()),
            "task6_baseline_disagreements": len(disagreements),
            "task6_requested_disagreements": 50,
            "task6_sheet_disagreements": len(dis_pick[:50]),
            "task6_sheet_agreements": max(0, len(picked) - len(dis_pick[:50])),
        },
        "outputs": sorted(p.name for p in out_dir.glob("*.csv")) + sorted(p.name for p in out_dir.glob("*.json")),
    }
    write_json(out_dir / "run_manifest.json", manifest)

    readme = [
        "# RQ1 confound pass",
        "",
        f"One final run: schema `{SCHEMA_VERSION}`, date `{run_date}`, commit `{commit}`.",
        "",
        "## Baseline regression gate",
        "",
        "The run aborts before writing headline tables if baseline invariants fail.",
        "See `baseline_regression.json` for all checks and causes.",
        "",
        "| File | Task |",
        "|---|---|",
        "| `baseline_regression.json` | Regression gate: lenient/strict >=99% baseline resolution and archived baseline checks |",
        "| `baseline_reconciliation.csv` | Archived 59.7/9.9/16.0 reconciliation vs production, direct, lenient-name, and transitive measures |",
        "| `exposure_expanded.csv` | Direct lenient, direct strict, and transitive strict exposure after alias and router/app expansion, with counts |",
        "| `strict_unresolved.csv` | Unresolved direct-strict targets among async handlers and how much of the lenient gap they explain |",
        "| `transitive_blind_30.csv` | Blind 20 transitive-flagged + 10 not-flagged async handlers, seed 42, with source lines and chains |",
        "| `transitive_blind_30_key.json` | Unblinded key for the 30-handler chain sheet |",
        "| `task1_aliases.csv` | 1. aliases and no-argument Depends (separate alias-defined Annotated vs aliased imports) |",
        "| `task1_alias_summary.csv` | 1. share of handlers and dependency sites with alias-declared dependencies |",
        "| `task1_alias_handler_breakdown.csv` | 1. handler counts by alias construct; reconciles type-alias-only vs all alias-declared |",
        "| `task1_alias_reconciliation.md` | 1. arithmetic for 11,226 vs 11,635 alias-declared handlers |",
        "| `task1_top_alias_names.csv` | 1. top alias names by handler uses |",
        "| `task1_blind_20_handlers.csv` | 1. blind 20-handler source line + extracted collaborators |",
        "| `task2_router_app.csv` | 2. router/app level dependencies (`calls_scanned`, `dependency_sites`) |",
        "| `task3_weighting.csv` | 3. pooled, repo-level, bootstrap, top-10 removed |",
        "| `task4_804_vs_1368.csv` | 4. no-native vs native group comparison (commit year from git log) |",
        "| `task4_blind_40.csv` | 4. blind 40-repo source-line sheet |",
        "| `task4_report.md` | 4. group comparison and blind-sheet composition |",
        "| `task5_strata.csv` | 5. shares by size quartile |",
        "| `task5_duplicates.csv` | 5. near-duplicate clusters |",
        "| `task6_resolution.csv` | 6. edge origin × resolution mode × outcome |",
        "| `task6_baseline_disagreements.csv` | 6. every baseline edge where lenient and strict disagree on sync/async |",
        "| `task6_edge_check_100.csv` | 6. blind 100-edge sheet: all 28 genuine baseline disagreements + 72 agreements, seed 42 |",
        "| `task6_edge_check_key.json` | 6. unblinded key for the 100-edge sheet (do not give to raters) |",
        "| `task7_reconcile.csv` | 7. count definitions |",
        "| `headline_before_after.csv` | before/after for every headline |",
        "| `run_manifest.json` | provenance |",
        "",
        "Baseline lenient and strict disagree on sync/async for 28 of 90,863 edges. The",
        "requested 50/50 split cannot be built without padding, so the sheet contains all",
        "28 disagreements plus 72 agreements; no rows were fabricated.",
        "",
        "No hand labels are produced. Blind sheets are for human raters; keys are kept separate.",
    ]
    (out_dir / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")

    print(f"wrote {len(list(out_dir.glob('*.csv')))} tables to {out_dir}")
    print(json.dumps({
        "baseline": {k: base_m[k] for k in ("zero_share", "async_sync_share", "sync_edge_share", "edges")},
        "final": {k: router_m[k] for k in ("zero_share", "async_sync_share", "sync_edge_share", "edges")},
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
