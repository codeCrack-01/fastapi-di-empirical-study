"""Import probe run inside an app venv.

Discovers FastAPI app objects (instances and zero-argument factories) from a
fixed list of module names plus package-relative module files, then dumps
route/provider runtime truth. Reads no source files; imports modules and
inspects live objects only.
"""
import importlib
import importlib.metadata
import inspect
import json
import os
import sys
import traceback

CANDIDATES = ['main', 'app', 'app.main', 'api.main', 'src.main', 'server',
              'server.main', 'backend.main', 'application', 'app.app', 'api',
              'web.main', 'service.main']
FACTORIES = ('create_app', 'get_application', 'create_application',
             'make_app', 'build_app')
BASENAMES = ('main', 'app', 'service', 'api', 'server', 'application',
             'asgi', 'wsgi')
SKIP_DIRS = {'.git', 'venv', '.venv', '__pycache__', 'node_modules', 'tests',
             'test', 'docs', 'examples', 'example', 'scripts', 'build',
             'dist', 'site-packages', '.tox'}


def module_candidates(root):
    out = []
    for base in (root, os.path.join(root, 'src')):
        if not os.path.isdir(base):
            continue
        if base != root:
            sys.path.insert(0, base)
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS
                                 and not d.startswith('.'))
            rel = os.path.relpath(dirpath, base)
            # when walking the repo root, do not descend into a non-package src/
            if (base == root and rel == 'src'
                    and not os.path.isfile(os.path.join(dirpath, '__init__.py'))):
                dirnames[:] = []
                continue
            if rel == '.':
                prefix = ''
            else:
                prefix = rel.replace(os.sep, '.') + '.'
                if not os.path.isfile(os.path.join(dirpath, '__init__.py')):
                    continue
            for fn in sorted(filenames):
                if fn.endswith('.py') and fn[:-3] in BASENAMES:
                    out.append(prefix + fn[:-3])
    return out


def find_apps(mod):
    from fastapi import FastAPI
    found = []
    for attr in dir(mod):
        if attr.startswith('__'):
            continue
        try:
            obj = getattr(mod, attr)
        except Exception:
            continue
        if isinstance(obj, FastAPI):
            found.append((attr, obj))
        elif attr in FACTORIES and callable(obj):
            try:
                made = obj()
            except Exception:
                continue
            if isinstance(made, FastAPI):
                found.append((f'{attr}()', made))
    return found


def provider_record(call):
    try:
        qual = f'{call.__module__}.{call.__qualname__}'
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
    return {'qualified': qual, 'file': f, 'line': line}


def walk(dep, out):
    for d in getattr(dep, 'dependencies', []) or []:
        call = getattr(d, 'call', None)
        if call is not None:
            rec = provider_record(call)
            if rec['qualified'] not in out:
                out[rec['qualified']] = rec
        walk(d, out)


def main(out_path):
    root = os.getcwd()
    sys.path.insert(0, root)
    if os.path.isdir(os.path.join(root, 'src')):
        sys.path.insert(0, os.path.join(root, 'src'))
    result = {'entry': None, 'fastapi': None, 'routes': [], 'errors': [],
              'candidates': []}
    try:
        result['fastapi'] = importlib.metadata.version('fastapi')
    except Exception:
        result['fastapi'] = None

    names = list(CANDIDATES) + module_candidates(root)
    seen = set()
    best = None
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        result['candidates'].append(name)
        try:
            mod = importlib.import_module(name)
        except Exception:
            result['errors'].append({'module': name,
                                     'error': traceback.format_exc()[-1500:]})
            continue
        for attr, app in find_apps(mod):
            routes = getattr(app, 'routes', []) or []
            if best is None or len(routes) > len(best[2]):
                best = (name, attr, routes)

    if best is None:
        result['error'] = 'no FastAPI app object found'
        json.dump(result, open(out_path, 'w'), indent=1)
        return

    entry_mod, entry_attr, routes = best
    result['entry'] = f'{entry_mod}:{entry_attr}'
    for route in routes:
        path = getattr(route, 'path', None)
        if path is None:
            continue
        methods = sorted(getattr(route, 'methods', None) or [])
        provs = {}
        dep = getattr(route, 'dependant', None)
        if dep is not None:
            walk(dep, provs)
        result['routes'].append({'path': path, 'methods': methods,
                                 'providers': list(provs.values())})
    json.dump(result, open(out_path, 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1])
