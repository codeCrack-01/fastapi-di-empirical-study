"""Count blocking calls in async route handlers (rules: protocol.md)."""
import ast
import json
import multiprocessing as mp
import os
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('.').resolve()
SRC = ROOT / 'study_repos/corpus'
OUT = ROOT / 'analysis/out/blocking'
SKIP_DIRS = {'venv', '.venv', 'node_modules', 'site-packages', 'build', 'dist'}
ROUTE = {'get', 'post', 'put', 'delete', 'patch', 'api_route'}
REQUESTS = {'get', 'post', 'put', 'delete', 'patch', 'head', 'request'}
SUBPROCESS = {'run', 'call', 'check_output', 'check_call'}
HIGH = ['time.sleep', 'requests.get', 'requests.post', 'requests.put',
        'requests.delete', 'requests.patch', 'requests.head', 'requests.request',
        'urllib.request.urlopen', 'subprocess.run', 'subprocess.call',
        'subprocess.check_output', 'subprocess.check_call', 'os.system',
        'sqlite3.connect', 'psycopg2.connect', 'pymysql.connect']


def call_kind(node):
    f = node.func
    if isinstance(f, ast.Name):
        return 'open' if f.id == 'open' else None
    if not isinstance(f, ast.Attribute):
        return None
    a = f.attr
    v = f.value
    if a == 'sleep' and isinstance(v, ast.Name) and v.id == 'time':
        return 'time.sleep'
    if isinstance(v, ast.Name) and v.id == 'requests' and a in REQUESTS:
        return f'requests.{a}'
    if (a == 'urlopen' and isinstance(v, ast.Attribute) and v.attr == 'request'
            and isinstance(v.value, ast.Name) and v.value.id == 'urllib'):
        return 'urllib.request.urlopen'
    if isinstance(v, ast.Name) and v.id == 'subprocess' and a in SUBPROCESS:
        return f'subprocess.{a}'
    if a == 'system' and isinstance(v, ast.Name) and v.id == 'os':
        return 'os.system'
    if a == 'connect' and isinstance(v, ast.Name) and v.id in {'sqlite3', 'psycopg2', 'pymysql'}:
        return f'{v.id}.connect'
    return None


def is_deferred(node):
    f = node.func
    return isinstance(f, ast.Attribute) and f.attr in {'to_thread', 'run_in_executor'}


class CounterV(ast.NodeVisitor):
    def __init__(self):
        self.counts = Counter()

    def visit_FunctionDef(self, node):
        return

    def visit_AsyncFunctionDef(self, node):
        return

    def visit_ClassDef(self, node):
        return

    def visit_Lambda(self, node):
        return

    def visit_Call(self, node):
        if is_deferred(node):
            return
        k = call_kind(node)
        if k:
            self.counts[k] += 1
        self.generic_visit(node)


def route_decorated(fn):
    for d in fn.decorator_list:
        t = d.func if isinstance(d, ast.Call) else d
        if isinstance(t, ast.Attribute) and t.attr in ROUTE:
            return True
        if isinstance(t, ast.Name) and t.id in ROUTE:
            return True
    return False


def add_route_endpoints(tree):
    out = []
    funcs = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and isinstance(n, ast.AsyncFunctionDef):
            funcs[n.name] = n
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        if not (isinstance(f, ast.Attribute) and f.attr == 'add_api_route'):
            continue
        endpoint = None
        if len(n.args) > 1 and isinstance(n.args[1], ast.Name):
            endpoint = n.args[1].id
        else:
            for k in n.keywords:
                if k.arg == 'endpoint' and isinstance(k.value, ast.Name):
                    endpoint = k.value.id
        if endpoint in funcs:
            out.append(funcs[endpoint])
    return out


def scan(repo):
    root = SRC / repo
    handlers = set()
    nodes = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if not fn.endswith('.py'):
                continue
            p = Path(dirpath) / fn
            try:
                tree = ast.parse(p.read_text(encoding='utf-8', errors='replace'))
            except Exception:
                continue
            local = set()
            for n in ast.walk(tree):
                if isinstance(n, ast.AsyncFunctionDef) and route_decorated(n):
                    local.add(id(n))
                    nodes.append(n)
            for n in add_route_endpoints(tree):
                if id(n) not in local:
                    local.add(id(n))
                    nodes.append(n)
            handlers |= local
    counts = Counter()
    for n in nodes:
        v = CounterV()
        for stmt in n.body:
            v.visit(stmt)
        counts.update(v.counts)
    return {'repo': repo, 'has_handler': bool(nodes), 'counts': dict(counts)}


def main():
    man = json.loads((ROOT / 'corpus/manifest.json').read_text())['accepted']
    stars = {x['full_name'].replace('/', '__'): x.get('stars_gh') for x in man}
    repos = list(stars)
    with mp.get_context('fork').Pool(8) as pool:
        parts = pool.map(scan, repos, chunksize=2)
    (OUT / 'scan.json').write_text(json.dumps(parts, indent=1) + '\n')

    bands = {'0': lambda s: s == 0, '1-9': lambda s: 1 <= s <= 9, '10+': lambda s: s >= 10}
    denom = {b: 0 for b in bands}
    denom_all = 0
    for p in parts:
        if p['has_handler']:
            denom_all += 1
            for b, f in bands.items():
                if f(stars[p['repo']]):
                    denom[b] += 1
    kinds = HIGH + ['open']
    stats = {}
    for k in kinds:
        stats[k] = {'sites': 0, 'repos': 0, 'bands': {b: {'sites': 0, 'repos': 0} for b in bands}}
    any_high = set()
    for p in parts:
        b = next(b for b, f in bands.items() if f(stars[p['repo']]))
        for k, n in p['counts'].items():
            if k not in stats or n <= 0:
                continue
            stats[k]['sites'] += n
            stats[k]['repos'] += 1
            stats[k]['bands'][b]['sites'] += n
            stats[k]['bands'][b]['repos'] += 1
            if k != 'open':
                any_high.add(p['repo'])
    out = {'handlers_repos': denom_all, 'handlers_bands': denom,
           'kinds': stats, 'any_high_repos': len(any_high)}
    (OUT / 'summary.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({'handlers_repos': denom_all, 'handlers_bands': denom,
                      'any_high_repos': len(any_high)}, indent=2))


if __name__ == '__main__':
    main()
