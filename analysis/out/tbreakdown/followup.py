"""T breakdown follow-up (rules: followup_protocol.md)."""
import ast
import importlib.util
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('.').resolve()
U = ROOT / 'analysis/out/unseen'
OUT = ROOT / 'analysis/out/tbreakdown'
APPS = Path('/home/zain_khan/Documents/fastapi/unseen/apps')
SRC = ROOT / 'study_repos/corpus'
BUILTIN = {'/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc'}

spec = importlib.util.spec_from_file_location('tb', OUT / 'tbreakdown.py')
tb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tb)


def matched(repo, cell):
    rt = json.loads((U / 'results' / cell / f'{repo}.json').read_text())
    an = json.loads((U / 'analyzer_v21' / cell / f'{repo}.json').read_text())
    R = [r for r in rt['routes'] if r['path'] not in BUILTIN and tb.route_key(r)[1]]
    A = [r for r in an['routes'] if tb.route_key(r)[1] and tb.route_key(r)[1] != ('WEBSOCKET',)]
    amap = defaultdict(list)
    for a in A:
        amap[tb.route_key(a)].append(a)
    return rt, R, amap


def l5(repo, cell):
    rt, R, amap = matched(repo, cell)
    tp = fn = fp = ltp = lfn = lfp = 0
    for r in R:
        al = amap.get(tb.route_key(r), [])
        if not al:
            continue
        a = al[0]
        rp = {tb.rt_pair(repo, p) for p in r.get('providers', [])}
        ap = {tb.an_pair(p) for p in a.get('providers', [])}
        rn = {k[-1] for k in rp}
        an = {k[-1] for k in ap}
        tp += len(rp & ap)
        fn += len(rp - ap)
        fp += len(ap - rp)
        ltp += len(rn & an)
        lfn += len(rn - an)
        lfp += len(an - rn)
    return {'runtime_pairs': tp + fn, 'tp': tp, 'fn': fn, 'fp': fp,
            'ltp': ltp, 'lfn': lfn, 'lfp': lfp,
            'strict_recall': 100 * tp / (tp + fn) if tp + fn else None,
            'strict_precision': 100 * tp / (tp + fp) if tp + fp else None,
            'loose_recall': 100 * ltp / (ltp + lfn) if ltp + lfn else None,
            'loose_precision': 100 * ltp / (ltp + lfp) if ltp + lfp else None}


def absent_for(repo, cell):
    rt, R, amap = matched(repo, cell)
    info = tb.repo_info(repo)
    out = []
    for r in R:
        al = amap.get(tb.route_key(r), [])
        if not al:
            continue
        a = al[0]
        rp = {tb.rt_pair(repo, p): p for p in r.get('providers', [])}
        ap = {tb.an_pair(p) for p in a.get('providers', [])}
        an_names = {k[-1] for k in ap}
        for k, p in rp.items():
            if k not in ap and k[-1] not in an_names:
                out.append({'repo': repo, 'route': tb.route_key(r), 'p': p,
                            'class': tb.classify_absent(repo, p, info)})
    return out


def idiom(repo, p):
    root = APPS / repo / 'repo'
    try:
        rel = Path(p['file']).resolve().relative_to(root.resolve()).as_posix()
    except Exception:
        return 'other'
    try:
        tree = ast.parse((root / rel).read_text(encoding='utf-8', errors='replace'))
    except Exception:
        return 'other'
    parents = {}
    def walk(n, par):
        parents[n] = par
        for c in ast.iter_child_nodes(n):
            walk(c, n)
    walk(tree, None)
    node = next((n for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                 and n.lineno == p['line']), None)
    if node is None:
        return 'other'
    if isinstance(node, ast.ClassDef):
        return 'class with __call__' if any(
            isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef)) and b.name == '__call__'
            for b in node.body) else 'other'
    if node.decorator_list:
        return 'decorator-generated'
    par = parents.get(node)
    if isinstance(par, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for n in ast.walk(par):
            if isinstance(n, ast.Return) and isinstance(n.value, ast.Name) and n.value.id == node.name:
                return 'closure returning a function'
    return 'other'


def main():
    apps = []
    for cell in ['T_B0', 'T_B1_9', 'T_B10']:
        prog = json.loads((U / 'results' / cell / 'progress.json').read_text())
        for repo in prog['successes']:
            apps.append((cell, repo))

    per = {}
    no_pairs = []
    for cell, repo in apps:
        m = l5(repo, cell)
        per[repo] = m
        if m['runtime_pairs'] == 0:
            no_pairs.append((cell, repo, m))

    # Q1 pooled
    keys = ['runtime_pairs', 'tp', 'fn', 'fp', 'ltp', 'lfn', 'lfp']
    pooled = {k: sum(x[k] for x in per.values()) for k in keys}
    without = {k: pooled[k] - per['Secure-Sleuths__DHRUVA'][k] for k in keys}

    def pr(x):
        return (100 * x['tp'] / (x['tp'] + x['fn']) if x['tp'] + x['fn'] else None,
                100 * x['tp'] / (x['tp'] + x['fp']) if x['tp'] + x['fp'] else None,
                100 * x['ltp'] / (x['ltp'] + x['lfn']) if x['ltp'] + x['lfn'] else None,
                100 * x['ltp'] / (x['ltp'] + x['lfp']) if x['ltp'] + x['lfp'] else None)

    # Q2
    no_reason = []
    for cell, repo, m in no_pairs:
        root = SRC / repo
        has = False
        readable = False
        for p in root.rglob('*.py'):
            if any(x in p.parts for x in ('venv', '.venv', 'node_modules',
                                          'site-packages', 'build', 'dist')):
                continue
            rel = p.relative_to(root).as_posix()
            if tb.is_test(rel):
                continue
            try:
                text = p.read_text(encoding='utf-8-sig', errors='replace')
                readable = True
            except Exception:
                continue
            if 'Depends(' in text or 'Security(' in text:
                has = True
        if not readable:
            reason = 'other'
        elif has:
            reason = 'capture failed'
        else:
            reason = 'no Depends in the app'
        no_reason.append({'repo': repo, 'reason': reason})

    # Q3
    secure_absent = absent_for('Secure-Sleuths__DHRUVA', 'T_B1_9')
    idioms = {}
    stats = {}
    for cls in ['c factory/closure', 'g other']:
        items = [x for x in secure_absent if x['class'] == cls]
        defs = {(x['p']['file'], x['p'].get('line', 0), x['p'].get('qualified', ''))
                for x in items}
        files = {x['p']['file'] for x in items}
        ic = Counter()
        for d in defs:
            p = {'file': d[0], 'line': d[1], 'qualified': d[2]}
            ic[idiom('Secure-Sleuths__DHRUVA', p)] += 1
        stats[cls] = {'definitions': len(defs), 'files': len(files),
                      'idioms': dict(ic), 'idiom_classes': len(ic)}

    out = {'per_app': per, 'pooled': pooled, 'without_secure': without,
           'no_pairs': no_pairs, 'no_reason': no_reason,
           'secure': stats}
    (OUT / 'followup.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({'pooled': pooled, 'without_secure': without,
                      'no_reasons': Counter(x['reason'] for x in no_reason),
                      'secure': stats}, indent=2))


if __name__ == '__main__':
    main()
