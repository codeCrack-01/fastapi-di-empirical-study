#!/usr/bin/env python3
"""Generic probe: import a repo app and dump own-code routes + dependency callables."""
from __future__ import annotations

import argparse
import ast
import importlib
import inspect
import json
import sys
from pathlib import Path

from fastapi.routing import APIRoute

FACTORIES = {"create_app", "make_app", "build_app"}


def is_fastapi_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    fn = node.func
    name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
    return name in {"FastAPI", "create_app", "make_app", "build_app"}


def discover(repo: Path):
    candidates = []
    for p in sorted(repo.rglob("*.py")):
        if any(part in {".venv", "venv", "tests", "test", "__pycache__", "node_modules"} for part in p.parts):
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        rel = p.relative_to(repo).as_posix()
        mod = rel[:-3].replace("/", ".")
        if mod.endswith(".__init__"):
            mod = mod[:-9]
        for node in tree.body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None and is_fastapi_call(node.value):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in targets:
                    if isinstance(t, ast.Name):
                        candidates.append(("var", mod, t.id, rel))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in FACTORIES:
                candidates.append(("factory", mod, node.name, rel))
    return candidates


def callable_record(fn):
    mod = getattr(fn, "__module__", "") or ""
    qual = getattr(fn, "__qualname__", getattr(fn, "__name__", "")) or ""
    return {"name": getattr(fn, "__name__", ""), "qualified": f"{mod}.{qual}" if mod else qual,
            "module": mod, "class": type(fn).__name__}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    sys.path.insert(0, str(repo))
    candidates = discover(repo)
    if not candidates:
        raise SystemExit("no app candidate")
    app = None
    used = None
    last_err = None
    for kind, mod, name, rel in candidates:
        try:
            m = importlib.import_module(mod)
            obj = getattr(m, name)
            app = obj() if kind == "factory" else obj
            if app is not None:
                used = {"kind": kind, "module": mod, "name": name, "file": rel}
                break
        except Exception as exc:  # noqa: BLE001
            last_err = f"{mod}:{name}: {type(exc).__name__}: {exc}"
    if app is None:
        raise SystemExit(f"app import failed: {last_err}")

    routes = []
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        ep = route.endpoint
        try:
            src = inspect.getsourcefile(ep) or inspect.getfile(ep)
        except Exception:
            src = ""
        if not src or not Path(src).resolve().is_relative_to(repo):
            continue
        deps = []
        stack = list(route.dependant.dependencies)
        seen = set()
        while stack:
            dep = stack.pop()
            if id(dep) in seen:
                continue
            seen.add(id(dep))
            if dep.call is not None:
                deps.append(callable_record(dep.call))
            stack.extend(dep.dependencies)
        routes.append({
            "path": route.path,
            "methods": sorted(route.methods or []),
            "endpoint": getattr(ep, "__name__", ""),
            "endpoint_qualified": f"{getattr(ep, '__module__', '')}.{getattr(ep, '__qualname__', '')}",
            "file": str(Path(src).resolve().relative_to(repo)),
            "line": getattr(getattr(ep, "__code__", None), "co_firstlineno", 0),
            "dependencies": deps,
        })
    Path(args.out).write_text(json.dumps({"app": repo.name, "used": used, "routes": routes}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"routes": len(routes), "used": used}))


if __name__ == "__main__":
    main()
