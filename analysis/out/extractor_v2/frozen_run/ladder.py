"""Compute the cumulative dependency-form ladder and leave-one-out tables
from the dumped v2.1 records. No extractor involvement, no stitched data.

Rungs (cumulative, per instruction):
  L0  bare Depends(...)/Security(...) parameter default (checks3 rule)
  L1  + inline Annotated[..., Depends(...)] + module-qualified default params
  L2  + alias Annotated (name defined elsewhere, same file or imported)
  L3  + route decorator dependencies + add_api_route dependencies
  L4  + APIRouter(dependencies=) + include_router(dependencies=) + FastAPI(dependencies=)
  L5  + sub-dependencies (transitive) = full v2.1

Leave-one-out removes one form group from L5 at a time.
"""
import argparse, gzip, json
from pathlib import Path

DIRECT = {'default_param', 'inline_annotated', 'alias_annotated', 'route_decorator', 'add_api_route'}
INHERITED = {'router', 'include_router', 'app'}

# form keys
F_L0 = 'L0_bare'
F_L1M = 'L1_module_default'
F_L1I = 'L1_inline_annotated'
F_L2 = 'L2_alias_annotated'
F_L3 = 'L3_decorator_add_api_route'
F_L4 = 'L4_router_include_app'
F_L5 = 'L5_transitive'
F_OTHER = 'other'

RUNGS = ['L0', 'L1', 'L2', 'L3', 'L4', 'L5']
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


def edge_forms(rec):
    """name -> set of ladder form keys for one handler."""
    out = {}
    bare = rec.get('bare', {}) or {}
    for name, e in rec.get('edges', {}).items():
        atts = set(e.get('atts', []))
        f = set()
        if 'default_param' in atts:
            f.add(F_L0 if name in bare else F_L1M)
        if 'inline_annotated' in atts:
            f.add(F_L1I)
        if 'alias_annotated' in atts:
            f.add(F_L2)
        if atts & {'route_decorator', 'add_api_route'}:
            f.add(F_L3)
        if atts & INHERITED:
            f.add(F_L4)
        if 'transitive' in atts:
            f.add(F_L5)
        if atts <= {'other'} or not f:
            f.add(F_OTHER)
        out[name] = f
    # checks3 bare edges the record may not carry
    for name in bare:
        out.setdefault(name, set()).add(F_L0)
    return out


def edge_sync(rec, name, bare_only=False):
    b = rec.get('bare', {}) or {}
    if bare_only:
        return b.get(name) is False
    e = rec.get('edges', {}).get(name)
    if e is not None:
        # the record knows this provider; unknown asyncness is not sync
        return e.get('is_async') is False
    return b.get(name) is False


def measure(records, forms_allowed, bare_only=False):
    handlers = len(records)
    with_dep = 0
    edges = 0
    direct = 0
    async_total = 0
    async_exposed = 0
    for rec in records:
        forms = edge_forms(rec)
        visible = [n for n, f in forms.items() if f & forms_allowed]
        if visible:
            with_dep += 1
        edges += len(visible)
        for n in visible:
            atts = set(rec.get('edges', {}).get(n, {}).get('atts', []))
            if n in (rec.get('bare') or {}):
                atts = atts | {'default_param'}
            if atts & DIRECT:
                direct += 1
        if rec.get('is_async'):
            async_total += 1
            if any(edge_sync(rec, n, bare_only) for n in visible):
                async_exposed += 1
    return {
        'handlers': handlers,
        'handlers_with_dep': with_dep,
        'zero_dep_pct': round(100 * (handlers - with_dep) / handlers, 4) if handlers else 0,
        'edges_seen': edges,
        'direct_edges': direct,
        'async_handlers': async_total,
        'async_exposed': async_exposed,
        'async_exposed_pct': round(100 * async_exposed / async_total, 4) if async_total else 0,
    }


def load(path):
    recs = []
    with gzip.open(path, 'rt', encoding='utf-8') as fh:
        for line in fh:
            recs.append(json.loads(line))
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['primary', 'sensitivity'], required=True)
    ap.add_argument('--out', default='')
    a = ap.parse_args()
    base = Path('analysis/out/extractor_v2/frozen_run')
    recs = load(base / f'records_v21_{a.mode}.jsonl.gz')

    rungs = {}
    for r in RUNGS:
        rungs[r] = measure(recs, RUNG_FORMS[r])

    loo = {}
    full = RUNG_FORMS['L5']
    for label, drop in LOO_GROUPS:
        loo[label] = measure(recs, full - drop)

    form_edges = {}
    for rec in recs:
        for name, f in edge_forms(rec).items():
            for k in f:
                form_edges[k] = form_edges.get(k, 0) + 1

    out = {'mode': a.mode, 'records': len(recs), 'rungs': rungs,
           'leave_one_out_from_L5': loo,
           'l0_checks3_resolution': measure(recs, {F_L0}, bare_only=True),
           'edges_by_form': form_edges}
    text = json.dumps(out, indent=2)
    if a.out:
        Path(a.out).write_text(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
