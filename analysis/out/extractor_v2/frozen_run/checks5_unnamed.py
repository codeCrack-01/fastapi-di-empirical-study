"""Checks 5, items 1-3: unnamed providers and their effect on exposure.

Read-only over the v2.1 primary records. Source is parsed only to name the
cause of an unnamed provider.
"""
import ast
import gzip
import importlib.util
import json
import multiprocessing as mp
import random
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path('analysis/out/extractor_v2')
FR = BASE / 'frozen_run'
SRC = Path('study_repos/corpus').resolve()
spec = importlib.util.spec_from_file_location('v', BASE / 'v2_1_extract.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class Src:
    def __init__(self, root):
        self.root = root
        self.files = {}

    def file(self, rel):
        if rel in self.files:
            return self.files[rel]
        try:
            tree = ast.parse((self.root / rel).read_text(encoding='utf-8',
                                                         errors='replace'))
        except Exception:
            tree = None
        by_line, by_name, parents = {}, {}, {}
        if tree is not None:
            def walk(n, parent):
                parents[n] = parent
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    by_line.setdefault(n.lineno, n)
                    by_name.setdefault(n.name, n)
                for c in ast.iter_child_nodes(n):
                    walk(c, n)
            walk(tree, None)
        self.files[rel] = (tree, by_line, by_name, parents)
        return self.files[rel]


def param_names(fn):
    return {a.arg for a in (list(fn.args.posonlyargs) + list(fn.args.args) +
                            list(fn.args.kwonlyargs))}


def enclosing_param(fn, parents, name):
    cur = fn
    while cur is not None:
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)) and name in param_names(cur):
            return True
        cur = parents.get(cur)
    return False


def cause_of_arg(arg, mod, res, fn, parents):
    if isinstance(arg, ast.Call):
        return 'call expression'
    if isinstance(arg, ast.Lambda):
        return 'lambda'
    if isinstance(arg, ast.Attribute):
        return 'attribute chain'
    if isinstance(arg, ast.Subscript):
        return 'other'
    if isinstance(arg, ast.Name):
        r = res.resolve_name(arg.id, mod)
        if r['kind'] == 'assign':
            e = r['expr']
            if isinstance(e, ast.Call):
                return 'variable assigned from a call'
            if isinstance(e, ast.Lambda):
                return 'lambda'
            if isinstance(e, ast.Attribute):
                return 'attribute chain'
            return 'other'
        if r['kind'] in {'function', 'class', 'external'}:
            return 'other'
        if enclosing_param(fn, parents, arg.id):
            return 'factory parameter'
        return 'other'
    return 'other'


def pairs(fn):
    args = list(fn.args.posonlyargs) + list(fn.args.args)
    defaults = list(fn.args.defaults)
    off = len(args) - len(defaults)
    out = []
    for i, a in enumerate(args):
        out.append((a, defaults[i - off] if 0 <= i - off < len(defaults) else None))
    out += list(zip(fn.args.kwonlyargs, fn.args.kw_defaults))
    return out


def di_calls_defaults(fn):
    for a, d in pairs(fn):
        if isinstance(d, ast.Call):
            yield d


def annotation_calls(ann, mod, res, alias=False, seen=None):
    out = []
    if ann is None:
        return out
    if isinstance(ann, ast.Subscript):
        if v.call_name(ann.value).split('.')[-1] == 'Annotated':
            els = ann.slice.elts if isinstance(ann.slice, ast.Tuple) else [ann.slice]
            for el in els[1:]:
                if isinstance(el, ast.Call):
                    out.append(el)
        return out
    if alias and isinstance(ann, ast.Name):
        r = res.resolve_name(ann.id, mod)
        if r['kind'] == 'assign':
            out += annotation_calls(r['expr'], r['mod'], res, alias, seen)
    return out


def di_calls_decorators(fn):
    for dec in getattr(fn, 'decorator_list', []) or []:
        if not isinstance(dec, ast.Call):
            continue
        for k in dec.keywords:
            if k.arg == 'dependencies' and isinstance(k.value, (ast.List, ast.Tuple)):
                for el in k.value.elts:
                    if isinstance(el, ast.Call):
                        yield el


def module_router_calls(tree, names):
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        last = v.call_name(n.func).split('.')[-1]
        if last not in names:
            continue
        for k in n.keywords:
            if k.arg == 'dependencies' and isinstance(k.value, (ast.List, ast.Tuple)):
                for el in k.value.elts:
                    if isinstance(el, ast.Call):
                        yield el


def named_provider_nodes(rec, mod, res):
    out = []
    for name in rec['edges']:
        if not name:
            continue
        p = v.provider_from_expr(ast.Name(id=name, ctx=ast.Load()), mod, res)
        if p and p.get('node') is not None:
            out.append(p)
    return out


def transitive_calls(rec, mod, res, depth=3):
    out = []
    seen = set()

    def scan(p, d):
        if d < 0:
            return
        node = p.get('node')
        m = p.get('mod')
        if node is None or m is None:
            return
        target = node
        if p.get('kind') == 'class' and isinstance(node, ast.ClassDef):
            target = next((b for b in node.body if isinstance(
                b, (ast.FunctionDef, ast.AsyncFunctionDef)) and b.name == '__init__'), None)
        if not isinstance(target, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return
        key = (m.rel, target.lineno)
        if key in seen:
            return
        seen.add(key)
        for c in di_calls_defaults(target):
            out.append(c)
        for dflt in di_calls_defaults(target):
            arg = dflt.args[0] if dflt.args else None
            pp = v.provider_from_expr(arg, m, res) if arg is not None else None
            if pp and pp.get('node') is not None:
                scan(pp, d - 1)

    for p in named_provider_nodes(rec, mod, res):
        scan(p, depth)
    return out


def classify(rec, fn, mod, res, tree, parents, src):
    att = set(rec['edges'].get('', {}).get('atts', []))
    calls = []
    if 'default_param' in att:
        calls = list(di_calls_defaults(fn))
    elif 'inline_annotated' in att:
        for a, _ in pairs(fn):
            calls += annotation_calls(a.annotation, mod, res, alias=False)
    elif 'alias_annotated' in att:
        for a, _ in pairs(fn):
            calls += annotation_calls(a.annotation, mod, res, alias=True)
    elif 'route_decorator' in att:
        calls = list(di_calls_decorators(fn))
    elif 'router' in att:
        calls = list(module_router_calls(tree, {'APIRouter'}))
    elif 'include_router' in att:
        calls = list(module_router_calls(tree, {'include_router'}))
    elif 'transitive' in att:
        calls = transitive_calls(rec, mod, res)
    causes = []
    for c in calls:
        if not v.is_di_call(c, mod, res):
            continue
        arg = c.args[0] if c.args else None
        p = v.provider_from_expr(arg, mod, res) if arg is not None else None
        if p is not None and p.get('qualified', '') == '':
            causes.append(cause_of_arg(arg, mod, res, fn, parents))
    return causes


def worker(task):
    repo, items = task
    src = Src(SRC / repo)
    mods = v.parse(SRC / repo)
    res = v.Resolver(mods)
    out = []
    for idx, rec in items:
        mod = mods.get(rec['file'])
        if mod is None:
            out.append((idx, ['other']))
            continue
        tree, by_line, by_name, parents = src.file(rec['file'])
        fn = by_line.get(rec['line']) or by_name.get(rec['endpoint'])
        if fn is None:
            out.append((idx, ['other']))
            continue
        out.append((idx, classify(rec, fn, mod, res, tree, parents, src)))
    return out


def main():
    recs = [json.loads(l) for l in
            gzip.open(FR / 'records_v21_primary.jsonl.gz', 'rt')]
    tasks = defaultdict(list)
    for i, r in enumerate(recs):
        if '' in r.get('edges', {}):
            tasks[r['repo']].append((i, r))
    tasks = list(tasks.items())
    with mp.get_context('fork').Pool(8) as pool:
        parts = pool.map(worker, tasks, chunksize=1)
    cause_of = {}
    multi = 0
    for part in parts:
        for idx, causes in part:
            if len(causes) > 1:
                multi += 1
            cause_of[idx] = causes[0] if causes else 'other'

    counts = Counter(cause_of.values())
    bycause = defaultdict(list)
    for idx, c in cause_of.items():
        r = recs[idx]
        bycause[c].append({'repo': r['repo'], 'file': r['file'],
                           'line': r['line'], 'endpoint': r['endpoint']})
    examples = {}
    for c, rows in bycause.items():
        rows = sorted(rows, key=lambda x: (x['repo'], x['file'], x['line']))
        rng = random.Random(5)
        examples[c] = rng.sample(rows, min(10, len(rows)))

    exposed = [r for r in recs if r['is_async'] and
               any(e.get('is_async') is False for e in r['edges'].values())]
    exp_with_unnamed = sum(1 for r in exposed if '' in r['edges'])
    other_async = [r for r in recs if r['is_async'] and r not in exposed]
    other_with_unnamed = sum(1 for r in other_async if '' in r['edges'])
    async_total = sum(1 for r in recs if r['is_async'])
    all_sync = sum(1 for r in recs if r['is_async'] and
                   (r in exposed or '' in r['edges']))
    all_async = len(exposed)
    by_att = Counter(tuple(recs[i]['edges']['']['atts']) for i in cause_of)
    other_att = Counter(tuple(recs[i]['edges']['']['atts'])
                        for i, c in cause_of.items() if c == 'other')

    data = {
        'unnamed_edges': len(cause_of),
        'cause_counts': dict(counts),
        'multi_cause_handlers': multi,
        'unnamed_by_attachment': {str(k): v for k, v in by_att.items()},
        'other_by_attachment': {str(k): v for k, v in other_att.items()},
        'examples': examples,
        'exposure': {
            'async_total': async_total,
            'exposed': len(exposed),
            'exposed_share': round(100 * len(exposed) / async_total, 4),
            'exposed_with_unnamed': exp_with_unnamed,
            'other_async_with_unnamed': other_with_unnamed,
            'all_unnamed_sync': all_sync,
            'all_unnamed_sync_share': round(100 * all_sync / async_total, 4),
            'all_unnamed_async': all_async,
            'all_unnamed_async_share': round(100 * all_async / async_total, 4),
        },
    }
    (FR / 'checks5_unnamed.json').write_text(json.dumps(data, indent=1) + '\n')
    print(json.dumps({k: data[k] for k in
                      ['unnamed_edges', 'cause_counts', 'multi_cause_handlers',
                       'unnamed_by_attachment', 'exposure']}, indent=2))


if __name__ == '__main__':
    main()
