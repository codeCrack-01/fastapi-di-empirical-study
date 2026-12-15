"""Build the WebSocket ground-truth, recovery, miss-cause and state reports."""
from __future__ import annotations
import csv, json, re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
BASE = ROOT / 'analysis/out/unseen/websocket_audit'
PROBE = BASE / 'probe'
ANA = BASE / 'analyzer'
OUT = BASE
BUILTIN = {'/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc'}
INST = re.compile(r'([A-Za-z_][\w.]*) object at 0x[0-9a-f]+')
SITE = 'venv/lib/python3.12/site-packages/'


def name_of(q: str) -> str:
    m = INST.search(q)
    return (m.group(1) if m else q).rsplit('.', 1)[-1]


def route_key(r):
    return (r.get('path', ''), tuple(sorted(m for m in r.get('methods', []) if m != 'HEAD')))


def rel_file(p, repo_dir):
    f = p.get('file') or ''
    if not f or f.startswith('<'):
        return None
    try:
        return Path(f).resolve().relative_to(repo_dir.resolve()).as_posix()
    except Exception:
        return None


def rt_key(p, repo_dir):
    n = name_of(p.get('qualified', ''))
    rel = rel_file(p, repo_dir)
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


def key_label(k):
    if k[0] == 'LOCAL':
        return f'{k[3]} @ {k[1]}:{k[2]}'
    return f'{k[1]} @ {k[0].lower()}'


# Explicit, auditable labels for the 19 distinct missed provider records.
# Key: (repo, runtime strict key).  Cause follows the scheme in the task.
LABELS = {
 ('Secure-Sleuths__DHRUVA', ('EXT', 'HTTPBearer')): (
    'provider defined in an installed package',
    'authentication or authorization check',
    'venv/lib/python3.12/site-packages/fastapi/security/http.py', 222,
    'FastAPI 0.136.1 HTTPBearer class; the dependency instance has no source file in the probe record.'),
 ('Secure-Sleuths__DHRUVA', ('LOCAL', 'src/api/auth.py', 211, 'verify_jwt')): (
    'provider returned by a factory',
    'authentication or authorization check',
    'src/api/auth.py', 211,
    'Reached only through the closure returned by require_role/require_cross_tenant_authority; the analyzer stops at the factory call.'),
 ('Secure-Sleuths__DHRUVA', ('LOCAL', 'src/api/auth.py', 286, '_check')): (
    'provider returned by a factory',
    'authentication or authorization check',
    'src/api/auth.py', 286,
    'Nested function returned by require_role; the analyzer records an empty-name provider.'),
 ('toineenzo__tprint', ('LOCAL', 'app/auth.py', 33, 'require_api_auth')): (
    'project-internal provider recorded as external',
    'authentication or authorization check',
    'app/auth.py', 33,
    'Analyzer records the provider as <external> although it is defined in the app.'),
 ('Secure-Sleuths__DHRUVA', ('LOCAL', 'src/api/feature_gates.py', 45, '_check')): (
    'provider returned by a factory',
    'authentication or authorization check',
    'src/api/feature_gates.py', 45,
    'Nested function returned by require_license_feature; entitlement gate counted as authorization, matching Table 3.'),
 ('notarobot63__excerpta', ('LOCAL', 'app/ratelimit.py', 50, 'dependency')): (
    'provider returned by a factory',
    'other',
    'app/ratelimit.py', 50,
    'Nested function returned by rate_limit; it enforces a request-rate limit.'),
 ('Thepizzapie__BuildersGate', ('LOCAL', 'bgate_ui/api.py', 227, 'Page')): (
    'callable object',
    'request parsing or validation',
    'bgate_ui/api.py', 227,
    'Class used as the dependency; its __init__ declares bounded Query parameters.'),
 ('ChrysFu__hermes-feishu-a2a', ('LOCAL', 'src/hermes_a2a/api.py', 56, 'require_internal')): (
    'provider defined inside the application-building function',
    'authentication or authorization check',
    'src/hermes_a2a/api.py', 56,
    'Defined inside create_app; analyzer resolves the name but not the local definition.'),
 ('mrwogu__factory-droid-openai', ('LOCAL', 'src/factory_droid_openai/app.py', 1005, 'require_auth')): (
    'provider defined inside the application-building function',
    'authentication or authorization check',
    'src/factory_droid_openai/app.py', 1005,
    'Defined inside create_app; analyzer resolves the name but not the local definition.'),
 ('mrwogu__factory-droid-openai', ('EXT', 'HTTPBearer')): (
    'provider defined in an installed package',
    'authentication or authorization check',
    'venv/lib/python3.12/site-packages/fastapi/security/http.py', 224,
    'FastAPI 0.168.1 HTTPBearer class; the dependency instance has no source file in the probe record.'),
 ('rmayen__halotrace', ('LOCAL', 'app/database.py', 34, 'get_db')): (
    'project-internal provider recorded as external',
    'database session or connection',
    'app/database.py', 34,
    'Analyzer records the provider as <external> although it is defined in the app.'),
 ('toineenzo__tprint', ('LOCAL', 'app/auth.py', 50, 'require_session_auth')): (
    'project-internal provider recorded as external',
    'authentication or authorization check',
    'app/auth.py', 50,
    'Analyzer records the provider as <external> although it is defined in the app.'),
 ('Secure-Sleuths__DHRUVA', ('LOCAL', 'src/api/auth.py', 379, '_check')): (
    'provider returned by a factory',
    'authentication or authorization check',
    'src/api/auth.py', 379,
    'Nested function returned by require_cross_tenant_authority.'),
 ('rmayen__halotrace', ('EXT', 'get_settings')): (
    'callable object',
    'configuration or settings',
    'app/config.py', 27,
    'The provider is a functools.lru_cache wrapper, so the probe records no source file; the wrapped function is local.'),
 ('Secure-Sleuths__DHRUVA', ('LOCAL', 'src/api/feature_gates.py', 210, '_check')): (
    'provider returned by a factory',
    'authentication or authorization check',
    'src/api/feature_gates.py', 210,
    'Nested function returned by require_user_quota; quota gate counted as authorization.'),
 ('breim__TAlib-altcoins-api', ('EXT', 'get_settings')): (
    'provider defined in an installed package',
    'configuration or settings',
    'venv/lib/python3.12/site-packages/talib_altcoins_api/core/config.py', 66,
    'The running app imports the installed package copy, not the repository src/ copy; provider is an lru_cache wrapper.'),
 ('edp5__kompagnon-algo', ('LOCAL', 'src/db/session.py', 21, 'get_db')): (
    'project-internal provider recorded as external',
    'database session or connection',
    'src/db/session.py', 21,
    'Analyzer records the provider as <external> although it is defined in the app.'),
 ('notarobot63__excerpta', ('LOCAL', 'app/demo.py', 466, 'dependency')): (
    'provider returned by a factory',
    'other',
    'app/demo.py', 466,
    'Nested function returned by demo_rate_limit; it applies the demo-mode rate limiter.'),
 ('tbdavid2019__telegram-bot-summary', ('LOCAL', 'app/api.py', 45, 'verify_token')): (
    'unknown',
    'authentication or authorization check',
    'app/api.py', 45,
    'The repository contains an identical root-level api.py; the analyzer records api.py:45 while the running app defines app/api.py:45. The cause is a duplicate-module path ambiguity.'),
}


def main():
    recs = {}
    for line in (BASE / 'probe_results.jsonl').read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            recs[r['repo']] = r

    task1, task3, task4 = [], [], []
    misses, extras, aonly = [], [], []
    scope_rows = {}

    for repo, rec in sorted(recs.items()):
        repo_dir = Path(rec['work_dir']) / 'repo'
        rt = json.loads((PROBE / f'{repo}.json').read_text())
        an = json.loads((ANA / f'{repo}.json').read_text())
        R = [x for x in rt.get('routes', []) if x.get('path') not in BUILTIN]
        A = [x for x in an.get('routes', []) if x.get('path') not in BUILTIN]
        http_r = [x for x in R if x.get('kind') == 'http']
        ws_r = [x for x in R if x.get('kind') == 'websocket']
        task1.append({
            'app': repo, 'cell': rec.get('cell'),
            'http_endpoints': len(http_r), 'websocket_endpoints': len(ws_r),
            'total_endpoints': len(R),
            'http_pairs': sum(len(x.get('providers') or []) for x in http_r),
            'websocket_pairs': sum(len(x.get('providers') or []) for x in ws_r),
            'total_pairs': sum(len(x.get('providers') or []) for x in R),
            'probe_rc': rec.get('probe_rc'),
        })
        task3.append({
            'app': repo, 'analyzer_routes': len(A),
            'analyzer_provider_pairs': sum(len(x.get('providers') or []) for x in A),
            'returncode': next((m['returncode'] for m in json.loads((ANA/'analyzer_manifest.json').read_text()) if m['repo'] == repo), None),
        })

        for scope in ('http', 'combined'):
            RR = http_r if scope == 'http' else R
            AA = [x for x in A if scope == 'combined' or route_key(x)[1] != ('WEBSOCKET',)]
            rmap = defaultdict(list); amap = defaultdict(list)
            for x in RR: rmap[route_key(x)].append(x)
            for x in AA: amap[route_key(x)].append(x)
            matched = allp = mp = tp = ltp = fp = lfp = 0
            aonly_p = 0
            for k, rl in rmap.items():
                al = amap.get(k, [])
                n = min(len(rl), len(al)); matched += n
                for i in range(n):
                    rr, aa = rl[i], al[i]
                    rc = Counter(rt_key(p, repo_dir) for p in rr.get('providers', []))
                    ac = Counter(an_key(p) for p in aa.get('providers', []))
                    rn = Counter(x[-1] for x in rc.elements())
                    ann = Counter(x[-1] for x in ac.elements())
                    allp += sum(rc.values()); mp += sum(rc.values())
                    tp += sum((rc & ac).values())
                    ltp += sum((rn & ann).values())
                    fp += sum((ac - rc).values())
                    lfp += sum((ann - rn).values())
                    if scope == 'combined':
                        for key, cnt in (rc - ac).items():
                            for _ in range(cnt):
                                misses.append({'repo': repo, 'scope': scope, 'route': k,
                                               'key': key,
                                               'runtime_providers': [p for p in rr.get('providers', []) if rt_key(p, repo_dir) == key]})
                        for key, cnt in (ac - rc).items():
                            extras.append({'repo': repo, 'scope': scope, 'route': k, 'key': key, 'count': cnt})
                for rr in rl[n:]:
                    allp += sum(Counter(rt_key(p, repo_dir) for p in rr.get('providers', [])).values())
            for k, al in amap.items():
                n = len(rmap.get(k, []))
                for aa in al[n:]:
                    aonly_p += sum(Counter(an_key(p) for p in aa.get('providers', [])).values())
            row = {
                'app': repo, 'scope': scope, 'endpoints': len(RR),
                'runtime_pairs': allp, 'matched_route_pairs': mp,
                'exact_tp': tp, 'name_only_tp': ltp,
                'name_only_extra': ltp - tp,
                'exact_extra_on_matched': fp,
                'name_only_extra_on_matched': lfp,
                'analyzer_only_pairs': aonly_p,
                'matched_routes': matched,
            }
            task4.append(row)
            scope_rows[(repo, scope)] = row

    # ---------------- task 4 markdown / csv
    with (OUT / 'task1_websocket_totals.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(task1[0])); w.writeheader(); w.writerows(task1)
    with (OUT / 'task3_analyzer_runs.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(task3[0])); w.writeheader(); w.writerows(task3)
    with (OUT / 'task4_recovery.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(task4[0])); w.writeheader(); w.writerows(task4)

    def pct(a, b):
        return f'{100*a/b:.2f}%' if b else 'n/a'

    t1 = {k: sum(x[k] for x in task1) for k in
          ['http_endpoints', 'websocket_endpoints', 'total_endpoints',
           'http_pairs', 'websocket_pairs', 'total_pairs']}
    t3 = {'analyzer_routes': sum(x['analyzer_routes'] for x in task3),
          'analyzer_provider_pairs': sum(x['analyzer_provider_pairs'] for x in task3)}
    totals = {}
    for scope in ('http', 'combined'):
        rows = [x for x in task4 if x['scope'] == scope]
        totals[scope] = {k: sum(x[k] for x in rows) for k in
                         ['endpoints', 'runtime_pairs', 'matched_route_pairs', 'exact_tp',
                          'name_only_tp', 'name_only_extra', 'exact_extra_on_matched',
                          'name_only_extra_on_matched', 'analyzer_only_pairs', 'matched_routes']}

    # ---------------- task 5
    miss_rows = []
    for m in misses:
        key = m['key']
        label = LABELS.get((m['repo'], key))
        if label is None:
            raise SystemExit(f'missing label: {m["repo"]} {key}')
        cause, supply, dfile, dline, note = label
        p = m['runtime_providers'][0]
        miss_rows.append({
            'app': m['repo'], 'route': m['route'][0],
            'methods': ','.join(m['route'][1]),
            'provider': key[-1], 'qualified': p.get('qualified', ''),
            'def_file': dfile, 'def_line': dline,
            'cause': cause, 'supply': supply, 'evidence': note,
        })
    miss_rows.sort(key=lambda x: (x['app'], x['route'], x['methods'], x['provider']))
    with (OUT / 'task5_missed_pairs.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(miss_rows[0])); w.writeheader(); w.writerows(miss_rows)

    causes = Counter(x['cause'] for x in miss_rows)
    supplies = Counter(x['supply'] for x in miss_rows)
    CAUSE_ORDER = ['provider returned by a factory',
                   'provider defined in an installed package',
                   'project-internal provider recorded as external',
                   'provider defined inside the application-building function',
                   'callable object', 'unknown']
    SUPPLY_ORDER = ['authentication or authorization check',
                    'database session or connection', 'configuration or settings',
                    'external service client', 'request parsing or validation',
                    'other', 'unknown']
    for c in CAUSE_ORDER: causes.setdefault(c, 0)
    for c in SUPPLY_ORDER: supplies.setdefault(c, 0)

    defs = Counter((x['app'], x['def_file'], x['def_line'], x['provider'], x['cause'], x['supply'])
                   for x in miss_rows)
    with (OUT / 'task5_missed_definitions.csv').open('w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['app', 'def_file', 'def_line', 'provider', 'cause', 'supply', 'pairs'])
        for k, n in defs.most_common():
            w.writerow([*k, n])
    with (OUT / 'task5_breakdown.csv').open('w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['dimension', 'label', 'pairs'])
        for k in CAUSE_ORDER: w.writerow(['cause', k, causes[k]])
        for k in SUPPLY_ORDER: w.writerow(['supply', k, supplies[k]])

    # ---------------- task 6
    state_rows = [
        # app, provider, relation, pairs, matched, exact, note
        ('moy-boy__agenticdb-registry', 'app.state.get_app_state', 'returns request.app.state.app_state', 7, 7, 7,
         'Direct ambient application-state provider; all seven routes matched.'),
        ('mypaios__mypaios', 'src.auth_helpers.get_current_user', 'returns request.state.current_user', 14, 1, 1,
         'Direct request-state provider; 13 of 14 routes were not matched by the analyzer.'),
        ('Mmodarre__Lakehouse_Plumber', 'lhp.webapp.dependencies.get_inspection', 'returns inspection facade cached on request.app.state.facades', 17, 0, 0,
         'Indirect application-state return through get_facade; none of its routes matched.'),
        ('Mmodarre__Lakehouse_Plumber', 'lhp.webapp.dependencies.get_dependency', 'returns dependency facade cached on request.app.state.facades', 11, 0, 0,
         'Indirect application-state return through get_facade; none of its routes matched.'),
        ('Mmodarre__Lakehouse_Plumber', 'lhp.webapp.dependencies.get_sandbox', 'returns sandbox facade cached on request.app.state.facades', 1, 0, 0,
         'Indirect application-state return through get_facade; its route did not match.'),
        ('SquidSec__SquidC5', 'squidc5.mcp.server._auth', 'reads request.app.state.app_state; returns AuthContext', 4, 0, 0,
         'Reads application state but does not return the state object; none of its routes matched.'),
        ('mypaios__mypaios', 'core.middleware.require_admin', 'reads request.app.state.auth_manager; returns None', 59, 4, 4,
         'Reads application state but does not return it.'),
        ('mypaios__mypaios', 'src.auth_helpers.require_user', 'reads request.app.state.auth_manager; returns str', 27, 1, 1,
         'Reads application state but does not return it.'),
    ]
    with (OUT / 'task6_state_providers.csv').open('w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['app', 'provider', 'relation', 'pairs', 'matched_route_pairs', 'exact', 'note'])
        w.writerows(state_rows)

    # ---------------- README
    lines = []
    lines.append('# WebSocket ground truth and recovery audit\n')
    lines.append('Inputs: `probe_selected_ws.py` run in each installed app environment; '
                 'frozen `analysis/out/extractor_v2/v2_1_extract.py` run once per app. '
                 'No application source, extractor file, or frozen output was changed.\n')
    lines.append('## Task 1 — WebSocket totals\n')
    lines.append(f"HTTP endpoints: **{t1['http_endpoints']:,}**; WebSocket endpoints: "
                 f"**{t1['websocket_endpoints']}**; total: **{t1['total_endpoints']:,}**. "
                 f"HTTP pairs: **{t1['http_pairs']:,}**; WebSocket pairs: "
                 f"**{t1['websocket_pairs']}**; total: **{t1['total_pairs']:,}**.\n")
    lines.append('| Application | HTTP end. | WS end. | Total end. | HTTP pairs | WS pairs | Total pairs |')
    lines.append('|---|---:|---:|---:|---:|---:|---:|')
    for x in task1:
        lines.append(f"| {x['app']} | {x['http_endpoints']} | {x['websocket_endpoints']} | "
                     f"{x['total_endpoints']} | {x['http_pairs']} | {x['websocket_pairs']} | {x['total_pairs']} |")
    lines.append(f"| **Total** | **{t1['http_endpoints']}** | **{t1['websocket_endpoints']}** | "
                 f"**{t1['total_endpoints']}** | **{t1['http_pairs']}** | **{t1['websocket_pairs']}** | "
                 f"**{t1['total_pairs']}** |\n")

    lines.append('## Task 2 — Does the frozen analyzer recognise WebSocket decorators?\n')
    lines.append('**Yes.** `analysis/out/extractor_v2/v2_1_extract.py:10` defines '
                 '`ROUTES={\'get\',\'post\',\'put\',\'patch\',\'delete\',\'options\',\'head\','
                 '\'api_route\',\'route\',\'websocket\'}`. The decorator loop at lines 264–278 '
                 'accepts any call whose attribute name is in `ROUTES`; line 270 reads the '
                 'attribute, line 271 rejects names not in `ROUTES`, and line 276 otherwise '
                 'records `["WEBSOCKET"]`. Therefore `@app.websocket` and `@router.websocket` '
                 'are both treated as route declarations. No WebSocket pair is an automatic '
                 'miss by scope.\n')

    lines.append('## Task 3 — Analyzer runs\n')
    lines.append(f"All 24 runs returned 0. The frozen analyzer produced **{t3['analyzer_routes']:,}** "
                 f"routes and **{t3['analyzer_provider_pairs']:,}** provider pairs in total.\n")
    lines.append('| Application | Analyzer routes | Analyzer provider pairs | rc |')
    lines.append('|---|---:|---:|---:|')
    for x in task3:
        lines.append(f"| {x['app']} | {x['analyzer_routes']} | {x['analyzer_provider_pairs']} | {x['returncode']} |")

    lines.append('\n## Task 4 — Recovery\n')
    lines.append('Exact = same provider final name, project-relative definition file and definition '
                 'line; external providers are matched by name because they have no file/line. '
                 'Name-only = same final name, and includes exact matches. A route is matched only '
                 'when path and method set agree after dropping HEAD; WebSocket uses `WEBSOCKET`.\n')
    lines.append('| Scope | Framework pairs | Pairs on matched routes | Exact TP | Name-only TP | Exact extra (matched) | Analyzer-only route pairs |')
    lines.append('|---|---:|---:|---:|---:|---:|---:|')
    for scope, lab in [('http', 'HTTP only'), ('combined', 'Including WebSocket')]:
        z = totals[scope]
        lines.append(f"| {lab} | {z['runtime_pairs']} | {z['matched_route_pairs']} | {z['exact_tp']} | "
                     f"{z['name_only_tp']} | {z['exact_extra_on_matched']} | {z['analyzer_only_pairs']} |")
    z = totals['combined']
    lines.append('')
    lines.append(f"Exact recall over every framework pair: **{pct(z['exact_tp'], z['runtime_pairs'])}** "
                 f"({z['exact_tp']}/{z['runtime_pairs']}). Exact recall over matched-route pairs: "
                 f"**{pct(z['exact_tp'], z['matched_route_pairs'])}** "
                 f"({z['exact_tp']}/{z['matched_route_pairs']}). Name-only recall over every pair: "
                 f"**{pct(z['name_only_tp'], z['runtime_pairs'])}**; over matched-route pairs: "
                 f"**{pct(z['name_only_tp'], z['matched_route_pairs'])}**. "
                 f"Name-only adds **{z['name_only_extra']}** pairs beyond exact.\n")
    lines.append('The analyzer produces **%d** pairs the framework does not run on matched routes, '
                 'plus **%d** pairs on analyzer-only routes: **%d** in total.\n' %
                 (z['exact_extra_on_matched'], z['analyzer_only_pairs'],
                  z['exact_extra_on_matched'] + z['analyzer_only_pairs']))
    lines.append('| Application | Framework pairs | Matched-route pairs | Exact | Name-only | Exact extra | Analyzer-only pairs |')
    lines.append('|---|---:|---:|---:|---:|---:|---:|')
    for x in [x for x in task4 if x['scope'] == 'combined']:
        lines.append(f"| {x['app']} | {x['runtime_pairs']} | {x['matched_route_pairs']} | {x['exact_tp']} | "
                     f"{x['name_only_tp']} | {x['exact_extra_on_matched']} | {x['analyzer_only_pairs']} |")
    lines.append(f"| **Total** | **{z['runtime_pairs']}** | **{z['matched_route_pairs']}** | **{z['exact_tp']}** | "
                 f"**{z['name_only_tp']}** | **{z['exact_extra_on_matched']}** | **{z['analyzer_only_pairs']}** |")
    lines.append('\nHTTP-only and including-WebSocket pair figures are identical because the ten '
                 'WebSocket endpoints resolve zero providers. HTTP-only route counts are ten lower '
                 '(1,951 vs 1,961 endpoints; 1,021 vs 1,030 matched routes). The CSV records both scopes.\n')

    lines.append('## Task 5 — Every missed pair\n')
    lines.append(f"Missed pairs classified here are the **{len(miss_rows)}** strict misses on routes "
                 f"the analyzer matched. The other **{totals['combined']['runtime_pairs'] - totals['combined']['matched_route_pairs']}** "
                 'framework pairs lie on routes the analyzer did not match at all; they are route-level '
                 'misses and have no provider-level cause in this scheme.\n')
    lines.append('### By cause\n')
    lines.append('| Cause | Pairs | Share |')
    lines.append('|---|---:|---:|')
    for c in CAUSE_ORDER:
        lines.append(f"| {c} | {causes[c]} | {pct(causes[c], len(miss_rows))} |")
    lines.append(f"| **Total** | **{sum(causes.values())}** | **100%** |\n")
    lines.append('### By what the missing provider supplies\n')
    lines.append('| Supply | Pairs | Share |')
    lines.append('|---|---:|---:|')
    for c in SUPPLY_ORDER:
        lines.append(f"| {c} | {supplies[c]} | {pct(supplies[c], len(miss_rows))} |")
    lines.append(f"| **Total** | **{sum(supplies.values())}** | **100%** |\n")
    lines.append('Licence and quota gates are counted as authorization, matching Table 3 of the '
                 'paper. `other` is the two rate-limit providers in notarobot63__excerpta.\n')
    lines.append(f"**{len(defs)} distinct provider definitions** (application, file, line, name) lie "
                 'behind the %d missed pairs.\n' % len(miss_rows))
    lines.append('| Pairs | Application | Provider | Definition | Cause | Supply |')
    lines.append('|---:|---|---|---|---|---|')
    for (app, f, line, prov, cause, supply), n in defs.most_common():
        lines.append(f"| {n} | {app} | `{prov}` | `{f}:{line}` | {cause} | {supply} |")

    lines.append('\n## Task 6 — Application-state providers\n')
    lines.append('Yes. Under the paper’s ambient-state form (a provider whose return reads '
                 '`request.app.state` or `request.state`), two applications declare such a provider. '
                 '`moy-boy__agenticdb-registry:app/state.py:21 get_app_state` returns '
                 '`request.app.state.app_state`; all 7 of its pairs are exact matches. '
                 '`mypaios__mypaios:src/auth_helpers.py:8 get_current_user` returns '
                 '`request.state.current_user`; 1 of its 14 pairs is an exact match, and the other '
                 '13 are on routes the analyzer did not match at all.\n')
    lines.append('`SquidSec__SquidC5` has two helpers that return `request.app.state.app_state` '
                 '(`src/squidc5/api/deps.py:13 get_state`, `src/squidc5/mcp/server.py:40 _get_state`), '
                 'but neither is used through `Depends`; they are called directly inside route bodies '
                 'or auth helpers, so they contribute no provider pairs.\n')
    lines.append('Additional providers read application state without returning the state object:\n')
    lines.append('| Application | Provider | Relation | Pairs | Matched-route pairs | Exact |')
    lines.append('|---|---|---|---:|---:|---:|')
    for app, prov, rel, pairs, matched, exact, note in state_rows[2:]:
        lines.append(f"| {app} | `{prov}` | {rel} | {pairs} | {matched} | {exact} |")
    lines.append('\nThe Mmodarre providers return facades cached on `request.app.state.facades`; '
                 'they are indirect ambient returns. Their routes did not match the analyzer, so '
                 'their zero recovery is route-level, not provider-level.\n')

    (OUT / 'README.md').write_text('\n'.join(lines) + '\n')

    print(json.dumps({
        'task1': t1, 'task3': t3, 'task4': totals,
        'missed_pairs_classified': len(miss_rows),
        'missed_pairs_route_level': totals['combined']['runtime_pairs'] - totals['combined']['matched_route_pairs'],
        'cause': dict(causes), 'supply': dict(supplies),
        'distinct_defs': len(defs),
    }, indent=2))


if __name__ == '__main__':
    main()
