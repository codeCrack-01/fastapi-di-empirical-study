"""Read-only runtime probe recording distinct provider callable instances."""
from __future__ import annotations
import importlib, inspect, json, os, sys, traceback
from pathlib import Path

BUILTIN = {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
FACTORIES = {"create_app", "get_application", "create_application", "make_app", "build_app"}
DETAILS = {}


def _source_info(obj):
    file = line = err = None
    try:
        file = inspect.getsourcefile(obj) or inspect.getfile(obj)
    except Exception as e:
        err = f"file: {type(e).__name__}: {e}"
    try:
        _, line = inspect.getsourcelines(obj)
    except Exception as e:
        err = (err + "; " if err else "") + f"line: {type(e).__name__}: {e}"
    return file, line, err


def _safe(v, depth=0):
    if depth > 4:
        return repr(v)
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    if isinstance(v, dict):
        return {str(k): _safe(x, depth + 1) for k, x in v.items()}
    if isinstance(v, (list, tuple, set, frozenset)):
        return [_safe(x, depth + 1) for x in v]
    try:
        return repr(v)
    except Exception:
        return f"<unrepr {type(v).__name__}>"


def _signature(obj):
    try:
        return str(inspect.signature(obj))
    except Exception as e:
        return f"<unavailable: {type(e).__name__}: {e}>"


def _detail_for_call(call):
    try:
        qual = f"{call.__module__}.{call.__qualname__}"
    except Exception:
        qual = repr(call)
    raw_file, raw_line, raw_err = _source_info(call)
    is_class = inspect.isclass(call)
    is_function = inspect.isfunction(call) or inspect.ismethod(call)
    is_wrapped = hasattr(call, "__wrapped__") and callable(call) and not is_class and not is_function
    if is_class:
        kind = "class"
        definition_obj = call
        state = {}
        init_sig = _signature(call)
    elif is_function:
        kind = "function"
        definition_obj = call
        state = {}
        init_sig = _signature(call)
    elif is_wrapped:
        kind = "lru_cache_wrapper"
        definition_obj = getattr(call, "__wrapped__", call)
        state = {}
        init_sig = _signature(call)
    elif callable(call):
        kind = "callable_object"
        definition_obj = type(call)
        try:
            state = _safe(vars(call))
        except Exception:
            state = {}
        init_sig = _signature(type(call))
    else:
        kind = "object"
        definition_obj = type(call)
        state = {}
        init_sig = _signature(type(call))

    def_file, def_line, def_err = _source_info(definition_obj)
    if def_file is None:
        def_file = raw_file
    if def_line is None:
        def_line = raw_line

    detail_key = f"{id(call)}|{qual}|{def_file}|{def_line}"
    detail = {
        "detail_key": detail_key,
        "call_id": id(call),
        "qualified": qual,
        "repr": repr(call),
        "provider_kind": kind,
        "definition_file": def_file,
        "definition_line": def_line,
        "raw_file": raw_file,
        "raw_line": raw_line,
        "raw_error": raw_err,
        "definition_error": def_err,
        "instance_state": state,
        "init_signature": init_sig,
        "auto_error": getattr(call, "auto_error", None),
        "is_class": is_class,
        "is_function": is_function,
        "is_callable_object": kind in ("callable_object", "lru_cache_wrapper"),
        "type_module": getattr(type(call), "__module__", None),
        "type_qualname": getattr(type(call), "__qualname__", None),
    }
    DETAILS[detail_key] = detail
    return detail_key


def walk_dep(dep, out):
    for d in getattr(dep, "dependencies", []) or []:
        call = getattr(d, "call", None)
        if call is not None:
            key = _detail_for_call(call)
            out[key] = key
        walk_dep(d, out)


def endpoint_record(route):
    ep = getattr(route, "endpoint", None)
    if ep is None:
        return {"name": None, "qualname": None, "module": None, "file": None, "line": None,
                "status": "error", "error": "route object has no endpoint attribute"}
    name = getattr(ep, "__name__", None)
    qual = getattr(ep, "__qualname__", None)
    module = getattr(ep, "__module__", None)
    code = getattr(ep, "__code__", None)
    code_file = getattr(code, "co_filename", None)
    code_name = getattr(code, "co_name", None)
    code_line = getattr(code, "co_firstlineno", None)
    file = code_file
    line = code_line
    err = None
    if not file:
        try:
            file = inspect.getsourcefile(ep) or inspect.getfile(ep)
        except Exception as e:
            err = f"file: {type(e).__name__}: {e}"
    if not line:
        try:
            _, line = inspect.getsourcelines(ep)
        except Exception as e:
            err = (err + "; " if err else "") + f"line: {type(e).__name__}: {e}"
    return {
        "name": name, "qualname": qual, "module": module,
        "file": file, "line": line, "status": "ok" if file and line else "error",
        "error": err, "code_name": code_name, "code_file": code_file,
        "code_firstlineno": code_line,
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
            "path": full, "methods": methods, "route_class": cls,
            "kind": "websocket" if is_websocket else "http",
            "endpoint": endpoint_record(route),
            "provider_detail_keys": list(provs.keys()),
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
        "selection_source": source, "targets_tried": tried,
        "routes": routes, "provider_details": DETAILS, "errors": errors[-5:],
    }
    if out_path:
        out_path.write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
