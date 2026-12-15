"""Post hoc type breakdown of the 221 absent and 66 extra providers (T)."""
import ast
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

U = Path('analysis/out/unseen')
SRC = Path('study_repos/corpus')
APPS = Path('/home/zain_khan/Documents/fastapi/unseen/apps')
INST = re.compile(r'([A-Za-z_][\w.]*) object at 0x[0-9a-f]+')
BUILTIN = {'/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc'}
SEC = {'HTTPBearer', 'HTTPBasic', 'OAuth2PasswordBearer',
       'OAuth2AuthorizationCodeBearer', 'APIKeyHeader', 'APIKeyQuery',
       'APIKeyCookie', 'OpenIdConnect', 'SecurityScopes',
       'HTTPAuthorizationCredentials'}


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


def class_names(repo):
    out = set()
    root = SRC / repo
    for p in root.rglob('*.py'):
        if any(x in p.parts for x in ('.git', 'venv', '.venv', '__pycache__')):
            continue
        try:
            tree = ast.parse(p.read_text(encoding='utf-8', errors='replace'))
        except Exception:
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.ClassDef):
                out.add(n.name)
    return out


def main():
    absent = []
    extras = []
    files_by_app = defaultdict(set)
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
                for p in a['providers']:
                    files_by_app[repo].add(p.get('file', ''))
            for r in R:
                al = amap.get(route_key(r), [])
                if not al:
                    continue
                a = al[0]
                rmap = {}
                for p in r['providers']:
                    rmap[rpair(repo, p)] = p
                amap2 = {}
                for p in a['providers']:
                    amap2[apair(p)] = p
                rn = {k[-1] for k in rmap}
                an = {k[-1] for k in amap2}
                for k, p in rmap.items():
                    if k not in amap2 and k[-1] not in an:
                        absent.append({'repo': repo, 'route': route_key(r), 'key': k,
                                       'p': p, 'analyzer_route': a, 'cell': cell})
                for k, p in amap2.items():
                    if k not in rmap and k[-1] not in rn:
                        extras.append({'repo': repo, 'route': route_key(r), 'key': k,
                                       'p': p, 'cell': cell})

    classes = defaultdict(set)
    breakdown = {'absent': Counter(), 'extra': Counter()}
    rows = {'absent': [], 'extra': []}
    for kind, items in (('absent', absent), ('extra', extras)):
        for it in items:
            repo = it['repo']
            final = it['key'][-1]
            p = it['p']
            q = p.get('qualified', '')
            label = 'other'
            if final in SEC or 'fastapi.security' in q or 'oauth2' in final.lower():
                label = 'framework security/OAuth2'
            elif kind == 'extra' and p.get('kind') in {'class', 'instance'}:
                label = 'class-based Depends'
            else:
                if repo not in classes:
                    classes[repo] = class_names(repo)
                if final in classes[repo]:
                    label = 'class-based Depends'
                elif kind == 'absent' and it['key'][0] == 'LOCAL':
                    rel = it['key'][1]
                    if rel not in files_by_app[repo]:
                        label = 'file not reached'
            breakdown[kind][label] += 1
            rows[kind].append({'repo': repo, 'route': it['route'], 'pair': final,
                               'file': p.get('file', ''), 'line': p.get('line', 0),
                               'kind': p.get('kind', ''), 'type': label})

    out = {'absent_total': len(absent), 'extra_total': len(extras),
           'absent_breakdown': dict(breakdown['absent']),
           'extra_breakdown': dict(breakdown['extra']),
           'absent_rows': rows['absent'], 'extra_rows': rows['extra']}
    labels = ['framework security/OAuth2', 'class-based Depends',
              'file not reached', 'another app object', 'other']
    for side in ('absent_breakdown', 'extra_breakdown'):
        for lab in labels:
            out[side].setdefault(lab, 0)
    (U / 'provider_type_breakdown.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: out[k] for k in
                      ['absent_total', 'extra_total', 'absent_breakdown',
                       'extra_breakdown']}, indent=2))


if __name__ == '__main__':
    main()
