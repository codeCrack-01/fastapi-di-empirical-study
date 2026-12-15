#!/usr/bin/env python3
"""Import one app and dump own-code routes + runtime dependency callables."""
from __future__ import annotations

import argparse
import inspect
import json
import os
import sys
from pathlib import Path

from fastapi.routing import APIRoute


def callable_name(fn) -> str:
    mod = getattr(fn, "__module__", "") or ""
    qual = getattr(fn, "__qualname__", getattr(fn, "__name__", "")) or ""
    return f"{mod}.{qual}" if mod else qual


def build_app(slug: str, repo: Path):
    if slug == "ciiceronee":
        sys.path.insert(0, str(repo))
        from ciicerone.api.main import app
        return app
    if slug == "vstorm":
        sys.path.insert(0, str(repo / "src"))
        from pydantic_ai_backends.remote.server import SandboxdConfig, create_app
        return create_app(SandboxdConfig(
            token="bench-token",
            runtimes={"python": "python:3.12-slim"},
            default_runtime="python",
        ))
    if slug == "johnson":
        sys.path.insert(0, str(repo / "api"))
        from app.main import app
        return app
    if slug == "azure":
        sys.path.insert(0, str(repo / "src"))
        from backend.app import app
        return app
    raise SystemExit(f"unknown app {slug}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    app = build_app(args.app, repo)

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
            fn = dep.call
            if fn is not None:
                deps.append({
                    "name": getattr(fn, "__name__", ""),
                    "qualified": callable_name(fn),
                    "module": getattr(fn, "__module__", ""),
                })
            stack.extend(dep.dependencies)
        routes.append({
            "path": route.path,
            "methods": sorted(route.methods or []),
            "endpoint": getattr(ep, "__name__", ""),
            "endpoint_qualified": callable_name(ep),
            "file": str(Path(src).resolve().relative_to(repo)),
            "line": getattr(getattr(ep, "__code__", None), "co_firstlineno", 0),
            "dependencies": deps,
        })
    routes.sort(key=lambda r: (r["path"], ",".join(r["methods"]), r["endpoint"]))
    Path(args.out).write_text(json.dumps({"app": args.app, "routes": routes}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"app": args.app, "routes": len(routes)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
