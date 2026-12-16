"""Tasks B-F for extractor v2.2, computed from v2.2 output only.

Reads probe ground truth and the v2.2 analyzer outputs; writes new files under
analysis/out/extractor_v22/. Does not modify application source or frozen artefacts.
"""
from __future__ import annotations
import ast
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
OUT = ROOT / 'analysis/out/extractor_v22'
PROBE = ROOT / 'analysis/out/labelling/probe'
ANA = OUT / 'analyzer'
POSTHOC = ROOT / 'analysis/out/posthoc_prefix_join'
SHEET = ROOT / 'analysis/out/labelling/task_a_provider_labelling_sheet_split.csv'
WORK = Path('/home/zain_khan/Documents/fastapi/restoration/full_reprobe')
BUILTIN = {'/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc'}
INST = re.compile(r'([A-Za-z_][\w.]*) object at 0x[0-9a-f]+')
INST2 = re.compile(r'^<(.+?) object at 0x[0-9a-fA-F]+>$')

CAUSE_FACTORY = 'factory returns the provider'
CAUSE_INSTALLED = 'provider in an installed package'
CAUSE_EXTERNAL = 'project-internal provider recorded as external'
CAUSE_APPBUILD = 'provider defined inside the application-building function'
CAUSE_CALLABLE = 'callable object'
CAUSE_UNKNOWN = 'unknown'
CAUSE_ORDER = [CAUSE_FACTORY, CAUSE_INSTALLED, CAUSE_EXTERNAL,
               CAUSE_APPBUILD, CAUSE_CALLABLE, CAUSE_UNKNOWN]

SUPPLY_AUTH = 'authentication or authorization check'
SUPPLY_DB = 'database session or connection'
SUPPLY_CONFIG = 'configuration or settings'
SUPPLY_EXT = 'external service client'
SUPPLY_REQUEST = 'request parsing or validation'
SUPPLY_OTHER = 'other'
SUPPLY_UNKNOWN = 'unknown'
SUPPLY_ORDER = [SUPPLY_AUTH, SUPPLY_DB, SUPPLY_CONFIG, SUPPLY_EXT,
                SUPPLY_REQUEST, SUPPLY_OTHER, SUPPLY_UNKNOWN]

CAUSE_SLUG = {
    CAUSE_FACTORY: 'cause_factory_returns_the_provider',
    CAUSE_INSTALLED: 'cause_provider_in_installed_package',
    CAUSE_EXTERNAL: 'cause_project_internal_recorded_as_external',
    CAUSE_APPBUILD: 'cause_provider_defined_in_app_building_function',
    CAUSE_CALLABLE: 'cause_callable_object',
    CAUSE_UNKNOWN: 'cause_unknown',
}
SUPPLY_SLUG = {
    SUPPLY_AUTH: 'supply_authentication_authorization_check',
    SUPPLY_DB: 'supply_database_session_connection',
    SUPPLY_CONFIG: 'supply_configuration_settings',
    SUPPLY_EXT: 'supply_external_service_client',
    SUPPLY_REQUEST: 'supply_request_parsing_validation',
    SUPPLY_OTHER: 'supply_other',
    SUPPLY_UNKNOWN: 'supply_unknown',
}


def write_csv(path, rows, fieldnames=None):
    if fieldnames is None:
        fieldnames = list(rows[0].keys()) if rows else []
    with path.open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def route_key(r):
    ms = [m for m in r.get('methods', []) if m != 'HEAD']
    return (r.get('path', ''), tuple(sorted(ms)))


def name_of(q):
    m = INST.search(q or '')
    return (m.group(1) if m else (q or '')).rsplit('.', 1)[-1]


def provider_name(qual):
    m = INST2.match(qual or '')
    if m:
        return m.group(1).rsplit('.', 1)[-1]
    return (qual or '').rsplit('.', 1)[-1]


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


def rel_path(path, work_dir):
    if not path:
        return None, 'unresolved'
    p = Path(path).resolve()
    w = Path(work_dir).resolve()
    repo = (w / 'repo').resolve()
    try:
        return p.relative_to(repo).as_posix(), 'project'
    except Exception:
        pass
    try:
        return p.relative_to(w).as_posix(), 'environment'
    except Exception:
        return str(p), 'external'


def ast_def_line(path, name, hint):
    if not path or not name:
        return hint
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


def load_recs():
    return {r['repo']: r for r in
            (json.loads(l) for l in open(ROOT / 'analysis/out/labelling/probe_results.jsonl', encoding='utf-8') if l.strip())}


def load_analysis():
    """Return per-app runtime/analyzer routes and an unresolved-pair list."""
    recs = load_recs()
    apps = {}
    unresolved = []
    for app in sorted(recs):
        rec = recs[app]
        repo_dir = Path(rec['work_dir']) / 'repo'
        rt = json.loads((PROBE / f'{app}.json').read_text())
        an = json.loads((ANA / f'{app}.json').read_text())
        R = [r for r in rt['routes'] if r.get('path') not in BUILTIN]
        A = [r for r in an['routes'] if r.get('path') not in BUILTIN]
        apps[app] = {'rec': rec, 'repo': repo_dir, 'rt': rt, 'an': an, 'R': R, 'A': A}
        rmap = defaultdict(list)
        amap = defaultdict(list)
        for r in R:
            rmap[route_key(r)].append(r)
        for a in A:
            amap[route_key(a)].append(a)
        for key, rl in rmap.items():
            al = amap.get(key, [])
            n = min(len(rl), len(al))
            for i in range(n):
                rr, aa = rl[i], al[i]
                rc = Counter(rt_key(p, repo_dir) for p in rr.get('providers', []))
                ac = Counter(an_key(p) for p in aa.get('providers', []))
                for k, cnt in (rc - ac).items():
                    for _ in range(cnt):
                        prov = next(p for p in rr.get('providers', []) if rt_key(p, repo_dir) == k)
                        unresolved.append({
                            'application': app,
                            'route': key[0],
                            'methods': ','.join(key[1]),
                            'key': k,
                            'provider_name': k[-1],
                            'qualified': prov.get('qualified', ''),
                            'runtime_file': prov.get('file') or '',
                            'runtime_line': prov.get('line') if prov.get('line') is not None else '',
                            'handler': aa.get('endpoint', ''),
                            'handler_file': aa.get('file', ''),
                            'handler_line': aa.get('line', ''),
                            'rr': rr,
                            'aa': aa,
                        })
    return recs, apps, unresolved


# Fresh classification, built by reading the code and runtime probe records for all
# 22 distinct provider definitions that appear in the 473 unresolved pairs.
LABELS = {
    ('ChrysFu__hermes-feishu-a2a', ('LOCAL', 'src/hermes_a2a/api.py', 56, 'require_internal')): {
        'cause': CAUSE_APPBUILD, 'supply': SUPPLY_AUTH,
        'def_file': 'src/hermes_a2a/api.py', 'def_line': 56,
        'evidence': 'require_internal is defined inside create_app; analyzer emits an unresolved provider with no definition.'},
    ('Secure-Sleuths__DHRUVA', ('EXT', 'HTTPBearer')): {
        'cause': CAUSE_INSTALLED, 'supply': SUPPLY_AUTH,
        'def_file': 'venv/lib/python3.12/site-packages/fastapi/security/http.py', 'def_line': 222,
        'evidence': 'HTTPBearer is in the installed FastAPI package; runtime records additional HTTPBearer instances that the analyzer does not.'},
    ('Secure-Sleuths__DHRUVA', ('LOCAL', 'src/api/auth.py', 211, 'verify_jwt')): {
        'cause': CAUSE_FACTORY, 'supply': SUPPLY_AUTH,
        'def_file': 'src/api/auth.py', 'def_line': 211,
        'evidence': 'Reached through closures returned by require_role / require_cross_tenant_authority; analyzer stops at the factory call and records an empty unresolved provider.'},
    ('Secure-Sleuths__DHRUVA', ('LOCAL', 'src/api/auth.py', 286, '_check')): {
        'cause': CAUSE_FACTORY, 'supply': SUPPLY_AUTH,
        'def_file': 'src/api/auth.py', 'def_line': 286,
        'evidence': 'Nested _check returned by require_role (src/api/auth.py:264); analyzer records an empty unresolved provider.'},
    ('Secure-Sleuths__DHRUVA', ('LOCAL', 'src/api/auth.py', 379, '_check')): {
        'cause': CAUSE_FACTORY, 'supply': SUPPLY_AUTH,
        'def_file': 'src/api/auth.py', 'def_line': 379,
        'evidence': 'Nested _check returned by require_cross_tenant_authority (src/api/auth.py:355).'},
    ('Secure-Sleuths__DHRUVA', ('LOCAL', 'src/api/feature_gates.py', 45, '_check')): {
        'cause': CAUSE_FACTORY, 'supply': SUPPLY_AUTH,
        'def_file': 'src/api/feature_gates.py', 'def_line': 45,
        'evidence': 'Nested _check returned by require_license_feature (src/api/feature_gates.py:40); license entitlement gate.'},
    ('Secure-Sleuths__DHRUVA', ('LOCAL', 'src/api/feature_gates.py', 210, '_check')): {
        'cause': CAUSE_FACTORY, 'supply': SUPPLY_AUTH,
        'def_file': 'src/api/feature_gates.py', 'def_line': 210,
        'evidence': 'Nested _check returned by require_user_quota (src/api/feature_gates.py:208); user quota gate.'},
    ('SquidSec__SquidC5', ('LOCAL', 'src/squidc5/api/deps.py', 37, 'dependency')): {
        'cause': CAUSE_FACTORY, 'supply': SUPPLY_AUTH,
        'def_file': 'src/squidc5/api/deps.py', 'def_line': 37,
        'evidence': 'Nested dependency returned by require_scope (src/squidc5/api/deps.py:36); analyzer records an empty unresolved provider.'},
    ('Thepizzapie__BuildersGate', ('LOCAL', 'bgate_ui/api.py', 227, 'Page')): {
        'cause': CAUSE_CALLABLE, 'supply': SUPPLY_REQUEST,
        'def_file': 'bgate_ui/api.py', 'def_line': 227,
        'evidence': 'Class Page used as a callable dependency; __init__ declares bounded Query parameters; analyzer emits no provider.'},
    ('breim__TAlib-altcoins-api', ('EXT', 'get_settings')): {
        'cause': CAUSE_INSTALLED, 'supply': SUPPLY_CONFIG,
        'def_file': 'venv/lib/python3.12/site-packages/talib_altcoins_api/core/config.py', 'def_line': 66,
        'evidence': 'Running app imports the installed talib_altcoins_api copy; get_settings is an lru_cache wrapper there and the analyzer points at the repository src/ copy.'},
    ('edp5__kompagnon-algo', ('LOCAL', 'src/db/session.py', 21, 'get_db')): {
        'cause': CAUSE_EXTERNAL, 'supply': SUPPLY_DB,
        'def_file': 'src/db/session.py', 'def_line': 21,
        'evidence': 'Analyzer records session.get_db at <external> although it is defined in the app.'},
    ('ejupi-djenis30__careeros-local', ('EXT', 'OAuth2PasswordRequestForm')): {
        'cause': CAUSE_INSTALLED, 'supply': SUPPLY_REQUEST,
        'def_file': 'venv/lib/python3.12/site-packages/fastapi/security/oauth2.py', 'def_line': 14,
        'evidence': 'FastAPI OAuth2PasswordRequestForm class in the installed package; runtime includes it from form_data: OAuth2PasswordRequestForm = Depends(); analyzer has no record for it.'},
    ('mrwogu__factory-droid-openai', ('EXT', 'HTTPBearer')): {
        'cause': CAUSE_INSTALLED, 'supply': SUPPLY_AUTH,
        'def_file': 'venv/lib/python3.12/site-packages/fastapi/security/http.py', 'def_line': 224,
        'evidence': 'FastAPI HTTPBearer instance in the installed package (auto_error=False); analyzer records only the unresolved require_auth decorator provider.'},
    ('mrwogu__factory-droid-openai', ('LOCAL', 'src/factory_droid_openai/app.py', 1005, 'require_auth')): {
        'cause': CAUSE_APPBUILD, 'supply': SUPPLY_AUTH,
        'def_file': 'src/factory_droid_openai/app.py', 'def_line': 1005,
        'evidence': 'require_auth is defined inside create_app; analyzer emits an unresolved provider with no definition.'},
    ('mypaios__mypaios', ('LOCAL', 'core/middleware.py', 20, 'require_admin')): {
        'cause': CAUSE_UNKNOWN, 'supply': SUPPLY_AUTH,
        'def_file': 'core/middleware.py', 'def_line': 20,
        'evidence': 'Module-level project-provider used in APIRouter(dependencies=[Depends(require_admin)]) inside setup_embedding_routes (routes/embedding_routes.py:118); analyzer emits no provider and none of the other listed causes describes this omission.'},
    ('notarobot63__excerpta', ('LOCAL', 'app/demo.py', 466, 'dependency')): {
        'cause': CAUSE_FACTORY, 'supply': SUPPLY_OTHER,
        'def_file': 'app/demo.py', 'def_line': 466,
        'evidence': 'Nested dependency returned by demo_rate_limit (app/demo.py:457); applies demo-mode rate limiter.'},
    ('notarobot63__excerpta', ('LOCAL', 'app/ratelimit.py', 50, 'dependency')): {
        'cause': CAUSE_FACTORY, 'supply': SUPPLY_OTHER,
        'def_file': 'app/ratelimit.py', 'def_line': 50,
        'evidence': 'Nested dependency returned by rate_limit (app/ratelimit.py:48); request rate limiter.'},
    ('rmayen__halotrace', ('EXT', 'get_settings')): {
        'cause': CAUSE_CALLABLE, 'supply': SUPPLY_CONFIG,
        'def_file': 'app/config.py', 'def_line': 27,
        'evidence': 'lru_cache wrapper around local app.config.get_settings; runtime records raw file as null and analyzer records the wrapped function at line 28.'},
    ('rmayen__halotrace', ('LOCAL', 'app/database.py', 34, 'get_db')): {
        'cause': CAUSE_EXTERNAL, 'supply': SUPPLY_DB,
        'def_file': 'app/database.py', 'def_line': 34,
        'evidence': 'Analyzer records app.dependencies.get_db at <external> although the provider is defined in the app.'},
    ('tbdavid2019__telegram-bot-summary', ('LOCAL', 'app/api.py', 45, 'verify_token')): {
        'cause': CAUSE_UNKNOWN, 'supply': SUPPLY_AUTH,
        'def_file': 'app/api.py', 'def_line': 45,
        'evidence': 'Runtime provider is app/api.py:45; repository also has root api.py:45 with the same function. Analyzer records api.py:45, a duplicate-module path ambiguity.'},
    ('toineenzo__tprint', ('LOCAL', 'app/auth.py', 33, 'require_api_auth')): {
        'cause': CAUSE_EXTERNAL, 'supply': SUPPLY_AUTH,
        'def_file': 'app/auth.py', 'def_line': 33,
        'evidence': 'Analyzer records auth.require_api_auth at <external> although it is defined in the app.'},
    ('toineenzo__tprint', ('LOCAL', 'app/auth.py', 50, 'require_session_auth')): {
        'cause': CAUSE_EXTERNAL, 'supply': SUPPLY_AUTH,
        'def_file': 'app/auth.py', 'def_line': 50,
        'evidence': 'Analyzer records auth.require_session_auth at <external> although it is defined in the app.'},
}


def task_b_c(apps, unresolved):
    # Per-app recovery from v2.2 alone.
    per_app = []
    totals = defaultdict(int)
    for app in sorted(apps):
        d = apps[app]
        rec, repo_dir = d['rec'], d['repo']
        R, A = d['R'], d['A']
        rmap = defaultdict(list)
        amap = defaultdict(list)
        for r in R:
            rmap[route_key(r)].append(r)
        for a in A:
            amap[route_key(a)].append(a)
        matched_routes = framework_pairs = matched_route_pairs = 0
        exact = name_only = exact_extra = name_extra = 0
        for key, rl in rmap.items():
            al = amap.get(key, [])
            n = min(len(rl), len(al))
            matched_routes += n
            for i in range(n):
                rr, aa = rl[i], al[i]
                rc = Counter(rt_key(p, repo_dir) for p in rr.get('providers', []))
                ac = Counter(an_key(p) for p in aa.get('providers', []))
                rn = Counter(x[-1] for x in rc.elements())
                ann = Counter(x[-1] for x in ac.elements())
                framework_pairs += sum(rc.values())
                matched_route_pairs += sum(rc.values())
                exact += sum((rc & ac).values())
                name_only += sum((rn & ann).values())
                exact_extra += sum((ac - rc).values())
                name_extra += sum((ann - rn).values())
            for rr in rl[n:]:
                framework_pairs += len(rr.get('providers', []))
        analyzer_only_exact = 0
        analyzer_only_name = 0
        for key, al in amap.items():
            n = len(rmap.get(key, []))
            for aa in al[n:]:
                analyzer_only_exact += len({an_key(p) for p in aa.get('providers', [])})
                analyzer_only_name += len({name_of(p.get('qualified', '')) for p in aa.get('providers', [])})
        unresolved_pairs = framework_pairs - exact
        row = {
            'application': app,
            'runtime_routes': len(R),
            'analyzer_routes': len(A),
            'matched_routes': matched_routes,
            'framework_pairs': framework_pairs,
            'matched_route_pairs': matched_route_pairs,
            'exact_matches': exact,
            'name_only_matches': name_only,
            'unresolved': unresolved_pairs,
            'name_only_unresolved': framework_pairs - name_only,
            'analyzer_extra_pairs_on_matched': exact_extra,
            'analyzer_name_only_extra_pairs_on_matched': name_extra,
            'analyzer_only_route_pairs': analyzer_only_exact,
            'analyzer_only_route_name_only_pairs': analyzer_only_name,
            'analyzer_pairs_not_run_total': exact_extra + analyzer_only_exact,
            'exact_precision_matched_pct': round(100 * exact / (exact + exact_extra), 4) if (exact + exact_extra) else None,
            'name_only_precision_matched_pct': round(100 * name_only / (name_only + name_extra), 4) if (name_only + name_extra) else None,
            'exact_precision_including_analyzer_only_pct': round(100 * exact / (exact + exact_extra + analyzer_only_exact), 4) if (exact + exact_extra + analyzer_only_exact) else None,
            'name_only_precision_including_analyzer_only_pct': round(100 * name_only / (name_only + name_extra + analyzer_only_name), 4) if (name_only + name_extra + analyzer_only_name) else None,
        }
        per_app.append(row)
        for k in row:
            if k != 'application' and not k.endswith('_pct'):
                totals[k] += row[k]
    total_row = {'application': 'TOTAL'}
    for k in per_app[0]:
        if k == 'application':
            continue
        if k.endswith('_pct'):
            continue
        total_row[k] = totals[k]
    total_row['exact_precision_matched_pct'] = round(100 * totals['exact_matches'] / (totals['exact_matches'] + totals['analyzer_extra_pairs_on_matched']), 4)
    total_row['name_only_precision_matched_pct'] = round(100 * totals['name_only_matches'] / (totals['name_only_matches'] + totals['analyzer_name_only_extra_pairs_on_matched']), 4)
    total_row['exact_precision_including_analyzer_only_pct'] = round(100 * totals['exact_matches'] / (totals['exact_matches'] + totals['analyzer_extra_pairs_on_matched'] + totals['analyzer_only_route_pairs']), 4)
    total_row['name_only_precision_including_analyzer_only_pct'] = round(100 * totals['name_only_matches'] / (totals['name_only_matches'] + totals['analyzer_name_only_extra_pairs_on_matched'] + totals['analyzer_only_route_name_only_pairs']), 4)
    # Keep same field order as per_app.
    total_row = {k: total_row[k] for k in per_app[0]}
    out_rows = per_app + [total_row]
    write_csv(OUT / 'task_c_recovery_per_app.csv', out_rows)

    # Pooled file mirrors the TOTAL row.
    write_csv(OUT / 'task_c_recovery_pooled.csv', [total_row])

    # Task B verification against the documented posthoc result.
    ph_rows = {r['application']: r for r in csv.DictReader(open(POSTHOC / 'recovery_per_app.csv', encoding='utf-8'))}
    comp = []
    mismatches = []
    for row in per_app:
        p = ph_rows[row['application']]
        expected = {
            'runtime_pairs': int(p['runtime_pairs']),
            'matched_route_pairs': int(p['matched_route_pairs']),
            'exact_tp': int(p['exact_tp']),
            'name_only_tp': int(p['name_only_tp']),
            'unresolved': int(p['runtime_pairs']) - int(p['exact_tp']),
            'analyzer_extra_on_matched': int(p['exact_extra_on_matched']),
            'analyzer_only_route_pairs': int(p['analyzer_only_route_pairs']),
        }
        got = {
            'runtime_pairs': row['framework_pairs'],
            'matched_route_pairs': row['matched_route_pairs'],
            'exact_tp': row['exact_matches'],
            'name_only_tp': row['name_only_matches'],
            'unresolved': row['unresolved'],
            'analyzer_extra_on_matched': row['analyzer_extra_pairs_on_matched'],
            'analyzer_only_route_pairs': row['analyzer_only_route_pairs'],
        }
        ok = expected == got
        if not ok:
            mismatches.append({'application': row['application'], 'expected': expected, 'got': got})
        comp.append({'application': row['application'], 'matches_posthoc': str(ok).lower(), **{f'v22_{k}': v for k, v in got.items()}, **{f'posthoc_{k}': v for k, v in expected.items()}})
    write_csv(OUT / 'task_b_v22_vs_posthoc_recovery.csv', comp)
    # Route-level multiset comparison (including providers).
    def full_key(r):
        return (r.get('path', ''), tuple(sorted(r.get('methods', []))), r.get('endpoint', ''),
                r.get('file', ''), r.get('line', 0), json.dumps(r.get('providers', []), sort_keys=True),
                bool(r.get('is_async', False)), bool(r.get('unresolved', False)), r.get('reason', ''))
    route_summary = {}
    total_pair_bearing_diffs = 0
    total_zero_provider_diffs = 0
    for app in sorted(apps):
        a = Counter(full_key(r) for r in apps[app]['A'])
        b = Counter(full_key(r) for r in json.loads((POSTHOC / 'analyzer' / f'{app}.json').read_text())['routes']
                    if r.get('path') not in BUILTIN)
        only_a = a - b
        only_b = b - a
        pair_diffs = sum(n for k, n in only_a.items() if k[5] != '[]')
        zero_diffs = sum(n for k, n in only_a.items() if k[5] == '[]')
        total_pair_bearing_diffs += pair_diffs
        total_zero_provider_diffs += zero_diffs
        if a != b:
            route_summary[app] = {
                'v22_only_records': sum(only_a.values()), 'posthoc_only_records': sum(only_b.values()),
                'pair_bearing_path_provider_differences': pair_diffs,
                'zero_provider_path_differences': zero_diffs,
            }
    verification = {
        'recovery_totals': {
            'framework_pairs': totals['framework_pairs'],
            'matched_route_pairs': totals['matched_route_pairs'],
            'exact_matches': totals['exact_matches'],
            'name_only_matches': totals['name_only_matches'],
            'unresolved': totals['unresolved'],
            'name_only_unresolved': totals['name_only_unresolved'],
            'analyzer_extra_on_matched': totals['analyzer_extra_pairs_on_matched'],
            'analyzer_only_route_pairs': totals['analyzer_only_route_pairs'],
        },
        'expected_posthoc': {'exact_matches': 938, 'name_only_matches': 1022, 'unresolved': 473},
        'recovery_matches_posthoc': not mismatches,
        'recovery_mismatches': mismatches,
        'route_level': {
            'pair_bearing_path_provider_differences': total_pair_bearing_diffs,
            'zero_provider_path_differences': total_zero_provider_diffs,
            'apps_with_zero_provider_path_differences': route_summary,
            'note': 'v2.2 joins prefixes on all routes; the posthoc correction only remapped the 456 pair-bearing unmatched endpoints. All pair-bearing routes and provider records agree; differences are zero-provider routes whose paths v2.2 also corrected.',
        },
    }
    (OUT / 'task_b_verification.json').write_text(json.dumps(verification, indent=2) + '\n')
    assert not mismatches
    assert totals['framework_pairs'] == 1411 and totals['exact_matches'] == 938 and totals['name_only_matches'] == 1022 and totals['unresolved'] == 473
    return per_app, total_row, verification


def task_d(unresolved, app_names):
    rows = []
    missing = []
    for p in unresolved:
        lab = LABELS.get((p['application'], p['key']))
        if lab is None:
            missing.append((p['application'], p['key']))
            continue
        row = {
            'application': p['application'],
            'route': p['route'],
            'methods': p['methods'],
            'provider_name': p['provider_name'],
            'provider_qualified': p['qualified'],
            'runtime_file': p['runtime_file'],
            'runtime_line': p['runtime_line'],
            'handler_file': p['handler_file'],
            'handler_line': p['handler_line'],
            'def_file': lab['def_file'],
            'def_line': lab['def_line'],
            'cause': lab['cause'],
            'supply': lab['supply'],
            'evidence': lab['evidence'],
        }
        rows.append(row)
    if missing:
        raise SystemExit(f'missing Task D labels for {len(missing)} keys: {sorted(set(missing))[:10]}')
    rows.sort(key=lambda r: (r['application'], r['route'], r['methods'], r['provider_name'], r['def_file'], r['def_line']))
    write_csv(OUT / 'task_d_unresolved_pairs.csv', rows)
    assert len(rows) == 473
    assert len({(r['application'], r['def_file'], int(r['def_line']), r['provider_name']) for r in rows}) == len(LABELS) == 22
    assert len({(r['application'], r['def_file'], int(r['def_line']), r['provider_name']) for r in rows}) == 22

    def defs_set(rs):
        return {(r['application'], r['def_file'], int(r['def_line']), r['provider_name']) for r in rs}

    by_cause = []
    for c in CAUSE_ORDER:
        rs = [r for r in rows if r['cause'] == c]
        by_cause.append({
            'cause': c,
            'pairs': len(rs),
            'share_of_unresolved_pct': round(100 * len(rs) / len(rows), 4) if rows else 0,
            'distinct_provider_definitions': len(defs_set(rs)),
        })
    write_csv(OUT / 'task_d_by_cause.csv', by_cause)
    by_supply = []
    for s in SUPPLY_ORDER:
        rs = [r for r in rows if r['supply'] == s]
        by_supply.append({
            'supply': s,
            'pairs': len(rs),
            'share_of_unresolved_pct': round(100 * len(rs) / len(rows), 4) if rows else 0,
            'distinct_provider_definitions': len(defs_set(rs)),
        })
    write_csv(OUT / 'task_d_by_supply.csv', by_supply)

    # Cross-tab.
    cross = []
    for c in CAUSE_ORDER:
        for s in SUPPLY_ORDER:
            n = sum(1 for r in rows if r['cause'] == c and r['supply'] == s)
            if n:
                cross.append({'cause': c, 'supply': s, 'pairs': n})
    write_csv(OUT / 'task_d_cause_supply_crosstab.csv', cross)

    # Definitions table.
    defs = {}
    for r in rows:
        k = (r['application'], r['def_file'], int(r['def_line']), r['provider_name'])
        d = defs.setdefault(k, {
            'application': r['application'], 'provider_name': r['provider_name'],
            'def_file': r['def_file'], 'def_line': int(r['def_line']),
            'cause': r['cause'], 'supply': r['supply'], 'pairs': 0,
            'evidence': r['evidence'],
        })
        d['pairs'] += 1
    def_rows = sorted(defs.values(), key=lambda d: (-d['pairs'], d['application'], d['def_file'], d['def_line'], d['provider_name']))
    write_csv(OUT / 'task_d_definitions.csv', def_rows)

    # Per-app wide table (all 24 applications, including zero-unresolved ones).
    per_app = []
    for app in sorted(app_names):
        rs = [r for r in rows if r['application'] == app]
        row = {'application': app, 'unresolved_pairs': len(rs),
               'distinct_provider_definitions': len(defs_set(rs))}
        for c in CAUSE_ORDER:
            row[CAUSE_SLUG[c]] = sum(1 for r in rs if r['cause'] == c)
        for s in SUPPLY_ORDER:
            row[SUPPLY_SLUG[s]] = sum(1 for r in rs if r['supply'] == s)
        per_app.append(row)
    write_csv(OUT / 'task_d_per_app.csv', per_app)

    # Pooled all 24 applications and excluding Secure-Sleuths__DHRUVA (23 apps).
    pooled = []
    for scope, scope_apps in [
        ('all_24_applications', sorted(app_names)),
        ('excluding_Secure-Sleuths__DHRUVA', [a for a in sorted(app_names) if a != 'Secure-Sleuths__DHRUVA']),
    ]:
        apps_n = len(scope_apps)
        rs = [r for r in rows if r['application'] in set(scope_apps)]
        row = {
            'scope': scope, 'applications': apps_n,
            'unresolved_pairs': len(rs),
            'distinct_provider_definitions': len(defs_set(rs)),
        }
        for c in CAUSE_ORDER:
            row[CAUSE_SLUG[c]] = sum(1 for r in rs if r['cause'] == c)
        for s in SUPPLY_ORDER:
            row[SUPPLY_SLUG[s]] = sum(1 for r in rs if r['supply'] == s)
        pooled.append(row)
    write_csv(OUT / 'task_d_pooled.csv', pooled)

    assert sum(x['pairs'] for x in by_cause) == 473
    assert sum(x['pairs'] for x in by_supply) == 473
    return rows, by_cause, by_supply, def_rows, per_app, pooled


def call_name(expr):
    if isinstance(expr, ast.Name):
        return expr.id
    if isinstance(expr, ast.Attribute):
        return expr.attr
    return None


def find_func(tree, name, hint):
    nodes = [n for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name]
    if not nodes:
        return None
    def start(n):
        return min([n.lineno] + [d.lineno for d in getattr(n, 'decorator_list', [])])
    return min(nodes, key=lambda n: abs(start(n) - (hint or n.lineno)))


def is_literal_expr(v):
    if isinstance(v, ast.Constant):
        return True
    if isinstance(v, (ast.List, ast.Tuple, ast.Set)):
        return all(is_literal_expr(e) for e in v.elts)
    if isinstance(v, ast.UnaryOp) and isinstance(v.operand, ast.Constant):
        return True
    return False


def describe_value(v):
    if is_literal_expr(v):
        try:
            return f'literal:{ast.literal_eval(v)!r}'
        except Exception:
            return f'literal:{ast.unparse(v)}'
    return type(v).__name__


def classify_call(call, src):
    values = list(call.args) + [kw.value for kw in call.keywords]
    if not values:
        return 'no_arguments', ''
    if all(is_literal_expr(v) for v in values):
        return 'all_static', ';'.join(describe_value(v) for v in values)
    text = ast.unparse(call)
    if re.search(r'(\bsettings\b|\bconfig\b|os\.environ|os\.getenv|\bgetenv\b|\benv\b)', text):
        return 'from_config_or_env', ';'.join(describe_value(v) for v in values)
    if re.search(r'(\brequest\b|\bstate\b|\bsession\b|\bcurrent_user\b|\bapp\b)', text):
        return 'from_runtime_state', ';'.join(describe_value(v) for v in values)
    return 'unknown', ';'.join(describe_value(v) for v in values)


def task_e(unresolved):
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
        'SquidSec__SquidC5': {
            'require_scope': 'src/squidc5/api/deps.py',
        },
    }

    def factory_for(pair, route_quals):
        q = pair['qualified']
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
        if 'require_scope.<locals>.dependency' in q:
            return 'require_scope'
        if q.endswith('verify_jwt'):
            if any('require_cross_tenant_authority.<locals>._check' in x for x in route_quals):
                return 'require_cross_tenant_authority'
            return 'require_role'
        return None

    byroute = defaultdict(list)
    for p in unresolved:
        byroute[(p['application'], p['route'], p['methods'])].append(p['qualified'])
    factory_pairs = []
    for p in unresolved:
        fac = factory_for(p, byroute[(p['application'], p['route'], p['methods'])])
        if fac is not None:
            factory_pairs.append((p, fac))

    fdef = {}
    for app, files in FACTORY_FILES.items():
        repo = WORK / app / 'repo'
        for fac, rel in files.items():
            tree = ast.parse((repo / rel).read_text(encoding='utf-8', errors='replace'))
            nodes = [n for n in ast.walk(tree)
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == fac]
            fdef[(app, fac)] = (rel, nodes[0].lineno if nodes else None)

    rows = []
    failures = []
    for p, fac in factory_pairs:
        app = p['application']
        rr = p['rr']
        ep = rr.get('endpoint') or {}
        repo = WORK / app / 'repo'
        if ep.get('has_wrapped') and ep.get('wrapped_file'):
            hfile = Path(ep['wrapped_file']).resolve().relative_to(repo.resolve()).as_posix()
            hname = ep.get('wrapped_name')
            hint = ep.get('wrapped_line')
        else:
            f = ep.get('code_file') or ep.get('file')
            hfile = Path(f).resolve().relative_to(repo.resolve()).as_posix() if f else ''
            hname = ep.get('code_name') or ep.get('name')
            hint = ep.get('code_firstlineno') or ep.get('line')
        src = (repo / hfile).read_text(encoding='utf-8', errors='replace')
        tree = ast.parse(src)
        fn = find_func(tree, hname, hint)
        if fn is None:
            failures.append((app, p['route'], fac, hfile, hname, 'no handler function'))
            continue
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and call_name(n.func) == fac]
        if not calls:
            allcalls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and call_name(n.func) == fac]
            if len(allcalls) == 1:
                calls = allcalls
            else:
                failures.append((app, p['route'], fac, hfile, hname, f'no unique calls ({len(allcalls)})'))
                continue
        if len(calls) != 1:
            failures.append((app, p['route'], fac, hfile, hname, f'multiple calls ({len(calls)})'))
            continue
        call = calls[0]
        quote = ast.get_source_segment(src, call) or ''
        cat, argsum = classify_call(call, src)
        lab = LABELS[(app, p['key'])]
        rows.append({
            'application': app,
            'route': p['route'],
            'methods': p['methods'],
            'provider_name': p['provider_name'],
            'provider_qualified': p['qualified'],
            'provider_def_file': lab['def_file'],
            'provider_def_line': lab['def_line'],
            'factory_definition': fac,
            'factory_def_file': fdef[(app, fac)][0],
            'factory_def_line': fdef[(app, fac)][1],
            'call_site_file': hfile,
            'call_site_line': call.lineno,
            'call_site_quote': quote,
            'argument_classification': cat,
            'argument_summary': argsum,
        })
    if failures:
        raise SystemExit(f'Task E call-site failures: {len(failures)}: {failures[:5]}')
    rows.sort(key=lambda r: (r['application'], r['factory_definition'], r['route'], r['methods'], r['provider_name'], r['call_site_file'], r['call_site_line']))
    assert len(rows) == 298
    write_csv(OUT / 'task_e_factory_pairs.csv', rows)

    sites = {}
    for r in rows:
        key = (r['application'], r['factory_definition'], r['factory_def_file'], r['factory_def_line'],
               r['call_site_file'], r['call_site_line'], r['call_site_quote'], r['argument_classification'])
        sites.setdefault(key, {'pairs': 0})['pairs'] += 1
    site_rows = []
    for (app, fac, ffile, fline, cf, cl, quote, cat), v in sorted(sites.items(), key=lambda x: (x[0][0], x[0][1], x[0][4], x[0][5])):
        site_rows.append({
            'application': app,
            'factory_definition': fac,
            'factory_def_file': ffile,
            'factory_def_line': fline,
            'call_site_file': cf,
            'call_site_line': cl,
            'call_site_quote': quote,
            'pairs_at_site': v['pairs'],
            'argument_classification': cat,
        })
    write_csv(OUT / 'task_e_factory_call_sites.csv', site_rows)

    summary = []
    for app, fac in sorted({(r['application'], r['factory_definition']) for r in rows}):
        rs = [r for r in rows if r['application'] == app and r['factory_definition'] == fac]
        cats = Counter(r['argument_classification'] for r in rs)
        lost = sorted({(r['provider_name'], r['provider_def_file'], int(r['provider_def_line'])) for r in rs})
        ffile, fline = fdef[(app, fac)]
        summary.append({
            'application': app,
            'factory_definition': fac,
            'factory_def_file': ffile,
            'factory_def_line': fline,
            'pairs': len(rs),
            'distinct_call_sites': len({(r['call_site_file'], r['call_site_line']) for r in rs}),
            'distinct_quote_expressions': ' || '.join(sorted({r['call_site_quote'] for r in rs})),
            'distinct_lost_provider_definitions': len(lost),
            'lost_provider_definitions': '; '.join(f'{n} @ {f}:{l}' for n, f, l in lost),
            'argument_classification': ';'.join(f'{k}:{v}' for k, v in sorted(cats.items())),
        })
    write_csv(OUT / 'task_e_factory_summary.csv', summary)

    breakdown = []
    for cat in ['all_static', 'from_config_or_env', 'from_runtime_state', 'no_arguments', 'unknown']:
        rs = [r for r in rows if r['argument_classification'] == cat]
        breakdown.append({
            'argument_classification': cat,
            'pairs': len(rs),
            'distinct_factory_definitions': len({(r['application'], r['factory_definition']) for r in rs}),
            'distinct_call_sites': len({(r['application'], r['factory_definition'], r['call_site_file'], r['call_site_line']) for r in rs}),
            'distinct_quote_expressions': len({r['call_site_quote'] for r in rs}),
            'factory_definitions': '; '.join(sorted({f"{r['application']}::{r['factory_definition']}" for r in rs})),
        })
    write_csv(OUT / 'task_e_argument_breakdown.csv', breakdown)
    assert sum(x['pairs'] for x in breakdown) == 298
    return rows, site_rows, summary, breakdown


def task_f(apps):
    recs = load_recs()
    sheet_rows = list(csv.DictReader(open(SHEET, encoding='utf-8')))
    sheet_defs = {}
    for r in sheet_rows:
        k = (r['application'], r['provider_name'], r['definition_file'], int(r['definition_line']))
        sd = sheet_defs.setdefault(k, {
            'definition_id': r['definition_id'],
            'sheet_rows': 0,
        })
        sd['sheet_rows'] += 1
    # provider detail_key -> canonical definition key
    det_to_def = {}
    for app in sorted(p.stem for p in PROBE.glob('*.json')):
        data = json.loads((PROBE / f'{app}.json').read_text())
        work = str(WORK / app)
        for dk, det in (data.get('provider_details') or {}).items():
            dfile, dscope = rel_path(det.get('definition_file'), work)
            pname = provider_name(det.get('qualified', ''))
            ddef = ast_def_line(det.get('definition_file'), pname, det.get('definition_line'))
            det_to_def[(app, dk)] = (app, pname, dfile, ddef, dscope)

    def defs_for_routes(app, routes):
        out = set()
        for r in routes:
            for p in r.get('providers', []):
                out.add(det_to_def[(app, p['detail_key'])][:4])
        return out

    mapping = list(csv.DictReader(open(POSTHOC / 'prefix_join_route_mapping.csv', encoding='utf-8')))
    new_keys = defaultdict(set)
    for m in mapping:
        ms = tuple(sorted(x for x in m['framework_methods'].split(',') if x and x != 'HEAD'))
        new_keys[m['application']].add((m['framework_path'], ms))

    allprobe = set()
    matched = set()
    newly = set()
    before = set()
    for app in sorted(apps):
        d = apps[app]
        allprobe |= defs_for_routes(app, d['R'])
        rmap = defaultdict(list)
        amap = defaultdict(list)
        for r in d['R']:
            rmap[route_key(r)].append(r)
        for a in d['A']:
            amap[route_key(a)].append(a)
        for key, rl in rmap.items():
            n = min(len(rl), len(amap.get(key, [])))
            for i in range(n):
                defs = defs_for_routes(app, [rl[i]])
                matched |= defs
                if key in new_keys[app]:
                    newly |= defs
                else:
                    before |= defs
    newly_only = newly - before
    # Definitions reachable after correction equal all probe definitions in this benchmark.
    missing = sorted(set(sheet_defs) - allprobe)
    extra = sorted(allprobe - set(sheet_defs))
    check_rows = []
    for k in sorted(allprobe | set(sheet_defs)):
        app, pname, dfile, dline = k
        sd = sheet_defs.get(k)
        check_rows.append({
            'application': app,
            'provider_name': pname,
            'definition_file': dfile,
            'definition_line': dline,
            'definition_id': sd['definition_id'] if sd else '',
            'sheet_row_count': sd['sheet_rows'] if sd else 0,
            'on_71_row_sheet': 'yes' if sd else 'no',
            'reachable_before_correction': 'yes' if k in before else 'no',
            'reachable_after_correction': 'yes' if k in matched else 'no',
            'newly_reachable_by_prefix_join': 'yes' if k in newly else 'no',
            'only_newly_reachable': 'yes' if k in newly_only else 'no',
        })
    write_csv(OUT / 'task_f_provider_definition_check.csv', check_rows)
    newly_rows = [r for r in check_rows if r['newly_reachable_by_prefix_join'] == 'yes']
    write_csv(OUT / 'task_f_newly_reachable_definitions.csv', newly_rows)
    summary = {
        'sheet_file': str(SHEET.relative_to(ROOT)),
        'sheet_rows': len(sheet_rows),
        'sheet_distinct_definitions': len(sheet_defs),
        'runtime_distinct_definitions_all_probe_routes': len(allprobe),
        'runtime_distinct_definitions_after_v22_matched_pairs': len(matched),
        'definitions_on_pairs_reachable_before_correction': len(before),
        'definitions_on_newly_reachable_pairs_count': len(newly),
        'definitions_only_newly_reachable_count': len(newly_only),
        'newly_reachable_definitions_count': len(newly_only),
        'definitions_on_sheet_not_in_probe': [list(x) for x in sorted(set(sheet_defs) - allprobe)],
        'probe_definitions_missing_from_sheet': [list(x) for x in missing],
        'new_definitions_not_on_sheet': [list(x) for x in extra],
        'newly_reachable_definitions_all_on_sheet': all(k in sheet_defs for k in newly_only),
        'definitions_on_newly_reachable_pairs_all_on_sheet': all(k in sheet_defs for k in newly),
        'newly_reachable_definitions': [
            {'application': k[0], 'provider_name': k[1], 'definition_file': k[2], 'definition_line': k[3],
             'definition_id': sheet_defs.get(k, {}).get('definition_id', ''),
             'also_on_pre_correction_pairs': 'yes' if k in before else 'no'}
            for k in sorted(newly_only)
        ],
        'definitions_on_newly_reachable_pairs': [
            {'application': k[0], 'provider_name': k[1], 'definition_file': k[2], 'definition_line': k[3],
             'definition_id': sheet_defs.get(k, {}).get('definition_id', '')}
            for k in sorted(newly)
        ],
        'sheet_changes_required': False,
    }
    (OUT / 'task_f_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    assert not missing and not extra
    return check_rows, newly_rows, summary


def main():
    recs, apps, unresolved = load_analysis()
    per_app, total_row, verification = task_b_c(apps, unresolved)
    d_rows, by_cause, by_supply, defs, d_per_app, d_pooled = task_d(unresolved, apps.keys())
    e_rows, e_sites, e_summary, e_breakdown = task_e(unresolved)
    f_check, f_new, f_summary = task_f(apps)
    print(json.dumps({
        'task_b': verification,
        'task_c_total': total_row,
        'task_d_causes': by_cause,
        'task_d_supplies': by_supply,
        'task_d_distinct_definitions': len(defs),
        'task_d_pooled': d_pooled,
        'task_e_breakdown': e_breakdown,
        'task_e_rows': len(e_rows),
        'task_e_call_sites': len(e_sites),
        'task_f': f_summary,
    }, indent=2))


if __name__ == '__main__':
    main()
