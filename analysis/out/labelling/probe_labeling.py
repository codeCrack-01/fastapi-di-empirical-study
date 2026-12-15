"""Read-only runtime probe for labelling: endpoints, handlers, provider bodies."""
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
DETAILS = {}


def _source_info(obj):
    file = None
    line = None
    err = None
    try:
        file = inspect.getsourcefile(obj) or inspect.getfile(obj)
    except Exception as e:
        err = f"file: {type(e).__name__}: {e}"
    try:
        _, line = inspect.getsourcelines(obj)
    except Exception as e:
        err = (err + "; " if err else "") + f"line: {type(e).__name__}: {e}"
    return file, line, err


def _source_text(obj):
    try:
        return inspect.getsource(obj)
    except Exception:
        return None


def _method_source(cls, name):
    method = None
    # Prefer a method defined directly on the class, then MRO.
    for c in cls.__mro__:
        if name in getattr(c, "__dict__", {}):
            method = c.__dict__[name]
            break
    if method is None:
        method = getattr(cls, name, None)
    if method is None:
        return None, None, None, None
    try:
        method = getattr(method, "__func__", method)
    except Exception:
        pass
    file, line, _ = _source_info(method)
    return method, file, line, _source_text(method)


def provider_record(call):
    try:
        qual = f"{call.__module__}.{call.__qualname__}"
    except Exception:
        qual = repr(call)
    raw_file, raw_line, raw_err = _source_info(call)

    is_class = inspect.isclass(call)
    is_function = inspect.isfunction(call) or inspect.ismethod(call)
    is_wrapped = hasattr(call, "__wrapped__") and callable(call) and not is_class and not is_function

    called_method = None
    method_file = method_line = None
    body_source = None

    if is_class:
        kind = "class"
        definition_obj = call
        called_method = "__init__"
        method_obj, method_file, method_line, body_source = _method_source(call, "__init__")
        if body_source is None:
            body_source = _source_text(call)
    elif is_function:
        kind = "function"
        definition_obj = call
        body_source = _source_text(call)
    elif is_wrapped:
        kind = "lru_cache_wrapper"
        definition_obj = getattr(call, "__wrapped__", call)
        called_method = "__call__"
        # The wrapper's own source includes the decorator and function.
        body_source = _source_text(call)
        if body_source is None:
            body_source = _source_text(definition_obj)
    elif callable(call):
        kind = "callable_object"
        definition_obj = type(call)
        called_method = "__call__"
        method_obj, method_file, method_line, body_source = _method_source(type(call), "__call__")
        if body_source is None:
            body_source = _source_text(definition_obj)
    else:
        kind = "object"
        definition_obj = type(call)
        body_source = _source_text(definition_obj)

    def_file, def_line, def_err = _source_info(definition_obj)
    if def_file is None:
        def_file = raw_file
    if def_line is None:
        def_line = raw_line

    detail_key = f"{qual}|{def_file}|{def_line}|{called_method}"
    DETAILS[detail_key] = {
        "detail_key": detail_key,
        "qualified": qual,
        "provider_name": qual.rsplit(".", 1)[-1] if "." in qual else qual,
        "provider_kind": kind,
        "raw_file": raw_file,
        "raw_line": raw_line,
        "raw_error": raw_err,
        "definition_file": def_file,
        "definition_line": def_line,
        "definition_error": def_err,
        "called_method": called_method,
        "method_file": method_file,
        "method_line": method_line,
        "body_source": body_source,
    }
    return {
        "qualified": qual,
        "file": raw_file,
        "line": raw_line,
        "detail_key": detail_key,
    }


def walk_dep(dep, out):
    for d in getattr(dep, "dependencies", []) or []:
        call = getattr(d, "call", None)
        if call is not None:
            rec = provider_record(call)
            if rec["qualified"] not in out:
                out[rec["qualified"]] = rec
        walk_dep(d, out)


def endpoint_record(route):
    ep = getattr(route, "endpoint", None)
    if ep is None:
        return {
            "name": None, "qualname": None, "module": None,
            "file": None, "line": None, "status": "error",
            "error": "route object has no endpoint attribute",
        }
    name = getattr(ep, "__name__", None)
    qual = getattr(ep, "__qualname__", None)
    module = getattr(ep, "__module__", None)
    file = None
    line = None
    err = None
    try:
        file = inspect.getsourcefile(ep) or inspect.getfile(ep)
    except Exception as e:
        err = f"file: {type(e).__name__}: {e}"
    try:
        _, line = inspect.getsourcelines(ep)
    except Exception as e:
        err = (err + "; " if err else "") + f"line: {type(e).__name__}: {e}"
    code = getattr(ep, "__code__", None)
    code_name = getattr(code, "co_name", None)
    code_file = getattr(code, "co_filename", None)
    code_firstlineno = getattr(code, "co_firstlineno", None)
    if code_file:
        file = code_file
    if code_firstlineno is not None:
        line = code_firstlineno
    wrapped = getattr(ep, "__wrapped__", None)
    wfile = wline = wname = None
    werr = None
    if wrapped is not None:
        wname = getattr(wrapped, "__name__", None)
        try:
            wfile = inspect.getsourcefile(wrapped) or inspect.getfile(wrapped)
        except Exception as e:
            werr = f"wrapped file: {type(e).__name__}: {e}"
        try:
            _, wline = inspect.getsourcelines(wrapped)
        except Exception as e:
            werr = (werr + "; " if werr else "") + f"wrapped line: {type(e).__name__}: {e}"
    status = "ok" if file and line else "error"
    return {
        "name": name, "qualname": qual, "module": module,
        "file": file, "line": line, "status": status,
        "error": err, "code_name": code_name,
        "code_file": code_file,
        "code_firstlineno": code_firstlineno,
        "has_wrapped": wrapped is not None,
        "wrapped_name": wname,
        "wrapped_file": wfile, "wrapped_line": wline,
        "wrapped_error": werr,
    }


def router_routes(router, prefix=""):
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
        is_websocket = "WebSocket" in cls
        methods = sorted(getattr(route, "methods", None) or [])
        if is_websocket:
            methods = ["WEBSOCKET"]
        if not methods:
            continue
        provs = {}
        dep = getattr(route, "dependant", None)
        if dep is not None:
            walk_dep(dep, provs)
        rows.append({
            "path": full, "methods": methods,
            "route_class": cls,
            "kind": "websocket" if is_websocket else "http",
            "endpoint": endpoint_record(route),
            "providers": list(provs.values()),
        })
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
            result = {"entry": None, "routes": [], "provider_details": {},
                      "errors": errors, "targets_tried": tried, "selection": "NOT FOUND"}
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
        "provider_details": DETAILS,
        "errors": errors[-5:],
    }
    if out_path:
        out_path.write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
