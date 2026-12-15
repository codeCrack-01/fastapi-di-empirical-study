"""Amended D2 g3 (option 2): nested registration, by AST.

Match when either:
  (a) an include_router or add_api_route call sits inside a function body, or
  (b) a route-decorated function is itself defined inside another function.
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


def is_route_decorated(fn):
    for d in fn.decorator_list:
        target = d.func if isinstance(d, ast.Call) else d
        if isinstance(target, ast.Attribute) and target.attr in ROUTE_ATTRS:
            return True
        if isinstance(target, ast.Name) and target.id in ROUTE_ATTRS:
            return True
    return False


def scan_tree(tree):
    parents = parents_of(tree)
    call_inside = False
    nested_def = False
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            fn = n.func
            name = fn.attr if isinstance(fn, ast.Attribute) else (
                fn.id if isinstance(fn, ast.Name) else None)
            if name in NESTED_CALLS:
                cur = parents.get(n)
                while cur is not None:
                    if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        call_inside = True
                        break
                    cur = parents.get(cur)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and is_route_decorated(n):
            cur = parents.get(n)
            while cur is not None:
                if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    nested_def = True
                    break
                cur = parents.get(cur)
        if call_inside and nested_def:
            break
    return call_inside, nested_def


def scan(stem):
    root = SRC / stem
    call_inside = nested_def = False
    for p in root.rglob('*.py'):
        if any(part in SKIP for part in p.parts):
            continue
        try:
            tree = ast.parse(p.read_text(encoding='utf-8', errors='replace'))
        except Exception:
            continue
        a, b = scan_tree(tree)
        call_inside = call_inside or a
        nested_def = nested_def or b
        if call_inside and nested_def:
            break
    return {'repo': stem, 'call_inside': call_inside, 'nested_def': nested_def,
            'g3_nested': call_inside or nested_def}


def main():
    rows = [r for r in json.loads((BASE / 'scan.json').read_text())['rows']
            if r['eligible'] and r['pool']]
    old_g3 = {r['repo']: r['g3'] for r in rows}
    with mp.get_context('fork').Pool(8) as pool:
        parts = pool.map(scan, [r['repo'] for r in rows], chunksize=4)
    match = [p['repo'] for p in parts if p['g3_nested']]
    call_only = sum(1 for p in parts if p['call_inside'])
    def_only = sum(1 for p in parts if p['nested_def'])
    both = sum(1 for p in parts if p['call_inside'] and p['nested_def'])
    overlap_old = sum(1 for r in match if old_g3.get(r))
    matched_set = set(match)

    used = []
    for cell in ('D2_g1', 'D2_g2', 'D2_g4'):
        f = BASE / 'results' / cell / 'progress.json'
        if f.is_file():
            used += json.loads(f.read_text()).get('successes', [])
    used = sorted(set(used))
    candidates = sorted(r for r in match if r not in set(used))
    rng = random.Random(11)
    rng.shuffle(candidates)

    out = {'call_inside': call_only, 'nested_def': def_only, 'both': both,
           'g3_nested_total': len(match), 'overlap_with_old_name_rule': overlap_old,
           'old_name_rule_total': sum(1 for r in rows if old_g3.get(r['repo'])),
           'used_picks': used, 'candidates_after_exclusion': len(candidates),
           'matched': match}
    (BASE / 'g3_nested_scan.json').write_text(json.dumps(out, indent=1) + '\n')
    (BASE / 'd2_g3_nested.json').write_text(json.dumps({'g3': candidates}, indent=1) + '\n')
    print(json.dumps({k: out[k] for k in
                      ['call_inside', 'nested_def', 'both', 'g3_nested_total',
                       'overlap_with_old_name_rule', 'old_name_rule_total',
                       'candidates_after_exclusion']}, indent=2))


if __name__ == '__main__':
    main()
