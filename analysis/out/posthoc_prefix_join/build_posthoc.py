from __future__ import annotations
import csv, json, re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
OUT = ROOT / 'analysis/out/posthoc_prefix_join'
PROBE = ROOT / 'analysis/out/labelling/probe'
ANA_ORIG = ROOT / 'analysis/out/unseen/websocket_audit/analyzer'
TASK_A = ROOT / 'analysis/out/recovery_diagnosis/task_a_unmatched_endpoints.csv'
BUILTIN = {'/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc'}
INST = re.compile(r'([A-Za-z_][\w.]*) object at 0x[0-9a-f]+')


def route_key(r):
    ms = [m for m in r.get('methods', []) if m != 'HEAD']
    return (r.get('path', ''), tuple(sorted(ms)))


def name_of(q):
    m = INST.search(q or '')
    if m:
        return m.group(1).rsplit('.', 1)[-1]
    return (q or '').rsplit('.', 1)[-1]


def rel_runtime_provider(p, repo_dir):
    f = p.get('file') or ''
    if not f or f.startswith('<'):
        return None
    try:
        return Path(f).resolve().relative_to(repo_dir.resolve()).as_posix()
    except Exception:
        return None


def rt_key(p, repo_dir):
    n = name_of(p.get('qualified', ''))
    rel = rel_runtime_provider(p, repo_dir)
    if rel is None:
        return ('EXT', n)
    return ('LOCAL', rel, p.get('line') or 0, n)


def an_key(p):
    n = name_of(p.get('qualified', ''))
    f = p.get('file') or ''
    if f == '<external>':
        return ('EXT', n)
    if not f or f.startswith('<'):
        return ('UNRES', n)
    return ('LOCAL', f, p.get('line') or 0, n)


def join_prefix(prefix, path):
    if not prefix:
        return path
    if not path:
        return prefix
    if path == '/':
        return prefix.rstrip('/') + '/'
    return prefix.rstrip('/') + '/' + path.lstrip('/')


def main():
    task_a = list(csv.DictReader(open(TASK_A, encoding='utf-8')))
    a_by_app = defaultdict(list)
    for r in task_a:
        a_by_app[r['application']].append(r)

    recs = [json.loads(l) for l in open(ROOT / 'analysis/out/labelling/probe_results.jsonl', encoding='utf-8') if l.strip()]
    recs = {r['repo']: r for r in recs}

    corrected_by_app = {}
    mapping_rows = []
    for app in sorted(recs):
        rec = recs[app]
        repo_dir = Path(rec['work_dir']) / 'repo'
        rt = json.loads((PROBE / f'{app}.json').read_text())
        an = json.loads((ANA_ORIG / f'{app}.json').read_text())
        orig_routes = an.get('routes', [])
        # runtime route keys and original matched route keys
        R = [r for r in rt.get('routes', []) if r.get('path') not in BUILTIN]
        runtime_keys = {route_key(r) for r in R}
        rmap = defaultdict(list)
        amap = defaultdict(list)
        for r in R:
            rmap[route_key(r)].append(r)
        for a in orig_routes:
            if a.get('path') not in BUILTIN:
                amap[route_key(a)].append(a)
        matched_orig_keys = set()
        for key, rl in rmap.items():
            if amap.get(key):
                matched_orig_keys.add(key)

        # map Task A rows to original analyzer route indices
        by_index_corrected = defaultdict(list)
        used_pairs = []
        for ar in a_by_app.get(app, []):
            pref = ar['prefix_chain_missing']
            ap = ar['analyzer_path_used_for_prefix_join']
            joined = join_prefix(pref, ap)
            if joined != ar['framework_path']:
                raise SystemExit(f'join mismatch {app} {ar["endpoint_id"]}: {pref}+{ap} != {ar["framework_path"]}')
            cand = []
            for idx, a in enumerate(orig_routes):
                if a.get('endpoint') != ar['handler_function']:
                    continue
                if Path(a.get('file', '')).as_posix() != ar['handler_file']:
                    continue
                if str(a.get('line')) != str(ar['handler_line']):
                    continue
                if a.get('path') != ap:
                    continue
                # methods: compare non-HEAD sets
                rt_m = tuple(sorted(m for m in ar['framework_methods'].split(',') if m and m != 'HEAD'))
                a_m = tuple(sorted(m for m in a.get('methods', []) if m and m != 'HEAD'))
                if rt_m != a_m:
                    continue
                cand.append(idx)
            if len(cand) != 1:
                raise SystemExit(f'mapping {app} {ar["endpoint_id"]} got {len(cand)} candidates: {cand}')
            idx = cand[0]
            by_index_corrected[idx].append((joined, ar))
            mapping_rows.append({
                'endpoint_id': ar['endpoint_id'], 'application': app,
                'analyzer_route_index': idx, 'original_analyzer_path': ap,
                'joined_path': joined, 'framework_path': ar['framework_path'],
                'prefix_chain': pref, 'handler_function': ar['handler_function'],
                'handler_file': ar['handler_file'], 'handler_line': ar['handler_line'],
                'framework_methods': ar['framework_methods'], 'pair_count': ar['pair_count'],
            })

        corrected = []
        for idx, a in enumerate(orig_routes):
            orig_path = a.get('path', '')
            if idx not in by_index_corrected:
                corrected.append(a)
                continue
            joined_paths = []
            for joined, ar in by_index_corrected[idx]:
                if joined not in joined_paths:
                    joined_paths.append(joined)
            # Keep the original path only if it was itself a matched runtime path.
            keep_orig = route_key(a) in matched_orig_keys
            paths = []
            if keep_orig:
                paths.append(orig_path)
            for jp in joined_paths:
                if jp not in paths:
                    paths.append(jp)
            for pth in paths:
                new_a = dict(a)
                new_a['path'] = pth
                corrected.append(new_a)
        corrected_by_app[app] = corrected

    # Write corrected analyzer routes and mapping.
    cdir = OUT / 'analyzer'
    cdir.mkdir(parents=True, exist_ok=True)
    for app, routes in corrected_by_app.items():
        (cdir / f'{app}.json').write_text(json.dumps({'routes': routes}, indent=2) + '\n')
    with (OUT / 'prefix_join_route_mapping.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(mapping_rows[0].keys()))
        w.writeheader(); w.writerows(mapping_rows)

    # Compute recovery with original route-matching logic (path + methods, HEAD dropped).
    per_app = []
    newly = []
    for app in sorted(recs):
        rec = recs[app]
        repo_dir = Path(rec['work_dir']) / 'repo'
        rt = json.loads((PROBE / f'{app}.json').read_text())
        an = json.loads((cdir / f'{app}.json').read_text())
        R = [r for r in rt.get('routes', []) if r.get('path') not in BUILTIN]
        A = [r for r in an.get('routes', []) if r.get('path') not in BUILTIN]
        rmap = defaultdict(list)
        amap = defaultdict(list)
        for r in R:
            rmap[route_key(r)].append(r)
        for a in A:
            amap[route_key(a)].append(a)
        matched_routes = all_pairs = matched_pairs = exact_tp = loose_tp = exact_extra = analyzer_only = 0
        for key, rl in rmap.items():
            al = amap.get(key, [])
            n = min(len(rl), len(al)); matched_routes += n
            for i in range(n):
                rr, aa = rl[i], al[i]
                rc = Counter(rt_key(p, repo_dir) for p in rr.get('providers', []))
                ac = Counter(an_key(p) for p in aa.get('providers', []))
                rn = Counter(x[-1] for x in rc.elements())
                ann = Counter(x[-1] for x in ac.elements())
                all_pairs += sum(rc.values()); matched_pairs += sum(rc.values())
                exact_tp += sum((rc & ac).values())
                loose_tp += sum((rn & ann).values())
                exact_extra += sum((ac - rc).values())
            for rr in rl[n:]:
                all_pairs += len(rr.get('providers', []))
        for key, al in amap.items():
            n = len(rmap.get(key, []))
            for aa in al[n:]:
                analyzer_only += len({an_key(p) for p in aa.get('providers', [])})
        per_app.append({
            'application': app, 'runtime_routes': len(R), 'analyzer_routes': len(A),
            'matched_routes': matched_routes, 'runtime_pairs': all_pairs,
            'matched_route_pairs': matched_pairs, 'exact_tp': exact_tp, 'name_only_tp': loose_tp,
            'exact_extra_on_matched': exact_extra, 'analyzer_only_route_pairs': analyzer_only,
        })

    # newly attempted subset from mapping rows: compute exact/loose per endpoint directly
    mapping_by_key = {}
    for m in mapping_rows:
        mapping_by_key[(m['application'], m['joined_path'], tuple(sorted(m['framework_methods'].split(','))))] = m
    # easier use corrected routes and iterate matched route keys from task A framework paths:
    joined_exact = joined_loose = joined_pairs = 0
    for m in mapping_rows:
        app = m['application']; rec = recs[app]; repo_dir = Path(rec['work_dir']) / 'repo'
        rt = json.loads((PROBE / f'{app}.json').read_text())
        an = json.loads((cdir / f'{app}.json').read_text())
        ms = tuple(sorted(x for x in m['framework_methods'].split(',') if x and x != 'HEAD'))
        key = (m['joined_path'], ms)
        rr = next((r for r in rt.get('routes', []) if route_key(r) == key), None)
        aa = next((a for a in an.get('routes', []) if route_key(a) == key), None)
        if not rr or not aa:
            raise SystemExit(f'new endpoint not matched {app} {m["endpoint_id"]} {key}')
        rc = Counter(rt_key(p, repo_dir) for p in rr.get('providers', []))
        ac = Counter(an_key(p) for p in aa.get('providers', []))
        rn = Counter(x[-1] for x in rc.elements()); ann = Counter(x[-1] for x in ac.elements())
        joined_pairs += sum(rc.values())
        joined_exact += sum((rc & ac).values())
        joined_loose += sum((rn & ann).values())

    # Write summary CSV
    with (OUT / 'recovery_per_app.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_app[0].keys()))
        w.writeheader(); w.writerows(per_app)
    totals = {k: sum(r[k] for r in per_app) for k in per_app[0] if k != 'application'}
    totals['application'] = 'TOTAL'
    with (OUT / 'recovery_pooled.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_app[0].keys()))
        w.writeheader(); w.writerow(totals)

    summary = {
        'mapping_rows': len(mapping_rows),
        'joined_pairs': joined_pairs,
        'joined_exact': joined_exact,
        'joined_name_only': joined_loose,
        'joined_exact_rate_pct': round(100 * joined_exact / joined_pairs, 4) if joined_pairs else None,
        'joined_name_only_rate_pct': round(100 * joined_loose / joined_pairs, 4) if joined_pairs else None,
        'new_totals': totals,
        'new_exact_rate_all_pairs_pct': round(100 * totals['exact_tp'] / totals['runtime_pairs'], 4),
        'new_exact_rate_matched_pairs_pct': round(100 * totals['exact_tp'] / totals['matched_route_pairs'], 4),
        'new_name_only_rate_all_pairs_pct': round(100 * totals['name_only_tp'] / totals['runtime_pairs'], 4),
        'new_name_only_rate_matched_pairs_pct': round(100 * totals['name_only_tp'] / totals['matched_route_pairs'], 4),
    }
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
