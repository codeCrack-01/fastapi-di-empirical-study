"""T1: one row per missed route-provider pair, with the body-derived category.

Reproduces the 302 L5 strict false negatives from the recorded T outputs and
reads each distinct provider definition once. Read-only: reads recorded files
and the app source copies; writes only into this directory.
"""
import ast
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("/home/zain_khan/Documents/Fall'26/research_fastapi")
U = ROOT / 'analysis/out/unseen'
OUT = ROOT / 'analysis/out/revision_audit'
APPS = Path('/home/zain_khan/Documents/fastapi/unseen/apps')
BUILTIN = {'/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc'}
INST = re.compile(r'([A-Za-z_][\w.]*) object at 0x[0-9a-f]+')
L5 = {'default_param', 'inline_annotated', 'alias_annotated', 'route_decorator',
      'add_api_route', 'router', 'include_router', 'app', 'transitive'}


def name_of(q):
    m = INST.search(q)
    return (m.group(1) if m else q).rsplit('.', 1)[-1]


def route_key(r):
    return (r.get('path', ''), tuple(sorted(m for m in r.get('methods', []) if m != 'HEAD')))


def rt_pair(repo, p):
    final = name_of(p.get('qualified', ''))
    f = p.get('file') or ''
    try:
        rel = Path(f).resolve().relative_to((APPS / repo / 'repo').resolve()).as_posix()
    except Exception:
        rel = None
    return ('EXT', final) if rel is None else ('LOCAL', rel, p.get('line', 0), final)


def an_pair(p):
    final = name_of(p.get('qualified', ''))
    f = p.get('file') or ''
    if not f or f.startswith('<'):
        return ('UNRES' if f == '<unresolved>' else 'EXT', final)
    return ('LOCAL', f, p.get('line', 0), final)


# Body reading, keyed by the definition the runtime recorded.
# category is one of the seven labels; evidence is one sentence.
VERDICTS = {
    'fastapi.security.http.HTTPBearer': dict(
        file='site-packages/fastapi/security/http.py', line=222, def_line=303,
        category='authentication or authorization check',
        evidence=('Its __call__ reads the Authorization header, splits scheme and '
                  'credential, and raises a 403 when the header is absent or the '
                  'scheme is not bearer, returning a credentials object without '
                  'verifying the token itself.')),
    'src.api.auth.verify_jwt': dict(
        file='src/api/auth.py', line=211,
        category='authentication or authorization check',
        evidence=('It returns an anonymous read-only dict when auth is disabled, '
                  'otherwise calls decode_token(credentials.credentials) to decode '
                  'and verify the JWT payload.')),
    'src.api.auth.require_role.<locals>._check': dict(
        file='src/api/auth.py', line=286,
        category='authentication or authorization check',
        evidence=('When auth is enabled it compares user["role"] with the roles '
                  'captured by the enclosing require_role factory and raises 403 '
                  'unless the role matches or is mssp_admin.')),
    'src.api.auth.require_cross_tenant_authority.<locals>._check': dict(
        file='src/api/auth.py', line=379,
        category='authentication or authorization check',
        evidence=('It derives the allowed role set from is_multi_tenant() and raises '
                  '403 unless the caller is mssp_admin, or admin in single-tenant '
                  'mode.')),
    'src.api.feature_gates.require_license_feature.<locals>._check': dict(
        file='src/api/feature_gates.py', line=45,
        category='other',
        evidence=('It reads the cached licence through get_license_info() and raises '
                  '403 with an upgrade message when the licence lacks the requested '
                  'feature.')),
    'src.api.feature_gates.require_user_quota.<locals>._check': dict(
        file='src/api/feature_gates.py', line=210,
        category='other',
        evidence=("It counts existing users through get_db() and raises 403 when the "
                  "licence's max_users limit is exceeded, a limit of None or 0 "
                  "meaning unlimited.")),
    'app.auth.require_api_auth': dict(
        file='app/auth.py', line=33,
        category='authentication or authorization check',
        evidence=('It allows the request when the session is authed, when the bearer '
                  'token equals config.PRINT_API_TOKEN, or when auth is disabled and '
                  'no token is set, and otherwise raises 401.')),
    'app.auth.require_session_auth': dict(
        file='app/auth.py', line=50,
        category='authentication or authorization check',
        evidence=('It allows the request only when request.session["authed"] is set '
                  'or auth is disabled, deliberately does not accept the machine '
                  'token, and otherwise raises 401.')),
    'hermes_a2a.api.create_app.<locals>.require_internal': dict(
        file='src/hermes_a2a/api.py', line=56,
        category='authentication or authorization check',
        evidence=('It compares the X-Hermes-Token header with the configured secret '
                  'using hmac.compare_digest and raises 401 on mismatch.')),
    'app.database.get_db': dict(
        file='app/database.py', line=34,
        category='database session or connection',
        evidence=('It opens a SessionLocal() session, yields it to the route, and '
                  'closes it in a finally block.')),
    'app.config.get_settings': dict(
        file='app/config.py', line=27,
        category='configuration or settings',
        evidence=('It is an lru_cache wrapper that returns a pydantic Settings object '
                  'built from HALOTRACE_* environment variables and .env.')),
    'factory_droid_openai.app.create_app.<locals>.require_auth': dict(
        file='src/factory_droid_openai/app.py', line=1005,
        category='authentication or authorization check',
        evidence=('It compares a bearer credential with resolved_settings.api_key '
                  'using secrets.compare_digest and raises a 401 BridgeHTTPError '
                  'unless no key is configured.')),
    'bgate_ui.api.Page': dict(
        file='bgate_ui/api.py', line=227,
        category='request parsing or validation',
        evidence=('Its __init__ declares limit and offset with Query(ge=..., le=...) '
                  'bounds and clamps them, so the class validates and normalises '
                  'pagination parameters.')),
}


def main():
    apps = []
    for cell in ['T_B0', 'T_B1_9', 'T_B10']:
        prog = json.loads((U / 'results' / cell / 'progress.json').read_text())
        for repo in prog['successes']:
            apps.append((cell, repo))

    rows = []
    for cell, repo in apps:
        rt = json.loads((U / 'results' / cell / f'{repo}.json').read_text())
        an = json.loads((U / 'analyzer_v21' / cell / f'{repo}.json').read_text())
        R = [r for r in rt['routes'] if r['path'] not in BUILTIN and route_key(r)[1]]
        A = [r for r in an['routes'] if route_key(r)[1] and route_key(r)[1] != ('WEBSOCKET',)]
        amap = defaultdict(list)
        for a in A:
            amap[route_key(a)].append(a)
        for r in R:
            al = amap.get(route_key(r), [])
            if not al:
                continue
            a = al[0]
            rp = {rt_pair(repo, p): p for p in r.get('providers', [])}
            af = {an_pair(p) for p in a.get('providers', []) if p.get('attached') in L5}
            for k in sorted(set(rp) - af, key=str):
                p = rp[k]
                q = p.get('qualified', '')
                vq = ('fastapi.security.http.HTTPBearer'
                      if q.startswith('<') and ' object at 0x' in q else q)
                v = VERDICTS.get(vq)
                def_file = v['file'] if v else (p.get('file') or '')
                def_line = v['line'] if v else (p.get('line') or '')
                if name_of(q) == 'HTTPBearer':
                    # The venvs ship different FastAPI versions: 0.136.1 vs 0.165.2.
                    def_line = 224 if repo == 'mrwogu__factory-droid-openai' else 222
                rows.append({
                    'repo': repo, 'route': r['path'],
                    'methods': ','.join(route_key(r)[1]),
                    'provider': name_of(q),
                    'qualified': q,
                    'def_file': def_file,
                    'def_line': def_line,
                    'category': v['category'] if v else 'unknown',
                    'evidence': v['evidence'] if v else 'No definition body located.',
                })

    assert len(rows) == 302, len(rows)
    rows.sort(key=lambda x: (x['repo'], x['route'], x['methods'], x['provider']))
    OUT.mkdir(parents=True, exist_ok=True)
    import csv
    with (OUT / 't1_missed_pairs.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['repo', 'route', 'methods', 'provider',
                                           'qualified', 'def_file', 'def_line',
                                           'category', 'evidence'])
        w.writeheader()
        w.writerows(rows)

    def totals(rs):
        c = Counter(x['category'] for x in rs)
        for k in ['authentication or authorization check', 'database session or connection',
                  'configuration or settings', 'external service client',
                  'request parsing or validation', 'other', 'unknown']:
            c.setdefault(k, 0)
        return c

    all_t = totals(rows)
    ex_t = totals([x for x in rows if x['repo'] != 'Secure-Sleuths__DHRUVA'])
    dist = Counter((x['provider'], x['def_file'], x['def_line'], x['category'])
                   for x in rows)
    print(json.dumps({
        'rows': len(rows),
        'apps_total': len(apps),
        'apps_with_misses': len({x['repo'] for x in rows}),
        'totals_all': dict(all_t),
        'totals_excluding_secure_sleuths': dict(ex_t),
        'distinct_definitions': len({(x['def_file'], x['def_line'], x['provider']) for x in rows}),
    }, indent=1))
    for k, n in dist.most_common():
        print(f'{n:4d}  {k[3]:42s} {k[0]:55s} {k[1]}:{k[2]}')


if __name__ == '__main__':
    main()
