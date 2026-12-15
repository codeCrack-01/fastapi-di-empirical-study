"""AST scan for the amended D2 g3 definition over the 703 eligible pool.

g3 = at least one route decorator (get/post/put/delete/patch/api_route/
websocket), or an include_router/add_api_route call inside a function body.
"""
import ast
import json
import multiprocessing as mp
import random
from pathlib import Path

SRC = Path('study_repos/corpus').resolve()
BASE = Path('analysis/out/unseen')
ROUTE_ATTRS = {'get', 'post', 'put', 'delete', 'patch', 'api_route', 'websocket'}
NESTED_CALLS = {'include_router', 'add_api_route'}
SKIP = {'.git', 'venv', '.venv', '__pycache__', 'node_modules', '.tox', 'build',
        'dist', 'site-packages'}


def parents_of(tree):
    p = {}
    def walk(n, par):
        p[n] = par
        for c in ast.iter_child_nodes(n):
            walk(c, n)
    walk(tree, None)
    return p


def has_route_decorator(tree):
    for n in ast.walk(tree):
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for d in n.decorator_list:
            target = d.func if isinstance(d, ast.Call) else d
            if isinstance(target, ast.Attribute) and target.attr in ROUTE_ATTRS:
                return True
            if isinstance(target, ast.Name) and target.id in ROUTE_ATTRS:
                return True
    return False


def has_nested_registration(tree):
    parents = parents_of(tree)
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        fn = n.func
        name = None
        if isinstance(fn, ast.Attribute):
            name = fn.attr
        elif isinstance(fn, ast.Name):
            name = fn.id
        if name not in NESTED_CALLS:
            continue
        cur = parents.get(n)
        while cur is not None:
            if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
                return True
            cur = parents.get(cur)
    return False


def scan(stem):
    root = SRC / stem
    dec = nest = False
    for p in root.rglob('*.py'):
        if any(part in SKIP for part in p.parts):
            continue
        try:
            tree = ast.parse(p.read_text(encoding='utf-8', errors='replace'))
        except Exception:
            continue
        if not dec and has_route_decorator(tree):
            dec = True
        if not nest and has_nested_registration(tree):
            nest = True
        if dec and nest:
            break
    return {'repo': stem, 'route_decorator': dec, 'nested_registration': nest,
            'g3_new': dec or nest}


def main():
    rows = [r for r in json.loads((BASE / 'scan.json').read_text())['rows']
            if r['eligible'] and r['pool']]
    stems = [r['repo'] for r in rows]
    with mp.get_context('fork').Pool(8) as pool:
        parts = pool.map(scan, stems, chunksize=4)
    by = {p['repo']: p for p in parts}
    dec = sum(1 for p in parts if p['route_decorator'])
    nest = sum(1 for p in parts if p['nested_registration'])
    both = sum(1 for p in parts if p['route_decorator'] and p['nested_registration'])
    match = [p['repo'] for p in parts if p['g3_new']]

    used = []
    for cell in ('D2_g1', 'D2_g2', 'D2_g4'):
        f = BASE / 'results' / cell / 'progress.json'
        if f.is_file():
            used += json.loads(f.read_text()).get('successes', [])
    used = sorted(set(used))
    candidates = sorted(r for r in match if r not in set(used))
    rng = random.Random(11)
    rng.shuffle(candidates)

    (BASE / 'g3_new_scan.json').write_text(json.dumps({
        'route_decorator': dec, 'nested_registration': nest, 'both': both,
        'g3_new_total': len(match), 'matched': match, 'used_picks': used,
        'candidates_after_exclusion': len(candidates),
    }, indent=1) + '\n')
    (BASE / 'd2_g3_new.json').write_text(json.dumps({'g3': candidates}, indent=1) + '\n')
    print(json.dumps({
        'route_decorator': dec, 'nested_registration': nest, 'both': both,
        'new_g3_total': len(match), 'used_picks': len(used),
        'new_g3_after_exclusion': len(candidates),
        'first_candidates': candidates[:5],
    }, indent=2))


if __name__ == '__main__':
    main()
