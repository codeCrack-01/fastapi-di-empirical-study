"""Runtime probe including WebSocket routes (derived from probe_selected.py).

Run inside the app venv. Reads a JSON target list; if empty, enumerates all
FastAPI app objects in the repository, including mounted sub-apps.
WebSocket routes are recorded with methods ["WEBSOCKET"].
"""
from __future__ import annotations

import importlib
import inspect
import json
import os
import sys
import traceback
from pathlib import Path

BUILTIN = {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
FACTORIES = {"create_app", "get_application", "create_application", "make_app", "build_app"}


def provider_record(call):
    try:
        qual = f"{call.__module__}.{call.__qualname__}"
    except Exception:
        qual = repr(call)
    try:
        f = inspect.getsourcefile(call)
    except Exception:
        f = None
    try:
        _, line = inspect.getsourcelines(call)
    except Exception:
        line = None
    return {"qualified": qual, "file": f, "line": line}


def walk_dep(dep, out):
    for d in getattr(dep, "dependencies", []) or []:
        call = getattr(d, "call", None)
        if call is not None:
            rec = provider_record(call)
            if rec["qualified"] not in out:
                out[rec["qualified"]] = rec
        walk_dep(d, out)


def router_routes(router, prefix=""):
    """Walk APIRoutes, Mounts, and FastAPI 0.141 _IncludedRouter objects."""
    from starlette.routing import Mount
    rows = []
    for route in getattr(router, "routes", []) or []:
        if route.__class__.__name__ == "_IncludedRouter":
            orig = getattr(route, "original_router", None)
            if orig is None:
                continue
            ctx = getattr(route, "include_context", None)
            extra = getattr(ctx, "prefix", "") or ""
            rows.extend(router_routes(orig, prefix + extra))
            continue
        if isinstance(route, Mount):
            sub = getattr(route, "app", None)
            if sub is not None:
                rows.extend(router_routes(sub, prefix + (getattr(route, "path", "") or "")))
            continue
        path = getattr(route, "path", None)
        if path is None:
            continue
        full = prefix + path
        if full in BUILTIN:
            continue
        cls = route.__class__.__name__
        is_websocket = ("WebSocket" in cls or
                        route.__class__.__module__.startswith("fastapi.routing") and
                        cls == "APIWebSocketRoute")
        methods = sorted(getattr(route, "methods", None) or [])
        if is_websocket:
            methods = ["WEBSOCKET"]
        if not methods:
            continue
        provs = {}
        dep = getattr(route, "dependant", None)
        if dep is not None:
            walk_dep(dep, provs)
        rows.append({"path": full, "methods": methods,
                     "route_class": cls,
                     "kind": "websocket" if is_websocket else "http",
                     "providers": list(provs.values())})
    return rows


def app_routes(app, prefix=""):
    return router_routes(app, prefix)


def find_apps(mod):
    from fastapi import FastAPI
    found = []
    for attr in dir(mod):
        if attr.startswith("__"):
            continue
        try:
            obj = getattr(mod, attr)
        except Exception:
            continue
        if isinstance(obj, FastAPI):
            found.append((f"{mod.__name__}:{attr}", obj))
        elif attr in FACTORIES and callable(obj):
            try:
                made = obj()
            except Exception:
                continue
            if isinstance(made, FastAPI):
                found.append((f"{mod.__name__}:{attr}()", made))
    return found


def add_paths(repo: Path):
    for p in [repo, repo / "src", repo / "backend", repo / "app", repo / "serve"]:
        if p.is_dir() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


def candidate_modules(repo: Path):
    names = []
    for p in repo.rglob("*.py"):
        if any(x in p.parts for x in (".git", ".venv", "venv", "node_modules", "site-packages", "tests", "test")):
            continue
        try:
            text = p.read_text(errors="ignore")
        except Exception:
            continue
        if "FastAPI(" not in text:
            continue
        rel = p.relative_to(repo)
        stem = rel.with_suffix("").as_posix().replace("/", ".")
        names.append(stem)
        if stem.startswith("src."):
            names.append(stem[4:])
        if stem.startswith("backend."):
            names.append(stem[8:])
    return sorted(set(names))


def load_target(target: str):
    module_name, _, attr = target.partition(":")
    mod = importlib.import_module(module_name)
    if not hasattr(mod, attr):
        raise AttributeError(f"{module_name} has no {attr}")
    obj = getattr(mod, attr)
    if callable(obj) and not inspect.isclass(obj):
        try:
            made = obj()
        except TypeError:
            made = None
        if made is not None:
            obj = made
    return target, obj


def main():
    repo = Path(os.getcwd()).resolve()
    targets = json.loads(sys.argv[1]) if len(sys.argv) > 1 else []
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    add_paths(repo)
    chosen = None
    errors = []
    tried = []
    for t in targets:
        target = t["target"]
        try:
            name, app = load_target(target)
            from fastapi import FastAPI
            if not isinstance(app, FastAPI):
                raise TypeError("target is not a FastAPI object")
            routes = app_routes(app)
            tried.append((name, len(routes), t.get("source", "")))
            if chosen is None or len(routes) > chosen[1]:
                chosen = (name, len(routes), routes, app, t.get("source", ""))
        except Exception:
            errors.append({"target": target, "error": traceback.format_exc()[-1200:]})
    if chosen is None:
        # fallback: every app object in the project
        candidates = {}
        for name in candidate_modules(repo):
            try:
                mod = importlib.import_module(name)
            except Exception as e:
                errors.append({"module": name, "error": traceback.format_exc()[-800:]})
                continue
            for label, app in find_apps(mod):
                if label not in candidates:
                    candidates[label] = app
        for label, app in candidates.items():
            routes = app_routes(app)
            if chosen is None or len(routes) > chosen[1]:
                chosen = (label, len(routes), routes, app, "fallback:all FastAPI app objects")
        if chosen is None:
            result = {"entry": None, "routes": [], "errors": errors,
                      "targets_tried": tried, "selection": "NOT FOUND"}
            if out_path:
                out_path.write_text(json.dumps(result, indent=1))
            print(json.dumps(result, indent=1))
            return 1
    name, _, routes, app, source = chosen
    result = {
        "entry": name,
        "selection": "project target" if targets else "fallback:all FastAPI app objects",
        "selection_source": source,
        "targets_tried": tried,
        "routes": routes,
        "errors": errors[-5:],
    }
    if out_path:
        out_path.write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
