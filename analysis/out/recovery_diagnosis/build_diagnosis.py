from __future__ import annotations
import ast, csv, json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
OUT = ROOT / 'analysis/out/recovery_diagnosis'
LAB = ROOT / 'analysis/out/labelling'
WS = ROOT / 'analysis/out/unseen/websocket_audit'
PROBE = LAB / 'probe'
ANA = WS / 'analyzer'
BUILTIN = {'/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc'}
WORKROOT = Path('/home/zain_khan/Documents/fastapi/restoration/full_reprobe')
INST_RE = __import__('re').compile(r'^<(.+?) object at 0x[0-9a-fA-F]+>$')


def route_key(r):
    ms = [m for m in r.get('methods', []) if m != 'HEAD']
    return (r.get('path', ''), tuple(sorted(ms)))


def provider_name(qual):
    m = INST_RE.match(qual or '')
    if m:
        return m.group(1).rsplit('.', 1)[-1]
    return (qual or '').rsplit('.', 1)[-1]


def ast_def_line(path, name, hint):
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8', errors='replace'))
    except Exception:
        return hint
    nodes = [n for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
             and n.name == name]
    if not nodes:
        return hint
    def start(n):
        return min([n.lineno] + [d.lineno for d in getattr(n, 'decorator_list', [])])
    return min(nodes, key=lambda n: abs(start(n) - (hint or n.lineno))).lineno


def find_func(tree, name, hint):
    nodes = [n for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name]
    if not nodes:
        return None
    def start(n):
        return min([n.lineno] + [d.lineno for d in getattr(n, 'decorator_list', [])])
    return min(nodes, key=lambda n: abs(start(n) - (hint or n.lineno)))


def call_name(n):
    if isinstance(n, ast.Name):
        return n.id
    if isinstance(n, ast.Attribute):
        return n.attr
    return None


def write_csv(path, rows):
    if not rows:
        return
    with path.open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)


def task_a():
    b_rows = list(csv.DictReader(open(LAB / 'task_b_endpoint_handlers.csv', encoding='utf-8')))
    b_by_app = defaultdict(list)
    for r in b_rows:
        b_by_app[r['application']].append(r)

    recs = [json.loads(l) for l in open(LAB / 'probe_results.jsonl', encoding='utf-8') if l.strip()]
    out_rows = []
    for rec in sorted(recs, key=lambda x: x['repo']):
        app = rec['repo']
        work = Path(rec['work_dir'])
        repo_dir = work / 'repo'
        rt = json.loads((PROBE / f'{app}.json').read_text())
        an = json.loads((ANA / f'{app}.json').read_text())
        R = [r for r in rt['routes'] if r['path'] not in BUILTIN]
        A = [a for a in an['routes'] if a['path'] not in BUILTIN]
        brows = b_by_app[app]
        assert len(brows) == len(R)
        rmap = defaultdict(list)
        amap = defaultdict(list)
        for r in R:
            rmap[route_key(r)].append(r)
        for a in A:
            amap[route_key(a)].append(a)
        used = {}
        for key, rl in rmap.items():
            n = min(len(rl), len(amap.get(key, [])))
            for i in range(n):
                used[(key, i)] = True
        idx_by_key = defaultdict(int)
        for idx, r in enumerate(R):
            key = route_key(r)
            pos = idx_by_key[key]
            idx_by_key[key] += 1
            if used.get((key, pos)):
                continue
            pairs = len(r.get('providers') or [])
            if not pairs:
                continue
            b = brows[idx]
            if b['handler_has_wrapped'] == 'True' and b['handler_wrapped_file']:
                ufile = b['handler_wrapped_file']
                uname = b['handler_wrapped_name']
                uabs = repo_dir / ufile
                uline = ast_def_line(uabs, uname, int(b['handler_wrapped_line']))
            else:
                ufile = b['handler_file']
                uname = b['handler_name']
                uabs = Path((r.get('endpoint') or {}).get('file') or '')
                uline = b['handler_line']
            cands = [a for a in A if a.get('endpoint') == uname and Path(a.get('file', '')).as_posix() == ufile]
            exact = [a for a in cands if a.get('line') == uline]
            chosen = exact or cands
            # unique analyzer paths, preserve order
            apaths = []
            for a in chosen:
                p = a.get('path')
                if p not in apaths:
                    apaths.append(p)
            # choose analyzer path that yields longest suffix match; prefix is runtime path minus that path
            matches = []
            for p in apaths:
                if p is not None and r['path'].endswith(p):
                    prefix = r['path'][:len(r['path']) - len(p)]
                    matches.append((len(p), p, prefix))
            if matches:
                matches.sort(reverse=True)
                used_path = matches[0][1]
                prefix_chain = matches[0][2]
                cause = 'prefix_not_propagated'
                prefix_join = 'yes'
            elif apaths:
                used_path = apaths[0]
                prefix_chain = ''
                cause = 'decorator_wrapper' if b['handler_has_wrapped'] == 'True' else 'other'
                prefix_join = 'unknown'
            else:
                used_path = None
                prefix_chain = ''
                cause = 'route_not_found'
                prefix_join = 'unknown'
            wrapper_note = ''
            if b['handler_has_wrapped'] == 'True':
                wrapper_note = (f"Runtime route.endpoint is a decorated wrapper ({b['handler_code_name']}); "
                                f"analyzer recorded wrapped function {b['handler_wrapped_name']}.")
            notes = wrapper_note
            out_rows.append({
                'endpoint_id': b['endpoint_id'],
                'application': app,
                'handler_function': uname,
                'handler_file': ufile,
                'handler_line': uline,
                'framework_methods': ','.join(r['methods']),
                'framework_path': r['path'],
                'analyzer_paths': json.dumps(apaths, ensure_ascii=False),
                'analyzer_path_used_for_prefix_join': used_path if used_path is not None else '',
                'prefix_chain_missing': prefix_chain,
                'cause': cause,
                'prefix_join_would_produce_runtime_path': prefix_join,
                'wrapper_difference': 'yes' if b['handler_has_wrapped'] == 'True' else 'no',
                'pair_count': pairs,
                'notes': notes,
            })
    write_csv(OUT / 'task_a_unmatched_endpoints.csv', out_rows)
    summary = []
    for app in sorted({r['application'] for r in out_rows}):
        rs = [r for r in out_rows if r['application'] == app]
        summary.append({
            'application': app,
            'endpoints': len(rs),
            'pairs': sum(int(r['pair_count']) for r in rs),
            'cause_prefix_not_propagated': sum(int(r['pair_count']) for r in rs if r['cause'] == 'prefix_not_propagated'),
            'prefix_join_yes_endpoints': sum(1 for r in rs if r['prefix_join_would_produce_runtime_path'] == 'yes'),
            'prefix_join_yes_pairs': sum(int(r['pair_count']) for r in rs if r['prefix_join_would_produce_runtime_path'] == 'yes'),
            'wrapper_difference_endpoints': sum(1 for r in rs if r['wrapper_difference'] == 'yes'),
            'wrapper_difference_pairs': sum(int(r['pair_count']) for r in rs if r['wrapper_difference'] == 'yes'),
        })
    summary.append({
        'application': 'TOTAL',
        'endpoints': len(out_rows),
        'pairs': sum(int(r['pair_count']) for r in out_rows),
        'cause_prefix_not_propagated': sum(int(r['pair_count']) for r in out_rows if r['cause'] == 'prefix_not_propagated'),
        'prefix_join_yes_endpoints': sum(1 for r in out_rows if r['prefix_join_would_produce_runtime_path'] == 'yes'),
        'prefix_join_yes_pairs': sum(int(r['pair_count']) for r in out_rows if r['prefix_join_would_produce_runtime_path'] == 'yes'),
        'wrapper_difference_endpoints': sum(1 for r in out_rows if r['wrapper_difference'] == 'yes'),
        'wrapper_difference_pairs': sum(int(r['pair_count']) for r in out_rows if r['wrapper_difference'] == 'yes'),
    })
    write_csv(OUT / 'task_a_unmatched_summary.csv', summary)
    return out_rows, summary


def task_b():
    missed = list(csv.DictReader(open(WS / 'task5_missed_pairs.csv', encoding='utf-8')))
    frows = [r for r in missed if r['cause'] == 'provider returned by a factory']
    b_rows = list(csv.DictReader(open(LAB / 'task_b_endpoint_handlers.csv', encoding='utf-8')))
    bmap = {(b['application'], b['path'], b['methods']): b for b in b_rows}
    byroute = defaultdict(list)
    for r in frows:
        byroute[(r['app'], r['route'], r['methods'])].append(r)

    FACTORY_FILES = {
        'Secure-Sleuths__DHRUVA': {
            'require_role': 'src/api/auth.py',
            'require_cross_tenant_authority': 'src/api/auth.py',
            'require_license_feature': 'src/api/feature_gates.py',
            'require_user_quota': 'src/api/feature_gates.py',
        },
        'notarobot63__excerpta': {
            'rate_limit': 'app/ratelimit.py',
            'demo_rate_limit': 'app/demo.py',
        },
    }

    def factory_for(row, route_quals):
        q = row['qualified']
        if 'require_role.<locals>._check' in q:
            return 'require_role'
        if 'require_cross_tenant_authority.<locals>._check' in q:
            return 'require_cross_tenant_authority'
        if 'require_license_feature.<locals>._check' in q:
            return 'require_license_feature'
        if 'require_user_quota.<locals>._check' in q:
            return 'require_user_quota'
        if 'demo_rate_limit.<locals>.dependency' in q:
            return 'demo_rate_limit'
        if 'rate_limit.<locals>.dependency' in q:
            return 'rate_limit'
        if q.endswith('verify_jwt'):
            return 'require_cross_tenant_authority' if any('require_cross_tenant_authority' in x for x in route_quals) else 'require_role'
        return None

    def classify_call(call):
        values = list(call.args) + [kw.value for kw in call.keywords]
        if not values:
            return 'no_arguments', []
        static = True
        desc = []
        for v in values:
            if isinstance(v, ast.Constant):
                desc.append(f'literal:{v.value!r}')
            else:
                static = False
                desc.append(type(v).__name__)
        if static:
            return 'all_static', desc
        return 'unknown', desc

    # cache factory def lines
    fdef = {}
    for app, files in FACTORY_FILES.items():
        for fac, rel in files.items():
            path = WORKROOT / app / 'repo' / rel
            tree = ast.parse(path.read_text(encoding='utf-8', errors='replace'))
            nodes = [n for n in ast.walk(tree)
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == fac]
            if nodes:
                fdef[(app, fac)] = (rel, nodes[0].lineno)
            else:
                fdef[(app, fac)] = (rel, None)

    pair_rows = []
    for (app, path, methods), rs in byroute.items():
        route_quals = [x['qualified'] for x in rs]
        b = bmap.get((app, path, methods))
        if not b:
            raise SystemExit(f'no Task B row for {app} {path} {methods}')
        root = WORKROOT / app / 'repo'
        if b['handler_has_wrapped'] == 'True' and b['handler_wrapped_file']:
            hrel = b['handler_wrapped_file']
            hname = b['handler_wrapped_name']
            hint = int(b['handler_wrapped_line'])
        else:
            hrel = b['handler_file']
            hname = b['handler_name']
            hint = int(b['handler_line'])
        fpath = root / hrel
        src = fpath.read_text(encoding='utf-8', errors='replace')
        tree = ast.parse(src)
        fn = find_func(tree, hname, hint)
        if fn is None:
            raise SystemExit(f'no handler function {hname} in {hrel}')
        for row in rs:
            fac = factory_for(row, route_quals)
            if fac is None:
                raise SystemExit(f'no factory for {row}')
            calls = []
            for n in ast.walk(fn):
                if isinstance(n, ast.Call) and call_name(n.func) == fac:
                    calls.append(n)
            if not calls:
                # module-level call referenced by decorator: search file if unique
                allcalls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and call_name(n.func) == fac]
                if len(allcalls) == 1:
                    calls = allcalls
                else:
                    raise SystemExit(f'no unique call {fac} in {hrel}:{fn.lineno}: {len(allcalls)}')
            for call in calls:
                cat, desc = classify_call(call)
                quote = ast.get_source_segment(src, call) or ''
                frel, fline = fdef[(app, fac)]
                pair_rows.append({
                    'application': app,
                    'route': path,
                    'methods': methods,
                    'provider_name': row['provider'],
                    'provider_def_file': row['def_file'],
                    'provider_def_line': row['def_line'],
                    'factory_definition': fac,
                    'factory_def_file': frel,
                    'factory_def_line': fline,
                    'call_site_file': hrel,
                    'call_site_line': call.lineno,
                    'call_site_quote': quote,
                    'argument_classification': cat,
                    'argument_summary': ';'.join(desc),
                })
    pair_rows.sort(key=lambda r: (r['application'], r['factory_definition'], r['route'], r['methods'], r['provider_name']))
    if len(pair_rows) != 171:
        raise SystemExit(f'factory pair rows {len(pair_rows)} != 171')
    write_csv(OUT / 'task_b_factory_pairs.csv', pair_rows)

    # distinct call sites
    sites = {}
    for r in pair_rows:
        key = (r['application'], r['factory_definition'], r['call_site_file'], r['call_site_line'], r['call_site_quote'], r['argument_classification'])
        sites.setdefault(key, {'pairs': 0})['pairs'] += 1
    site_rows = []
    for (app, fac, cf, cl, quote, cat), v in sorted(sites.items(), key=lambda x: (x[0][0], x[0][1], x[0][2], x[0][3])):
        frel, fline = fdef[(app, fac)]
        site_rows.append({
            'application': app,
            'factory_definition': fac,
            'factory_def_file': frel,
            'factory_def_line': fline,
            'call_site_file': cf,
            'call_site_line': cl,
            'call_site_quote': quote,
            'pairs_at_site': v['pairs'],
            'argument_classification': cat,
        })
    write_csv(OUT / 'task_b_factory_call_sites.csv', site_rows)

    # summary per factory
    sum_rows = []
    for (app, fac) in sorted({(r['application'], r['factory_definition']) for r in pair_rows}):
        rs = [r for r in pair_rows if r['application'] == app and r['factory_definition'] == fac]
        cats = Counter(r['argument_classification'] for r in rs)
        quotes = sorted({r['call_site_quote'] for r in rs})
        frel, fline = fdef[(app, fac)]
        sum_rows.append({
            'application': app,
            'factory_definition': fac,
            'factory_def_file': frel,
            'factory_def_line': fline,
            'pairs': len(rs),
            'distinct_call_sites': len({(r['call_site_file'], r['call_site_line']) for r in rs}),
            'distinct_quote_expressions': '; '.join(quotes),
            'argument_classification': ';'.join(f'{k}:{v}' for k, v in cats.items()),
        })
    write_csv(OUT / 'task_b_factory_summary.csv', sum_rows)
    return pair_rows, site_rows, sum_rows


def task_c():
    missed = list(csv.DictReader(open(WS / 'task5_missed_pairs.csv', encoding='utf-8')))
    task1 = list(csv.DictReader(open(WS / 'task1_websocket_totals.csv', encoding='utf-8')))
    totals = {r['app']: int(r['total_pairs']) for r in task1}
    rows = []
    for app in sorted(totals):
        ms = [r for r in missed if r['app'] == app]
        failures = len(ms)
        auth = sum(1 for r in ms if r['supply'] == 'authentication or authorization check')
        factory = sum(1 for r in ms if r['cause'] == 'provider returned by a factory')
        rows.append({
            'application': app,
            'total_framework_pairs': totals[app],
            'resolution_failures': failures,
            'authorization_failures': auth,
            'factory_failures': factory,
        })
    write_csv(OUT / 'task_c_per_app.csv', rows)

    # pooled summary
    all_fail = sum(r['resolution_failures'] for r in rows)
    all_auth = sum(r['authorization_failures'] for r in rows)
    all_fac = sum(r['factory_failures'] for r in rows)
    ex = [r for r in rows if r['application'] != 'Secure-Sleuths__DHRUVA']
    ex_fail = sum(r['resolution_failures'] for r in ex)
    ex_auth = sum(r['authorization_failures'] for r in ex)
    ex_fac = sum(r['factory_failures'] for r in ex)
    pooled = [
        {
            'scope': 'all_24_applications',
            'applications': len(rows),
            'total_framework_pairs': sum(r['total_framework_pairs'] for r in rows),
            'resolution_failures': all_fail,
            'authorization_failures': all_auth,
            'factory_failures': all_fac,
            'authorization_share_pct': round(100 * all_auth / all_fail, 2),
            'factory_share_pct': round(100 * all_fac / all_fail, 2),
        },
        {
            'scope': 'excluding_Secure-Sleuths__DHRUVA',
            'applications': len(ex),
            'total_framework_pairs': sum(r['total_framework_pairs'] for r in ex),
            'resolution_failures': ex_fail,
            'authorization_failures': ex_auth,
            'factory_failures': ex_fac,
            'authorization_share_pct': round(100 * ex_auth / ex_fail, 2),
            'factory_share_pct': round(100 * ex_fac / ex_fail, 2),
        },
    ]
    write_csv(OUT / 'task_c_pooled.csv', pooled)
    return rows, pooled


def main():
    a_rows, a_summary = task_a()
    b_pairs, b_sites, b_summary = task_b()
    c_rows, c_pooled = task_c()
    print(json.dumps({
        'task_a_endpoints': len(a_rows),
        'task_a_pairs': sum(int(r['pair_count']) for r in a_rows),
        'task_a_causes': dict(Counter(r['cause'] for r in a_rows)),
        'task_a_prefix_join_yes_pairs': sum(int(r['pair_count']) for r in a_rows if r['prefix_join_would_produce_runtime_path'] == 'yes'),
        'task_a_wrapper_difference': dict(Counter(r['wrapper_difference'] for r in a_rows)),
        'task_a_wrapper_pairs': sum(int(r['pair_count']) for r in a_rows if r['wrapper_difference'] == 'yes'),
        'task_b_pairs': len(b_pairs),
        'task_b_categories': dict(Counter(r['argument_classification'] for r in b_pairs)),
        'task_b_distinct_factory_defs': len(b_summary),
        'task_b_distinct_defs_by_category': {k: len({(r['application'], r['factory_definition']) for r in b_pairs if r['argument_classification'] == k}) for k in sorted({r['argument_classification'] for r in b_pairs})},
        'task_c_pooled': c_pooled,
    }, indent=2))


if __name__ == '__main__':
    main()
