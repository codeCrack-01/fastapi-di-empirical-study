"""Checks 5, item 4: the 116 absent providers and the resolved-name ladder fix.

Read-only over the v2.1 primary records and checks4_data.json.
"""
import ast
import gzip
import importlib.util
import json
import multiprocessing as mp
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path('analysis/out/extractor_v2')
FR = BASE / 'frozen_run'
SRC = Path('study_repos/corpus').resolve()
spec = importlib.util.spec_from_file_location('v', BASE / 'v2_1_extract.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def load_src(rel, root):
    try:
        return ast.parse((root / rel).read_text(encoding='utf-8', errors='replace'))
    except Exception:
        return None


def parents_of(tree):
    parents = {}
    def walk(n, p):
        parents[n] = p
        for c in ast.iter_child_nodes(n):
            walk(c, n)
    if tree is not None:
        walk(tree, None)
    return parents


def params(fn):
    return {a.arg for a in (list(fn.args.posonlyargs) + list(fn.args.args) +
                            list(fn.args.kwonlyargs))}


def is_param_anywhere(fn, parents, name):
    cur = fn
    while cur is not None:
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)) and name in params(cur):
            return True
        cur = parents.get(cur)
    return False


def enclosing_assign(fn, parents, name):
    cur = parents.get(fn)
    while cur is not None:
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for n in ast.walk(cur):
                if isinstance(n, (ast.Assign, ast.AnnAssign)):
                    targets = n.targets if isinstance(n, ast.Assign) else [n.target]
                    for t in targets:
                        if isinstance(t, ast.Name) and t.id == name:
                            return n.value
        cur = parents.get(cur)
    return None


def reason_worker(task):
    repo, rows = task
    mods = v.parse(SRC / repo)
    out = []
    cache = {}
    for row in rows:
        rel = row['file']
        if rel not in cache:
            tree = load_src(rel, SRC / repo)
            parents = parents_of(tree)
            allf = {n.name: n for n in ast.walk(tree)
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))} if tree else {}
            cache[rel] = (tree, parents, allf)
        tree, parents, allf = cache[rel]
        if tree is None:
            out.append((row['repo'], row['file'], row['line'], row['name'], 'other'))
            continue
        fn = next((n for n in ast.walk(tree)
                   if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and n.lineno == row['line']), None)
        if fn is None:
            call = next((n for n in ast.walk(tree) if isinstance(n, ast.Call)
                         and getattr(n, 'lineno', -1) == row['line']
                         and v.call_name(n.func).split('.')[-1] in
                         {'add_api_route', 'APIRoute'}), None)
            ep = None
            if call is not None:
                if len(call.args) > 1 and isinstance(call.args[1], ast.Name):
                    ep = call.args[1].id
                else:
                    for k in call.keywords:
                        if k.arg == 'endpoint' and isinstance(k.value, ast.Name):
                            ep = k.value.id
            fn = allf.get(ep) if ep else None
            if fn is None:
                out.append((row['repo'], row['file'], row['line'], row['name'],
                            'other'))
                continue
        val = enclosing_assign(fn, parents, row['name'])
        if is_param_anywhere(fn, parents, row['name']):
            reason = 'factory parameter'
        elif row['name'] in allf:
            reason = 'nested function'
        elif val is not None:
            reason = ('factory-local variable assigned from a call'
                      if isinstance(val, ast.Call) else 'factory-local variable')
        else:
            reason = 'other'
        out.append((row['repo'], row['file'], row['line'], row['name'], reason))
    return out


def resolve_worker(task):
    repo, items = task
    mods = v.parse(SRC / repo)
    res = v.Resolver(mods)
    out = []
    for idx, rec in items:
        mod = mods.get(rec['file'])
        names = set()
        if mod is not None:
            for name in rec.get('bare', {}):
                p = v.provider_from_expr(ast.Name(id=name, ctx=ast.Load()), mod, res)
                q = (p or {}).get('qualified', '')
                names.add(q.rsplit('.', 1)[-1] if q else '')
        else:
            names = {''}
        out.append((idx, sorted(names)))
    return out


def main():
    recs = [json.loads(l) for l in
            gzip.open(FR / 'records_v21_primary.jsonl.gz', 'rt')]
    c4 = json.loads((FR / 'checks4_data.json').read_text())
    absent = [r for r in c4['rows'] if r['status'] == 'no provider recorded']

    tasks = defaultdict(list)
    for r in absent:
        tasks[r['repo']].append(r)
    with mp.get_context('fork').Pool(8) as pool:
        parts = pool.map(reason_worker, list(tasks.items()), chunksize=1)
    reasons = [x for p in parts for x in p]
    rc = Counter(x[4] for x in reasons)

    # resolved-name ladder
    rtasks = defaultdict(list)
    for i, r in enumerate(recs):
        if r.get('bare'):
            rtasks[r['repo']].append((i, r))
    with mp.get_context('fork').Pool(8) as pool:
        rparts = pool.map(resolve_worker, list(rtasks.items()), chunksize=1)
    resolved = {}
    for part in rparts:
        for idx, names in part:
            resolved[idx] = names

    old_l0_edges = 0
    new_l0_edges = 0
    old_l0_handlers = 0
    new_l0_handlers = 0
    old_l5_edges = new_l5_edges = 0
    old_l5_handlers = new_l5_handlers = 0
    for i, r in enumerate(recs):
        rec_edges = set(r['edges'])
        bare = set(r.get('bare', {}))
        rn = set(resolved.get(i, [])) if bare else set()
        old_l0 = bare
        new_l0 = rn
        old_l5 = rec_edges | bare
        new_l5 = rec_edges | rn
        old_l0_edges += len(old_l0)
        new_l0_edges += len(new_l0)
        old_l5_edges += len(old_l5)
        new_l5_edges += len(new_l5)
        old_l0_handlers += bool(old_l0)
        new_l0_handlers += bool(new_l0)
        old_l5_handlers += bool(old_l5)
        new_l5_handlers += bool(new_l5)

    data = {
        'absent_total': len(absent),
        'absent_reasons': dict(rc),
        'absent_examples': {},
        'ladder': {
            'L0_edges_old': old_l0_edges,
            'L0_edges_new': new_l0_edges,
            'L0_delta': new_l0_edges - old_l0_edges,
            'L0_handlers_old': old_l0_handlers,
            'L0_handlers_new': new_l0_handlers,
            'L5_edges_old': old_l5_edges,
            'L5_edges_new': new_l5_edges,
            'L5_delta': new_l5_edges - old_l5_edges,
            'L5_handlers_old': old_l5_handlers,
            'L5_handlers_new': new_l5_handlers,
        },
    }
    byr = defaultdict(list)
    for x in reasons:
        byr[x[4]].append({'repo': x[0], 'file': x[1], 'line': x[2], 'name': x[3]})
    for k, rows in byr.items():
        rows.sort(key=lambda x: (x['repo'], x['file'], x['line']))
        data['absent_examples'][k] = rows[:10]

    (FR / 'checks5_resolve.json').write_text(json.dumps(data, indent=1) + '\n')
    print(json.dumps({k: data[k] for k in ['absent_total', 'absent_reasons',
                                           'ladder']}, indent=2))


if __name__ == '__main__':
    main()
