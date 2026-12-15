"""Scan corpus repos for P1-P5 candidate DI anti-patterns."""
import ast
import json
import multiprocessing as mp
import os
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('.').resolve()
SRC = ROOT / 'study_repos/corpus'
OUT = ROOT / 'analysis/out/smells'
SKIP_DIRS = {'venv', '.venv', 'node_modules', 'site-packages', 'build', 'dist'}
ROUTES = {'get', 'post', 'put', 'delete', 'patch', 'api_route'}
DEP = {'Depends', 'Security'}
CONNECT = {'sqlite3', 'psycopg2', 'pymysql'}


def is_test(rel):
    parts = rel.split('/')
    dirs = {p.lower() for p in parts[:-1]}
    name = parts[-1]
    return ('test' in dirs or 'tests' in dirs or name.startswith('test_')
            or name.endswith('_test.py') or name == 'conftest.py')


def name_of(e):
    if isinstance(e, ast.Name):
        return e.id
    if isinstance(e, ast.Attribute):
        return e.attr
    if isinstance(e, ast.Call):
        return name_of(e.func)
    return ''


def call_final(e):
    if isinstance(e, ast.Call):
        return name_of(e.func)
    return ''


def is_connect(e):
    return (isinstance(e, ast.Call) and isinstance(e.func, ast.Attribute)
            and e.func.attr == 'connect' and isinstance(e.func.value, ast.Name)
            and e.func.value.id in CONNECT)


def is_sessionmaker(e):
    return isinstance(e, ast.Call) and name_of(e.func) == 'sessionmaker'


def body_nodes(fn):
    out = []
    def walk(n):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            return
        out.append(n)
        for c in ast.iter_child_nodes(n):
            walk(c)
    for stmt in fn.body:
        walk(stmt)
    return out


def has_yield(fn):
    return any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in body_nodes(fn))


def route_decorated(fn):
    for d in fn.decorator_list:
        t = d.func if isinstance(d, ast.Call) else d
        if isinstance(t, ast.Attribute) and t.attr in ROUTES:
            return True
        if isinstance(t, ast.Name) and t.id in ROUTES:
            return True
    return False


def dep_default(node):
    return (isinstance(node, ast.Call) and name_of(node.func) in DEP)


def param_dep_targets(fn):
    """[(param_name, target_expr)] for Depends/Security defaults."""
    out = []
    args = list(fn.args.posonlyargs) + list(fn.args.args)
    defaults = list(fn.args.defaults)
    off = len(args) - len(defaults)
    pairs = []
    for i, a in enumerate(args):
        pairs.append((a, defaults[i - off] if 0 <= i - off < len(defaults) else None))
    pairs += list(zip(fn.args.kwonlyargs, fn.args.kw_defaults))
    for a, d in pairs:
        if isinstance(d, ast.Call) and name_of(d.func) in DEP and d.args:
            out.append((a.arg, d.args[0]))
    return out


def parents_of(tree):
    p = {}
    def walk(n, par):
        p[n] = par
        for c in ast.iter_child_nodes(n):
            walk(c, n)
    walk(tree, None)
    return p


def protected_yield(y, parents, fn):
    cur = parents.get(y)
    while cur is not None and cur is not fn:
        if isinstance(cur, (ast.With, ast.AsyncWith)):
            return True
        if isinstance(cur, ast.Try) and cur.finalbody:
            return True
        cur = parents.get(cur)
    return False


def annotation_has_request(ann):
    return any((isinstance(n, ast.Name) and n.id == 'Request')
               or (isinstance(n, ast.Attribute) and n.attr == 'Request')
               for n in ast.walk(ann))


def scan(repo):
    root = SRC / repo
    sites = Counter()
    details = defaultdict(list)
    depends_any = False
    unresolved = 0
    providers = 0
    files = {}
    functions = []
    depends_uses = []
    route_nodes = set()
    file_by_node = {}

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if not fn.endswith('.py'):
                continue
            p = Path(dirpath) / fn
            rel = p.relative_to(root).as_posix()
            if is_test(rel):
                continue
            try:
                text = p.read_text(encoding='utf-8-sig', errors='replace')
                tree = ast.parse(text)
            except Exception:
                continue
            files[rel] = (tree, text)
            module_state = set()
            session_names = set()
            for n in tree.body:
                if isinstance(n, (ast.Assign, ast.AnnAssign)):
                    targets = n.targets if isinstance(n, ast.Assign) else [n.target]
                    val = n.value
                    for t in targets:
                        if not isinstance(t, ast.Name):
                            continue
                        if isinstance(val, (ast.List, ast.Dict, ast.Set)) or is_connect(val):
                            module_state.add(t.id)
                        if is_sessionmaker(val):
                            session_names.add(t.id)
            for n in ast.walk(tree):
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append({'file': rel, 'node': n, 'name': n.name,
                                      'module_state': module_state,
                                      'session_names': session_names})
                    file_by_node[n] = rel
                    if route_decorated(n):
                        route_nodes.add(n)
                elif isinstance(n, ast.Call):
                    fname = name_of(n.func)
                    if fname in DEP:
                        depends_any = True
                        depends_uses.append({'file': rel, 'line': n.lineno,
                                            'arg': n.args[0] if n.args else None,
                                            'node': n})
                    if isinstance(n.func, ast.Attribute) and n.func.attr == 'add_api_route':
                        ep = None
                        if len(n.args) > 1 and isinstance(n.args[1], ast.Name):
                            ep = n.args[1].id
                        else:
                            for k in n.keywords:
                                if k.arg == 'endpoint' and isinstance(k.value, ast.Name):
                                    ep = k.value.id
                        if ep:
                            for f in functions:
                                if f['file'] == rel and f['name'] == ep:
                                    route_nodes.add(f['node'])
                                    break

    by_name = defaultdict(list)
    for f in functions:
        by_name[f['name']].append(f)
    func_by_node = {f['node']: f for f in functions}

    provider_nodes = set()
    for u in depends_uses:
        a = u['arg']
        if isinstance(a, ast.Name):
            fl = by_name.get(a.id, [])
            if len(fl) == 1:
                provider_nodes.add(fl[0]['node'])
            else:
                unresolved += 1
    providers = len(provider_nodes)
    ctx_nodes = set(provider_nodes) | route_nodes

    parents = {rel: parents_of(tree) for rel, (tree, _) in files.items()}

    # P1
    for node in ctx_nodes:
        fn = func_by_node.get(node)
        if fn is None:
            continue
        target_yield = {}
        for pname, tgt in param_dep_targets(fn['node']):
            if isinstance(tgt, ast.Name):
                fl = by_name.get(tgt.id, [])
                if len(fl) == 1 and has_yield(fl[0]['node']):
                    target_yield[pname] = True
        if not target_yield:
            continue
        for n in body_nodes(fn['node']):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and n.func.attr == 'add_task'):
                vals = list(n.args) + [k.value for k in n.keywords]
                for v in vals:
                    if isinstance(v, ast.Name) and v.id in target_yield:
                        sites['P1'] += 1
                        details['P1'].append((fn['file'], n.lineno))

    # P2
    for node in provider_nodes:
        fn = func_by_node[node]
        for n in body_nodes(fn['node']):
            if isinstance(n, ast.Global):
                sites['P2'] += 1
                details['P2'].append((fn['file'], n.lineno))
            elif isinstance(n, ast.Return) and isinstance(n.value, ast.Name):
                if n.value.id in fn['module_state']:
                    sites['P2'] += 1
                    details['P2'].append((fn['file'], n.lineno))
            elif isinstance(n, (ast.Yield, ast.YieldFrom)) and isinstance(n.value, ast.Name):
                if n.value.id in fn['module_state']:
                    sites['P2'] += 1
                    details['P2'].append((fn['file'], n.lineno))

    # P3a / P3b
    for node in ctx_nodes:
        fn = func_by_node.get(node)
        if fn is None:
            continue
        closed = set()
        for n in body_nodes(fn['node']):
            if isinstance(n, ast.Try) and n.finalbody:
                for st in n.finalbody:
                    for c in ast.walk(st):
                        if (isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)
                                and c.func.attr == 'close' and isinstance(c.func.value, ast.Name)):
                            closed.add(c.func.value.id)
        for n in body_nodes(fn['node']):
            if isinstance(n, (ast.Assign, ast.AnnAssign)):
                targets = n.targets if isinstance(n, ast.Assign) else [n.target]
                val = n.value
                if not (isinstance(val, ast.Call) and resource_call(val, fn['session_names'])):
                    continue
                for t in targets:
                    if isinstance(t, ast.Name) and t.id not in closed:
                        sites['P3'] += 1
                        details['P3'].append((fn['file'], n.lineno))
        if has_yield(fn['node']):
            body_max = max((getattr(s, 'lineno', 0) for s in fn['node'].body), default=0)
            for n in body_nodes(fn['node']):
                if isinstance(n, (ast.Yield, ast.YieldFrom)):
                    if not protected_yield(n, parents[fn['file']], fn['node']) and n.lineno < body_max:
                        sites['P3'] += 1
                        details['P3'].append((fn['file'], n.lineno))

    # P4a
    for u in depends_uses:
        a = u['arg']
        if not isinstance(a, ast.Call):
            continue
        fl = by_name.get(name_of(a.func), [])
        if len(fl) != 1:
            continue
        fnode = fl[0]['node']
        nested = any(isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
                     and x is not fnode for x in ast.walk(fnode))
        if not nested:
            sites['P4'] += 1
            details['P4'].append((u['file'], u['line']))

    # P4b
    for f in functions:
        if f['node'] in route_nodes or f['node'] in provider_nodes:
            continue
        if any(dep_default(d) for _, d in _pairs(f['node'])):
            sites['P4'] += 1
            details['P4'].append((f['file'], f['node'].lineno))

    # P5
    for node in provider_nodes:
        fn = func_by_node[node]
        dec = False
        for d in fn['node'].decorator_list:
            t = d.func if isinstance(d, ast.Call) else d
            if name_of(t) in {'lru_cache', 'cache'}:
                dec = True
        if not dec:
            continue
        hit = False
        for a, d in _pairs(fn['node']):
            if annotation_has_request(a.annotation) or dep_default(d):
                hit = True
        if not hit:
            for n in body_nodes(fn['node']):
                if isinstance(n, ast.Call) and resource_call(n, fn['session_names']):
                    hit = True
                    break
        if hit:
            sites['P5'] += 1
            details['P5'].append((fn['file'], fn['node'].lineno))

    return {'repo': repo, 'sites': dict(sites),
            'details': {k: v for k, v in details.items()},
            'depends_any': depends_any, 'unresolved': unresolved,
            'providers': providers}


def _pairs(fn):
    args = list(fn.args.posonlyargs) + list(fn.args.args)
    defaults = list(fn.args.defaults)
    off = len(args) - len(defaults)
    out = [(a, defaults[i - off] if 0 <= i - off < len(defaults) else None)
           for i, a in enumerate(args)]
    out += list(zip(fn.args.kwonlyargs, fn.args.kw_defaults))
    return out


def resource_call(call, session_names):
    f = call.func
    if isinstance(f, ast.Name):
        if f.id in {'Session', 'SessionLocal'} or f.id in session_names:
            return True
        return False
    if isinstance(f, ast.Call):
        return name_of(f.func) == 'sessionmaker'
    if isinstance(f, ast.Attribute) and f.attr == 'connect' and isinstance(f.value, ast.Name):
        return f.value.id in CONNECT
    return False


def main():
    man = json.loads((ROOT / 'corpus/manifest.json').read_text())['accepted']
    repos = [x['full_name'].replace('/', '__') for x in man]
    with mp.get_context('fork').Pool(8) as pool:
        parts = pool.map(scan, repos, chunksize=2)
    (OUT / 'scan.json').write_text(json.dumps(parts, indent=1) + '\n')
    print('repos', len(parts), 'depends repos', sum(1 for p in parts if p['depends_any']))


if __name__ == '__main__':
    main()
