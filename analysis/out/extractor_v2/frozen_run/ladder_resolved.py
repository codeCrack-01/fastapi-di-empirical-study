"""Rebuild the full ladder with resolved L0 names (checks5 identity fix).

Read-only over v2.1 primary records. Resolves each bare AST name through the
same import/assignment chain as v2.1, then recomputes L0-L5 and the
leave-one-out table with one edge identity: (handler, provider final name).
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

F_L0, F_L1M, F_L1I = 'L0_bare', 'L1_module_default', 'L1_inline_annotated'
F_L2, F_L3, F_L4, F_L5, F_OTHER = ('L2_alias', 'L3_decorator', 'L4_router',
                                  'L5_transitive', 'other')
DIRECT = {F_L0, F_L1M, F_L1I, F_L2, F_L3}
INHERITED = {F_L4}
RUNG_FORMS = {
    'L0': {F_L0},
    'L1': {F_L0, F_L1M, F_L1I},
    'L2': {F_L0, F_L1M, F_L1I, F_L2},
    'L3': {F_L0, F_L1M, F_L1I, F_L2, F_L3},
    'L4': {F_L0, F_L1M, F_L1I, F_L2, F_L3, F_L4},
    'L5': {F_L0, F_L1M, F_L1I, F_L2, F_L3, F_L4, F_L5, F_OTHER},
}
LOO_GROUPS = [
    ('inline_annotated', {F_L1I}),
    ('alias_annotated', {F_L2}),
    ('decorator_add_api_route', {F_L3}),
    ('router_include_app', {F_L4}),
    ('sub_dependencies', {F_L5}),
]


def resolve_worker(task):
    repo, items = task
    mods = v.parse(SRC / repo)
    res = v.Resolver(mods)
    out = []
    for idx, rec in items:
        mod = mods.get(rec['file'])
        rows = []
        if mod is not None:
            for name in rec.get('bare', {}):
                p = v.provider_from_expr(ast.Name(id=name, ctx=ast.Load()), mod, res)
                q = (p or {}).get('qualified', '')
                nm = q.rsplit('.', 1)[-1] if q else ''
                ia = (p or {}).get('is_async')
                rows.append((nm, ia))
        out.append((idx, rows))
    return out


def build_edges(rec, resolved):
    edges = {}
    resolved_names = {nm for nm, _ in resolved}
    bare = set(rec.get('bare', {}))
    for name, e in rec.get('edges', {}).items():
        atts = set(e.get('atts', []))
        f = set()
        if 'default_param' in atts:
            f.add(F_L0 if name in resolved_names else F_L1M)
        if 'inline_annotated' in atts:
            f.add(F_L1I)
        if 'alias_annotated' in atts:
            f.add(F_L2)
        if atts & {'route_decorator', 'add_api_route'}:
            f.add(F_L3)
        if atts & {'router', 'include_router', 'app'}:
            f.add(F_L4)
        if 'transitive' in atts:
            f.add(F_L5)
        if not f:
            f.add(F_OTHER)
        edges[name] = {'forms': f, 'is_async': e.get('is_async')}
    for nm, ia in resolved:
        e = edges.setdefault(nm, {'forms': set(), 'is_async': ia})
        e['forms'].add(F_L0)
        if e['is_async'] is None and ia is not None:
            e['is_async'] = ia
    return edges


def split_of(forms):
    if forms & DIRECT:
        return 'direct'
    if forms & INHERITED:
        return 'inherited'
    if F_L5 in forms:
        return 'sub'
    return 'other'


def measure(recs):
    handlers = len(recs)
    with_dep = edges_n = async_total = exposed = 0
    split = Counter()
    for rec in recs:
        edges = rec['_edges']
        visible = {n: e for n, e in edges.items() if e['forms']}
        if visible:
            with_dep += 1
        edges_n += len(visible)
        for e in visible.values():
            split[split_of(e['forms'])] += 1
        if rec['is_async']:
            async_total += 1
            if any(e['is_async'] is False for e in visible.values()):
                exposed += 1
    return {
        'handlers': handlers,
        'handlers_with_dep': with_dep,
        'edges_seen': edges_n,
        'async_handlers': async_total,
        'async_exposed': exposed,
        'async_exposed_pct': round(100 * exposed / async_total, 4) if async_total else 0,
        'split': {k: split.get(k, 0) for k in ('direct', 'inherited', 'sub', 'other')},
    }


def main():
    recs = [json.loads(l) for l in
            gzip.open(FR / 'records_v21_primary.jsonl.gz', 'rt')]
    tasks = defaultdict(list)
    for i, r in enumerate(recs):
        if r.get('bare'):
            tasks[r['repo']].append((i, r))
    with mp.get_context('fork').Pool(8) as pool:
        parts = pool.map(resolve_worker, list(tasks.items()), chunksize=1)
    resolved = {}
    for part in parts:
        for idx, rows in part:
            resolved[idx] = rows

    recs2 = []
    for i, r in enumerate(recs):
        recs2.append({'is_async': r['is_async'],
                      '_edges': build_edges(r, resolved.get(i, []))})

    # measure over the filtered records; handlers without visible edges still
    # count in the denominator
    def rung_measure(forms):
        out = []
        for rec in recs2:
            out.append({'is_async': rec['is_async'],
                        '_edges': {n: e for n, e in rec['_edges'].items()
                                   if e['forms'] & forms}})
        return measure(out)

    rungs = {name: rung_measure(forms) for name, forms in RUNG_FORMS.items()}
    loo = {}
    for label, drop in LOO_GROUPS:
        loo[label] = rung_measure(RUNG_FORMS['L5'] - drop)

    data = {'rungs': rungs, 'leave_one_out': loo,
            'records': len(recs)}
    (FR / 'ladder_resolved.json').write_text(json.dumps(data, indent=1) + '\n')
    print(json.dumps({'rungs': rungs,
                      'leave_one_out': {k: {kk: vv for kk, vv in v.items()
                                            if kk != 'split'}
                                        for k, v in loo.items()}}, indent=2))


if __name__ == '__main__':
    main()
