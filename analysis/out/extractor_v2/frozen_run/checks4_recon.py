"""Checks4 reconciliation on v2.1 primary records.

1. Classify the 2,241 L0 AST bare edges that have no same-name v2.1 edge.
2. Recompute the direct and sub-dependency totals under one edge identity.

Writes analysis/out/extractor_v2/frozen_run/checks4_data.json.
No extractor change.
"""
import ast
import gzip
import importlib.util
import json
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path('analysis/out/extractor_v2')
FR = BASE / 'frozen_run'
SRC = Path('study_repos/corpus').resolve()

spec = importlib.util.spec_from_file_location('v', BASE / 'v2_1_extract.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

DIRECT_ATTS = {'default_param', 'inline_annotated', 'alias_annotated',
               'route_decorator', 'add_api_route'}
FORM_DIRECT = {'L0_bare', 'L1_module_default', 'L1_inline_annotated',
               'L2_alias_annotated', 'L3_decorator_add_api_route'}


def terminal(expr, mod, res, seen=None):
    seen = seen or set()
    if isinstance(expr, ast.Name):
        key = (mod.rel, expr.id)
        if key in seen:
            return 'unresolved', expr.id
        seen.add(key)
        r = res.resolve_name(expr.id, mod)
        if r['kind'] == 'assign':
            return terminal(r['expr'], r['mod'], res, seen)
        if r['kind'] == 'function':
            return 'function', r['name']
        if r['kind'] == 'class':
            return 'class', r['name']
        if r['kind'] == 'external':
            return 'external', r['external']
        return 'unresolved', expr.id
    if isinstance(expr, ast.Call):
        return 'call', v.call_name(expr.func)
    if isinstance(expr, ast.Attribute):
        return 'attribute', v.dotted(expr)
    if isinstance(expr, ast.Lambda):
        return 'lambda', ''
    if isinstance(expr, ast.Subscript):
        return 'subscript', ''
    return 'other', type(expr).__name__


def edge_forms(rec):
    out = {}
    bare = rec.get('bare', {}) or {}
    for name, e in rec.get('edges', {}).items():
        atts = set(e.get('atts', []))
        f = set()
        if 'default_param' in atts:
            f.add('L0_bare' if name in bare else 'L1_module_default')
        if 'inline_annotated' in atts:
            f.add('L1_inline_annotated')
        if 'alias_annotated' in atts:
            f.add('L2_alias_annotated')
        if atts & {'route_decorator', 'add_api_route'}:
            f.add('L3_decorator_add_api_route')
        if atts & {'router', 'include_router', 'app'}:
            f.add('L4_router_include_app')
        if 'transitive' in atts:
            f.add('L5_transitive')
        if not f:
            f.add('other')
        out[name] = f
    for name in bare:
        out.setdefault(name, set()).add('L0_bare')
    return out


def main():
    recs = [json.loads(l) for l in
            gzip.open(FR / 'records_v21_primary.jsonl.gz', 'rt')]

    # ---------- task 2: form totals under final-name identity ----------
    direct = transitive_any = transitive_only = bare_only_edges = 0
    direct_record_atts = forced_default = 0
    for rec in recs:
        forms = edge_forms(rec)
        for name, f in forms.items():
            in_record = name in rec.get('edges', {})
            if 'L0_bare' in f:
                if not in_record:
                    bare_only_edges += 1
                elif 'default_param' not in set(rec['edges'][name].get('atts', [])):
                    forced_default += 1
            if in_record and set(rec['edges'][name].get('atts', [])) & DIRECT_ATTS:
                direct_record_atts += 1
            if 'L5_transitive' in f:
                transitive_any += 1
                if not (f - {'L5_transitive'}):
                    transitive_only += 1
            if f & FORM_DIRECT:
                direct += 1
    totals = {
        'edges_L5': sum(len(edge_forms(r)) for r in recs),
        'direct': direct,
        'direct_record_atts': direct_record_atts,
        'forced_default_union': forced_default,
        'bare_only_edges': bare_only_edges,
        'transitive_any': transitive_any,
        'transitive_only': transitive_only,
        'transitive_multi_form': transitive_any - transitive_only,
    }
    assert direct == direct_record_atts + forced_default + bare_only_edges

    # ---------- task 1: classify bare-only edges ----------
    byrepo = defaultdict(list)
    for rec in recs:
        miss = [n for n in rec.get('bare', {}) if n not in rec.get('edges', {})]
        if miss:
            byrepo[rec['repo']].append((rec, miss))

    rows = []
    for repo, items in byrepo.items():
        try:
            mods = v.parse(SRC / repo)
        except Exception:
            mods = None
        res = v.Resolver(mods) if mods else None
        for rec, miss in items:
            mod = mods.get(rec['file']) if mods else None
            for name in miss:
                if mod is None:
                    form, detail, q, status = 'file not parsed', '', '', 'no provider'
                else:
                    r = res.resolve_name(name, mod)
                    expr = r.get('expr')
                    if r['kind'] == 'assign':
                        form, detail = terminal(expr, r['mod'], res)
                    elif r['kind'] in {'function', 'class'}:
                        form, detail = r['kind'], r['name']
                    elif r['kind'] == 'external':
                        form, detail = 'external name', r.get('external', '')
                    else:
                        form, detail = 'unresolved name', name
                    p = v.provider_from_expr(ast.Name(id=name), mod, res)
                    q = (p or {}).get('qualified', '')
                    qn = q.rsplit('.', 1)[-1] if q else ''
                    if qn and qn != name and qn in rec['edges']:
                        status = 'recorded under resolved name'
                    elif '' in rec['edges']:
                        status = 'recorded only as unnamed'
                    else:
                        status = 'no provider recorded'
                rows.append({'repo': repo, 'file': rec['file'], 'line': rec['line'],
                             'endpoint': rec['endpoint'], 'name': name,
                             'form': form, 'detail': detail, 'resolved': q,
                             'status': status})

    forms = Counter(r['form'] for r in rows)
    status = Counter(r['status'] for r in rows)
    cross = Counter((r['form'], r['status']) for r in rows)
    data = {
        'bare_only_total': len(rows),
        'task1_forms': dict(forms),
        'task1_status': dict(status),
        'task1_cross': {f'{k[0]} | {k[1]}': c for k, c in cross.items()},
        'task2_totals': totals,
        'rows': rows,
    }
    (FR / 'checks4_data.json').write_text(json.dumps(data, indent=2) + '\n')
    print(json.dumps({k: data[k] for k in
                      ['bare_only_total', 'task1_forms', 'task1_status',
                       'task2_totals']}, indent=2))


if __name__ == '__main__':
    main()
