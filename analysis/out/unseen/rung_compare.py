"""L0-L5 rung comparison on the 24 T apps (no analyzer change)."""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

U = Path('analysis/out/unseen')
APPS = Path('/home/zain_khan/Documents/fastapi/unseen/apps')
INST = re.compile(r'([A-Za-z_][\w.]*) object at 0x[0-9a-f]+')
BUILTIN = {'/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc'}
RUNGS = {
    'L0': {'default_param'},
    'L1': {'default_param', 'inline_annotated'},
    'L2': {'default_param', 'inline_annotated', 'alias_annotated'},
    'L3': {'default_param', 'inline_annotated', 'alias_annotated',
           'route_decorator', 'add_api_route'},
    'L4': {'default_param', 'inline_annotated', 'alias_annotated',
           'route_decorator', 'add_api_route', 'router', 'include_router', 'app'},
    'L5': {'default_param', 'inline_annotated', 'alias_annotated',
           'route_decorator', 'add_api_route', 'router', 'include_router',
           'app', 'transitive'},
}


def name_of(q):
    m = INST.search(q)
    if m:
        return m.group(1).rsplit('.', 1)[-1]
    return q.rsplit('.', 1)[-1]


def route_key(r):
    ms = [m for m in r.get('methods', []) if m != 'HEAD']
    return (r.get('path', ''), tuple(sorted(ms)))


def rpair(repo, p):
    final = name_of(p.get('qualified', ''))
    f = p.get('file') or ''
    try:
        rel = Path(f).resolve().relative_to((APPS / repo / 'repo').resolve()).as_posix()
    except Exception:
        rel = None
    return ('EXT', final) if rel is None else ('LOCAL', rel, p.get('line', 0), final)


def apair(p):
    final = name_of(p.get('qualified', ''))
    f = p.get('file') or ''
    if not f or f.startswith('<'):
        return ('UNRES' if f == '<unresolved>' else 'EXT', final)
    return ('LOCAL', f, p.get('line', 0), final)


def main():
    rows = []
    for cell in ['T_B0', 'T_B1_9', 'T_B10']:
        prog = json.loads((U / 'results' / cell / 'progress.json').read_text())
        for repo in prog['successes']:
            rt = json.loads((U / 'results' / cell / f'{repo}.json').read_text())
            ap = json.loads((U / 'analyzer_v21' / cell / f'{repo}.json').read_text())
            R = [r for r in rt['routes'] if r['path'] not in BUILTIN and route_key(r)[1]]
            A = [r for r in ap['routes'] if route_key(r)[1] and route_key(r)[1] != ('WEBSOCKET',)]
            amap = defaultdict(list)
            for a in A:
                amap[route_key(a)].append(a)
            for r in R:
                al = amap.get(route_key(r), [])
                if not al:
                    continue
                a = al[0]
                rows.append((repo, r, a))

    out = {}
    for rung, forms in RUNGS.items():
        r_tp = r_fp = r_fn = r_tn = 0
        p_tp = p_fn = p_fp = 0
        an_routes_with = 0
        rt_routes_with = 0
        for repo, r, a in rows:
            rp = {rpair(repo, p) for p in r.get('providers', [])}
            ap_ = {apair(p) for p in a.get('providers', [])
                   if p.get('attached') in forms}
            r_has = bool(rp)
            a_has = bool(ap_)
            rt_routes_with += r_has
            an_routes_with += a_has
            r_tp += r_has and a_has
            r_fp += a_has and not r_has
            r_fn += r_has and not a_has
            r_tn += not r_has and not a_has
            p_tp += len(rp & ap_)
            p_fn += len(rp - ap_)
            p_fp += len(ap_ - rp)
        out[rung] = {
            'routes_total': len(rows),
            'runtime_routes_with_dep': rt_routes_with,
            'analyzer_routes_with_dep': an_routes_with,
            'route_tp': r_tp, 'route_fp': r_fp, 'route_fn': r_fn, 'route_tn': r_tn,
            'route_recall': round(100 * r_tp / (r_tp + r_fn), 4) if r_tp + r_fn else 0,
            'route_precision': round(100 * r_tp / (r_tp + r_fp), 4) if r_tp + r_fp else 0,
            'pair_tp': p_tp, 'pair_fn': p_fn, 'pair_fp': p_fp,
            'pair_recall': round(100 * p_tp / (p_tp + p_fn), 4) if p_tp + p_fn else 0,
            'pair_precision': round(100 * p_tp / (p_tp + p_fp), 4) if p_tp + p_fp else 0,
        }
    (U / 'rung_comparison.json').write_text(json.dumps(out, indent=1) + '\n')

    lines = ['# L0-L5 against the runtime key on the 24 T apps\n',
             'No analyzer change. Each rung filters the analyzer provider set by '
             'its `attached` form: L0 default parameter, L1 adds inline '
             '`Annotated`, L2 alias `Annotated`, L3 decorator/`add_api_route`, '
             'L4 router/include/app, L5 adds transitive. Analyzer `default_param` '
             'also includes module-qualified defaults, so this L0 is slightly '
             'wider than the study L0. Matched routes only; route-level positive '
             'means at least one dependency; pair key is file + line + final '
             'name, external by final name. Post hoc: instance names normalised.\n',
             '| Rung | Routes with deps (runtime) | Routes with deps (analyzer) | Route TP | Route FP | Route FN | Route recall | Route precision | Pair TP | Pair FN | Pair FP | Pair recall | Pair precision |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for rung in ['L0', 'L1', 'L2', 'L3', 'L4', 'L5']:
        x = out[rung]
        lines.append(f"| {rung} | {x['runtime_routes_with_dep']} | {x['analyzer_routes_with_dep']} "
                     f"| {x['route_tp']} | {x['route_fp']} | {x['route_fn']} "
                     f"| {x['route_recall']:.2f}% | {x['route_precision']:.2f}% "
                     f"| {x['pair_tp']} | {x['pair_fn']} | {x['pair_fp']} "
                     f"| {x['pair_recall']:.2f}% | {x['pair_precision']:.2f}% |")
    lines.append('')
    a, b = out['L0'], out['L5']
    lines.append(f"L5 minus L0: route recall {b['route_recall'] - a['route_recall']:+.2f} points, "
                 f"route precision {b['route_precision'] - a['route_precision']:+.2f}, "
                 f"pair recall {b['pair_recall'] - a['pair_recall']:+.2f}, "
                 f"pair precision {b['pair_precision'] - a['pair_precision']:+.2f}.")
    (U / 'rung_comparison.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
