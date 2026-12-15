"""Compare frozen analyzer v2.1 with runtime answer keys (T and D2).

Post hoc choices after the first comparison:
  - runtime instance names ("<Class object at 0x...>") are normalised;
  - analyzer-only routes are out of scope for precision (v2.1 extracts every
    app in a repo; the runtime key is one app object);
  - strict key (file, line, name) is primary; a loose final-name sensitivity is
    also reported;
  - misses/extra causes are post hoc labels, reported next to the analyzer's
    own reason code when it has one.
"""
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('.').resolve()
U = ROOT / 'analysis/out/unseen'
RUNTIME_APPS = Path('/home/zain_khan/Documents/fastapi/unseen/apps')
BUILTIN = {'/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc'}
BANDS = [('T_B0', '0 stars'), ('T_B1_9', '1-9 stars'), ('T_B10', '10+ stars')]
D2 = [('D2_g1', 'g1'), ('D2_g2', 'g2'), ('D2_g3', 'g3'), ('D2_g4', 'g4')]
INST = re.compile(r'([A-Za-z_][\w.]*) object at 0x[0-9a-f]+')


def name_of(q):
    m = INST.search(q)
    if m:
        return m.group(1).rsplit('.', 1)[-1]
    return q.rsplit('.', 1)[-1]


def route_key(r):
    ms = [m for m in r.get('methods', []) if m != 'HEAD']
    return (r.get('path', ''), tuple(sorted(ms)))


def runtime_pair(repo, p):
    final = name_of(p.get('qualified', ''))
    f = p.get('file') or ''
    try:
        rel = Path(f).resolve().relative_to((RUNTIME_APPS / repo / 'repo').resolve()).as_posix()
    except Exception:
        rel = None
    if rel is None:
        return ('EXT', final)
    return ('LOCAL', rel, p.get('line', 0), final)


def analyzer_pair(p):
    final = name_of(p.get('qualified', ''))
    f = p.get('file') or ''
    if not f or f.startswith('<'):
        tag = 'UNRES' if f == '<unresolved>' else 'EXT'
        return (tag, final)
    return ('LOCAL', f, p.get('line', 0), final)


def label(k):
    if k[0] == 'LOCAL':
        return f'{k[3]} @ {k[1]}:{k[2]}'
    return f'{k[1]} @ {k[0].lower()}'


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(100 * (c - h), 4), round(100 * (c + h), 4))


def compare(cell, repo):
    rt = json.loads((U / 'results' / cell / f'{repo}.json').read_text())
    ap = json.loads((U / 'analyzer_v21' / cell / f'{repo}.json').read_text())
    runtime = [r for r in rt.get('routes', [])
               if r.get('path') not in BUILTIN and route_key(r)[1]]
    ana = [r for r in ap.get('routes', [])
           if route_key(r)[1] and route_key(r)[1] != ('WEBSOCKET',)]
    rmap = defaultdict(list)
    for r in runtime:
        rmap[route_key(r)].append(r)
    amap = defaultdict(list)
    for r in ana:
        amap[route_key(r)].append(r)

    matched = missed_routes = 0
    tp = fn_m = fp_m = fn_u = 0
    ltp = lfn_m = lfp_m = lfn_u = 0
    out_pairs = 0
    misses = []
    extras = []

    for key, rlist in rmap.items():
        alist = amap.get(key, [])
        n = min(len(rlist), len(alist))
        for i in range(n):
            r, a = rlist[i], alist[i]
            rs = {runtime_pair(repo, p) for p in r.get('providers', [])}
            as_ = {analyzer_pair(p) for p in a.get('providers', [])}
            rn = {x[-1] for x in rs}
            an_ = {x[-1] for x in as_}
            tp += len(rs & as_)
            fn_m += len(rs - as_)
            fp_m += len(as_ - rs)
            ltp += len(rn & an_)
            lfn_m += len(rn - an_)
            lfp_m += len(an_ - rn)
            matched += 1
            reason = a.get('reason') or ''
            for x in rs - as_:
                misses.append({'app': repo, 'route': key, 'pair': label(x),
                               'reason': reason,
                               'cause': 'location_mismatch' if x[-1] in an_ else 'provider_absent'})
            for x in as_ - rs:
                extras.append({'app': repo, 'route': key, 'pair': label(x),
                               'reason': reason,
                               'cause': 'location_mismatch' if x[-1] in rn else 'extra_provider'})
        for r in rlist[n:]:
            missed_routes += 1
            rs = {runtime_pair(repo, p) for p in r.get('providers', [])}
            fn_u += len(rs)
            lfn_u += len({x[-1] for x in rs})
            for x in rs:
                misses.append({'app': repo, 'route': key, 'pair': label(x),
                               'reason': 'unmatched_route', 'cause': 'unmatched_route'})
    for key, alist in amap.items():
        n = len(rmap.get(key, []))
        for a in alist[n:]:
            out_pairs += len({analyzer_pair(p) for p in a.get('providers', [])})

    unresolved = [r for r in ana if r.get('unresolved')]
    return {
        'cell': cell, 'repo': repo,
        'runtime_http_routes': len(runtime),
        'analyzer_http_routes': len(ana),
        'routes_matched': matched, 'routes_missed': missed_routes,
        'routes_extra': len(ana) - matched,
        'runtime_pairs': tp + fn_m + fn_u,
        'matched_runtime_pairs': tp + fn_m,
        'tp': tp, 'fn_matched': fn_m, 'fn_unmatched': fn_u, 'fp_matched': fp_m,
        'loose_tp': ltp, 'loose_fn_matched': lfn_m, 'loose_fn_unmatched': lfn_u,
        'loose_fp_matched': lfp_m,
        'out_of_scope_pairs': out_pairs,
        'unresolved_routes': len(unresolved),
        'unresolved_reasons': dict(Counter(r.get('reason', 'other') for r in unresolved)),
        'unresolved_providers': sum(1 for r in ana for p in r.get('providers', [])
                                    if (p.get('file') or '') == '<unresolved>'),
        'misses': misses, 'extras': extras,
    }


def aggregate(rows):
    keys = ['runtime_http_routes', 'analyzer_http_routes', 'routes_matched',
            'routes_missed', 'routes_extra', 'runtime_pairs',
            'matched_runtime_pairs', 'tp', 'fn_matched', 'fn_unmatched',
            'fp_matched', 'loose_tp', 'loose_fn_matched', 'loose_fn_unmatched',
            'loose_fp_matched', 'out_of_scope_pairs', 'unresolved_routes',
            'unresolved_providers']
    out = {k: sum(r[k] for r in rows) for k in keys}
    out['recall_matched'] = round(100 * out['tp'] / out['matched_runtime_pairs'], 4) if out['matched_runtime_pairs'] else 0
    out['recall_all'] = round(100 * out['tp'] / out['runtime_pairs'], 4) if out['runtime_pairs'] else 0
    out['precision'] = round(100 * out['tp'] / (out['tp'] + out['fp_matched']), 4) if (out['tp'] + out['fp_matched']) else 0
    out['recall_matched_ci'] = wilson(out['tp'], out['matched_runtime_pairs'])
    out['recall_all_ci'] = wilson(out['tp'], out['runtime_pairs'])
    out['precision_ci'] = wilson(out['tp'], out['tp'] + out['fp_matched'])
    lr_pairs = out['loose_tp'] + out['loose_fn_matched'] + out['loose_fn_unmatched']
    lr_matched = out['loose_tp'] + out['loose_fn_matched']
    out['loose_recall_matched'] = round(100 * out['loose_tp'] / lr_matched, 4) if lr_matched else 0
    out['loose_recall_all'] = round(100 * out['loose_tp'] / lr_pairs, 4) if lr_pairs else 0
    out['loose_precision'] = round(100 * out['loose_tp'] / (out['loose_tp'] + out['loose_fp_matched']), 4) if (out['loose_tp'] + out['loose_fp_matched']) else 0
    out['loose_recall_all_ci'] = wilson(out['loose_tp'], lr_pairs)
    out['loose_precision_ci'] = wilson(out['loose_tp'], out['loose_tp'] + out['loose_fp_matched'])
    return out


def pct_ci(v, ci, n):
    if n == 0:
        return 'n/a'
    return f'{v:.2f}% ({ci[0]:.2f}-{ci[1]:.2f})'


def strict_row(rows, label_):
    a = aggregate(rows)
    fn_all = a['fn_matched'] + a['fn_unmatched']
    return (f"| {label_} | {a['routes_matched']} | {a['routes_missed']} | {a['tp']} "
            f"| {fn_all} | {a['fp_matched']} | "
            f"{pct_ci(a['recall_matched'], a['recall_matched_ci'], a['matched_runtime_pairs'])} | "
            f"{pct_ci(a['recall_all'], a['recall_all_ci'], a['runtime_pairs'])} | "
            f"{pct_ci(a['precision'], a['precision_ci'], a['tp'] + a['fp_matched'])} | "
            f"{a['unresolved_routes']} |")


def loose_row(rows, label_):
    a = aggregate(rows)
    lr_pairs = a['loose_tp'] + a['loose_fn_matched'] + a['loose_fn_unmatched']
    lr_matched = a['loose_tp'] + a['loose_fn_matched']
    lm = f"{a['loose_recall_matched']:.2f}%" if lr_matched else 'n/a'
    return (f"| {label_} | {a['loose_tp']} | {a['loose_fn_matched']} | {a['loose_fp_matched']} "
            f"| {lm} "
            f"| {pct_ci(a['loose_recall_all'], a['loose_recall_all_ci'], lr_pairs)} "
            f"| {pct_ci(a['loose_precision'], a['loose_precision_ci'], a['loose_tp'] + a['loose_fp_matched'])} |")


def main():
    results = {}
    for cells, name in ((BANDS, 'T'), (D2, 'D2')):
        rows = []
        for cell, lab in cells:
            prog = json.loads((U / 'results' / cell / 'progress.json').read_text())
            for repo in prog.get('successes', []):
                rows.append(compare(cell, repo))
        results[name] = rows

    lines = ['# Analyzer v2.1 against the runtime answer key\n',
             'Frozen `v2_1_extract.py` (tag `extractor-v2.1-frozen`) run once on '
             'each successful app. Strict provider-pair key: definition file, '
             'definition line, provider final name; external providers keyed by '
             'final name. HEAD dropped; FastAPI built-in docs routes and '
             'non-HTTP routes excluded. Wilson 95% intervals.\n',
             'Post hoc choices after the first comparison: runtime instance names '
             'recorded as `<Class object at 0x...>` normalised to the class name; '
             'analyzer-only routes treated as out of scope for precision (v2.1 '
             'extracts every app in a repository, the runtime key is one app); '
             'miss/extra causes are post hoc labels.\n']

    for name, rows in results.items():
        title = 'Batch T' if name == 'T' else 'Batch D2'
        lines.append(f'## {title}: strict key\n')
        lines.append('| Cell | Routes matched | Routes missed | TP | FN (all) | FP (matched) | Recall matched (95% CI) | Recall all runtime (95% CI) | Precision (95% CI) | Unresolved routes |')
        lines.append('|---|---:|---:|---:|---:|---:|---|---|---|---:|')
        if name == 'T':
            for cell, lab in BANDS:
                lines.append(strict_row([r for r in rows if r['cell'] == cell], lab))
        else:
            for cell, lab in D2:
                lines.append(strict_row([r for r in rows if r['cell'] == cell], lab))
        lines.append(strict_row(rows, '**total**'))
        lines.append('')
        lines.append(f'## {title}: loose final-name sensitivity (post hoc)\n')
        lines.append('| Cell | TP | FN (matched) | FP (matched) | Recall matched | Recall all runtime (95% CI) | Precision (95% CI) |')
        lines.append('|---|---:|---:|---:|---|---|---|')
        if name == 'T':
            for cell, lab in BANDS:
                lines.append(loose_row([r for r in rows if r['cell'] == cell], lab))
        else:
            for cell, lab in D2:
                lines.append(loose_row([r for r in rows if r['cell'] == cell], lab))
        lines.append(loose_row(rows, '**total**'))
        lines.append('')

    lines.append('## Out-of-scope analyzer routes and failed comparisons\n')
    lines.append('| Batch | Routes in analyzer only | Their provider pairs | Apps with 0 runtime HTTP routes | Apps with 0 matched routes |')
    lines.append('|---|---:|---:|---:|---:|')
    for name, rows in results.items():
        a = aggregate(rows)
        zero = sum(1 for r in rows if r['runtime_http_routes'] == 0)
        nomatch = sum(1 for r in rows if r['routes_matched'] == 0)
        lines.append(f"| {name} | {a['routes_extra']} | {a['out_of_scope_pairs']} | {zero} | {nomatch} |")
    lines.append('')
    lines.append('Failed comparisons:\n')
    lines.append('| Batch | Cell | App | Runtime HTTP routes | Routes matched | Reason |')
    lines.append('|---|---|---|---:|---:|---|')
    for name, rows in results.items():
        for r in rows:
            if r['runtime_http_routes'] == 0:
                lines.append(f"| {name} | {r['cell']} | {r['repo']} | 0 | 0 | "
                             f"runtime app has no application routes (only built-in docs routes) |")
            elif r['routes_matched'] == 0:
                lines.append(f"| {name} | {r['cell']} | {r['repo']} | "
                             f"{r['runtime_http_routes']} | 0 | no route key matched |")
    lines.append('')
    lines.append('## Analyzer unresolved cases\n')
    lines.append('| Batch | Unresolved routes | Unresolved providers | Reasons |')
    lines.append('|---|---:|---:|---|')
    for name, rows in results.items():
        a = aggregate(rows)
        c = Counter()
        for r in rows:
            c.update(r['unresolved_reasons'])
        lines.append(f"| {name} | {a['unresolved_routes']} | {a['unresolved_providers']} | "
                     f"{', '.join(f'{k} {v}' for k, v in sorted(c.items())) or 'none'} |")
    lines.append('')

    lines.append('## Apps\n')
    lines.append('| Batch | App | Runtime HTTP routes | Analyzer routes | Matched | Missed routes | TP | FN matched | FP matched | Unresolved |')
    lines.append('|---|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    for name, rows in results.items():
        for r in rows:
            lines.append(f"| {name} | {r['repo']} | {r['runtime_http_routes']} "
                         f"| {r['analyzer_http_routes']} | {r['routes_matched']} "
                         f"| {r['routes_missed']} | {r['tp']} | {r['fn_matched']} "
                         f"| {r['fp_matched']} | {r['unresolved_routes']} |")
    lines.append('')

    for name, rows in results.items():
        misses = [(r['repo'], m) for r in rows for m in r['misses']]
        extras = [(r['repo'], x) for r in rows for x in r['extras']]
        cause_m = Counter(m['cause'] for _, m in misses)
        cause_e = Counter(x['cause'] for _, x in extras)
        lines.append(f'## Missed pairs: {name} ({len(misses)}; causes {dict(cause_m)})\n')
        lines.append('| App | Route | Pair | Analyzer reason | Post hoc cause |')
        lines.append('|---|---|---|---|---|')
        for repo, m in misses:
            route = f"{m['route'][0]} [{','.join(m['route'][1])}]"
            lines.append(f"| {repo} | {route} | {m['pair']} | {m['reason'] or 'none'} | {m['cause']} |")
        lines.append('')
        lines.append(f'## Extra pairs on matched routes: {name} ({len(extras)}; causes {dict(cause_e)})\n')
        lines.append('| App | Route | Pair | Analyzer reason | Post hoc cause |')
        lines.append('|---|---|---|---|---|')
        for repo, x in extras:
            route = f"{x['route'][0]} [{','.join(x['route'][1])}]"
            lines.append(f"| {repo} | {route} | {x['pair']} | {x['reason'] or 'none'} | {x['cause']} |")
        lines.append('')

    lines.append('## Post hoc notes\n')
    lines.append('These notes were written after seeing the comparison and are '
                 'labeled post hoc.\n')
    for name, rows in results.items():
        misses = [m for r in rows for m in r['misses']]
        extras = [x for r in rows for x in r['extras']]
        cm = Counter(m['cause'] for m in misses)
        ce = Counter(x['cause'] for x in extras)
        lines.append(f"- {name}: missed-pair causes {dict(cm)}; extra-pair causes {dict(ce)}.")
    lines.append('- In T, 59 of the 72 unmatched runtime routes and 60 of the 60 '
                 'unmatched-route pairs are in `oodaooda__watchTower`, where the '
                 'runtime paths carry an `/api/v1` prefix that the analyzer does '
                 'not reproduce.')
    lines.append('- The strict-versus-loose gap in T is 81 location mismatches: '
                 'the runtime resolves a provider to a repository file while the '
                 'analyzer records it as external or unresolved.')
    lines.append('')
    lines.append('All 36 analyzer runs completed (`analyzer_manifest.json`), so no '
                 'app is missing an analyzer output; the failed comparisons above '
                 'are route-key or runtime-answer-key failures.')

    (U / 'analyzer_comparison.md').write_text('\n'.join(lines) + '\n')
    (U / 'analyzer_comparison.json').write_text(json.dumps(results, indent=1) + '\n')
    print('wrote', U / 'analyzer_comparison.md')
    for name, rows in results.items():
        print(name, aggregate(rows))


if __name__ == '__main__':
    main()
