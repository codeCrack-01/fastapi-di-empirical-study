"""Error breakdown on recorded T analyzer outputs (rules: tbreakdown/protocol.md)."""
import ast
import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('.').resolve()
U = ROOT / 'analysis/out/unseen'
OUT = ROOT / 'analysis/out/tbreakdown'
APPS = Path('/home/zain_khan/Documents/fastapi/unseen/apps')
SRC = ROOT / 'study_repos/corpus'
BUILTIN = {'/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc'}
SKIP_DIRS = {'venv', '.venv', 'node_modules', 'site-packages', 'build', 'dist'}
INST = re.compile(r'([A-Za-z_][\w.]*) object at 0x[0-9a-f]+')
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


def is_test(rel):
    parts = rel.split('/')
    dirs = {p.lower() for p in parts[:-1]}
    n = parts[-1]
    return 'test' in dirs or 'tests' in dirs or n.startswith('test_') or n.endswith('_test.py') or n == 'conftest.py'


def repo_info(repo):
    root = APPS / repo / 'repo'
    defs = {}
    aliases = set()
    reexports = set()
    override_keys = set()
    for p in root.rglob('*.py'):
        if any(x in p.parts for x in SKIP_DIRS):
            continue
        rel = p.relative_to(root).as_posix()
        try:
            tree = ast.parse(p.read_text(encoding='utf-8', errors='replace'))
        except Exception:
            continue
        parents = {}
        def walk(n, par):
            parents[n] = par
            for c in ast.iter_child_nodes(n):
                walk(c, n)
        walk(tree, None)
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                nested = False
                cur = parents.get(n)
                while cur is not None:
                    if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        nested = True
                        break
                    cur = parents.get(cur)
                defs[(rel, n.lineno)] = {'class': isinstance(n, ast.ClassDef),
                                         'nested': nested, 'node': n}
            if isinstance(n, ast.ImportFrom):
                for a in n.names:
                    if a.asname and a.asname != a.name:
                        aliases.add(a.name)
                    if rel.endswith('__init__.py'):
                        reexports.add(a.name)
            if is_test(rel):
                for c in ast.walk(n):
                    if (isinstance(c, ast.Assign) or isinstance(c, ast.AnnAssign)):
                        targets = c.targets if isinstance(c, ast.Assign) else [c.target]
                        for t in targets:
                            if (isinstance(t, ast.Subscript) and isinstance(t.value, ast.Attribute)
                                    and t.value.attr == 'dependency_overrides'
                                    and isinstance(t.slice, ast.Name)):
                                override_keys.add(t.slice.id)
    return {'root': root, 'defs': defs, 'aliases': aliases,
            'reexports': reexports, 'override_keys': override_keys}


def classify_absent(repo, p, info):
    f = p.get('file') or ''
    q = p.get('qualified', '')
    final = name_of(q)
    try:
        rel = Path(f).resolve().relative_to(info['root'].resolve()).as_posix()
    except Exception:
        rel = None
    if rel is None:
        return 'a third-party'
    if final in info['aliases'] or final in info['reexports']:
        return 'b alias/re-export'
    d = info['defs'].get((rel, p.get('line', 0)))
    if '<locals>' in q or (d and d['nested']):
        return 'c factory/closure'
    if d and d['class']:
        return 'e class/callable object'
    if ' object at 0x' in q:
        return 'e class/callable object'
    if not rel.endswith('.py') or is_test(rel):
        return 'f file not parsed'
    return 'g other'


def classify_extra(repo, p, runtime_names, info):
    final = name_of(p.get('qualified', ''))
    if final == '':
        return 'a declared not used'
    if final in runtime_names:
        return 'b duplicate position'
    if final in info['override_keys']:
        return 'c overridden'
    return 'd other'


def main():
    apps = []
    for cell in ['T_B0', 'T_B1_9', 'T_B10']:
        prog = json.loads((U / 'results' / cell / 'progress.json').read_text())
        for repo in prog['successes']:
            apps.append((cell, repo))

    absent_all, extra_all = [], []
    rung_rows = {}
    for cell, repo in apps:
        rt = json.loads((U / 'results' / cell / f'{repo}.json').read_text())
        an = json.loads((U / 'analyzer_v21' / cell / f'{repo}.json').read_text())
        R = [r for r in rt['routes'] if r['path'] not in BUILTIN and route_key(r)[1]]
        A = [r for r in an['routes'] if route_key(r)[1] and route_key(r)[1] != ('WEBSOCKET',)]
        amap = defaultdict(list)
        for a in A:
            amap[route_key(a)].append(a)
        info = repo_info(repo)
        app_absent, app_extra = [], []
        rung_rows[repo] = {r: {'tp': 0, 'fn': 0, 'fp': 0,
                               'ltp': 0, 'lfn': 0, 'lfp': 0} for r in RUNGS}
        for r in R:
            al = amap.get(route_key(r), [])
            if not al:
                continue
            a = al[0]
            rp = {rt_pair(repo, p): p for p in r.get('providers', [])}
            ap = {an_pair(p): p for p in a.get('providers', [])}
            rn = {k[-1] for k in rp}
            an_names = {k[-1] for k in ap}
            for k, p in rp.items():
                if k not in ap and k[-1] not in an_names:
                    cls = classify_absent(repo, p, info)
                    app_absent.append({'repo': repo, 'route': route_key(r),
                                       'pair': k[-1], 'class': cls, 'p': p})
            for k, p in ap.items():
                if k not in rp and k[-1] not in rn:
                    cls = classify_extra(repo, p, rn, info)
                    app_extra.append({'repo': repo, 'route': route_key(r),
                                      'pair': k[-1], 'class': cls, 'p': p})
            for rung, forms in RUNGS.items():
                af = {an_pair(p) for p in a.get('providers', [])
                      if p.get('attached') in forms}
                afn = {k[-1] for k in af}
                row = rung_rows[repo][rung]
                row['tp'] += len(set(rp) & af)
                row['fn'] += len(set(rp) - af)
                row['fp'] += len(af - set(rp))
                row['ltp'] += len(rn & afn)
                row['lfn'] += len(rn - afn)
                row['lfp'] += len(afn - rn)
        absent_all += app_absent
        extra_all += app_extra

    if len(absent_all) != 221 or len(extra_all) != 66:
        print('MISMATCH', len(absent_all), len(extra_all))
        return

    # Q1/Q2 aggregates
    q1 = Counter(x['class'] for x in absent_all)
    q1_app = defaultdict(Counter)
    for x in absent_all:
        q1_app[x['repo']][x['class']] += 1
    q2 = Counter(x['class'] for x in extra_all)
    q2_app = defaultdict(Counter)
    for x in extra_all:
        q2_app[x['repo']][x['class']] += 1

    # Q3 aggregates
    pooled = {r: Counter() for r in RUNGS}
    per_app = {}
    for repo in rung_rows:
        per_app[repo] = {}
        for rung, row in rung_rows[repo].items():
            per_app[repo][rung] = {
                'strict_recall': 100 * row['tp'] / (row['tp'] + row['fn']) if row['tp'] + row['fn'] else None,
                'strict_precision': 100 * row['tp'] / (row['tp'] + row['fp']) if row['tp'] + row['fp'] else None,
                'loose_recall': 100 * row['ltp'] / (row['ltp'] + row['lfn']) if row['ltp'] + row['lfn'] else None,
                'loose_precision': 100 * row['ltp'] / (row['ltp'] + row['lfp']) if row['ltp'] + row['lfp'] else None,
            }
            for k, v in row.items():
                pooled[rung][k] += v

    above = {r: {'strict': 0, 'loose': 0, 'n': 0} for r in RUNGS}
    for repo in per_app:
        for rung in RUNGS:
            x = per_app[repo][rung]
            if x['strict_recall'] is not None:
                above[rung]['n'] += 1
                if x['strict_recall'] > 50:
                    above[rung]['strict'] += 1
                if x['loose_recall'] is not None and x['loose_recall'] > 50:
                    above[rung]['loose'] += 1

    zero = [repo for repo in per_app if
            rung_rows[repo]['L5']['tp'] == 0]
    miss_by_app = Counter(x['repo'] for x in absent_all)
    top_miss = miss_by_app.most_common(3)

    # sample
    rng = random.Random(7)
    def sample(items, n):
        items = sorted(items, key=lambda x: (x['repo'], x['route'][0],
                                             ','.join(x['route'][1]), x['pair']))
        rng.shuffle(items)
        out, per = [], Counter()
        for x in items:
            if len(out) >= n:
                break
            if per[x['repo']] >= 3:
                continue
            out.append(x)
            per[x['repo']] += 1
        return out
    sa = sample(absent_all, 15)
    se = sample(extra_all, 15)
    with (OUT / 'sample.csv').open('w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['item_id', 'repo', 'route', 'pair', 'class'])
        for i, x in enumerate(sa + se, 1):
            w.writerow([i, x['repo'], f"{x['route'][0]} [{','.join(x['route'][1])}]",
                        x['pair'], x['class']])

    data = {'absent': len(absent_all), 'extra': len(extra_all),
            'q1': dict(q1), 'q1_app': {k: dict(v) for k, v in q1_app.items()},
            'q2': dict(q2), 'q2_app': {k: dict(v) for k, v in q2_app.items()},
            'pooled': {r: dict(v) for r, v in pooled.items()},
            'per_app': per_app, 'above': above, 'zero': zero,
            'top_miss': top_miss}
    (OUT / 'data.json').write_text(json.dumps(data, indent=1) + '\n')
    print(json.dumps({'absent': len(absent_all), 'extra': len(extra_all),
                      'q1': dict(q1), 'q2': dict(q2), 'above': above,
                      'zero': len(zero), 'top_miss': top_miss}, indent=2))


if __name__ == '__main__':
    main()
