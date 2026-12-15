"""Dump per-handler v2.1 dependency records for the ladder.

No extractor change. Runs the frozen v2.1 extractor over the corpus, applies
the same primary/sensitivity path filter as corpus_v21.py, and writes one
compact JSONL record per unique handler. The checks3 L0 rule (bare
Depends/Security parameter default with a Name argument) is evaluated from the
handler AST here and stored on the record so ladder.py can reproduce it
exactly.

Usage:
  python3 dump_records.py --mode primary --workers 8
  python3 dump_records.py --mode sensitivity --workers 8
"""
import argparse, ast, gzip, json, multiprocessing as mp, time
from pathlib import Path
import importlib.util

ROOT = Path('.').resolve()
OUT = ROOT / 'analysis/out/extractor_v2'
V2 = OUT / 'v2_1_extract.py'
V4 = ROOT / 'corpus/reports_v0.4'
SRC = ROOT / 'study_repos/corpus'
MARKERS = ['examples/', 'example/', 'docs/', 'demo/', 'tests/', 'test/']
DI = {'Depends', 'Security'}
_v2 = None


def init():
    global _v2
    spec = importlib.util.spec_from_file_location('v2', V2)
    _v2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(_v2)


def norm(path, stem):
    try:
        return Path(path).resolve().relative_to((SRC / stem).resolve()).as_posix()
    except Exception:
        p = path.replace('\\', '/')
        tail = '/study_repos/corpus/' + stem + '/'
        return p.split(tail, 1)[-1] if tail in p else p


def test_files(stem):
    d = json.loads((V4 / f'{stem}.json').read_text())
    return {norm(f.get('path', ''), stem) for f in d.get('file_details', []) if f.get('is_test')}


class Src:
    """Per-repo source cache with a line index and a name index."""

    def __init__(self, stem):
        self.root = SRC / stem
        self.files = {}
        self.defs = {}

    def file(self, rel):
        if rel in self.files:
            return self.files[rel]
        tree = None
        try:
            tree = ast.parse((self.root / rel).read_text(encoding='utf-8', errors='replace'))
        except Exception:
            tree = None
        by_line = {}
        by_name = {}
        if tree is not None:
            for n in ast.walk(tree):
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    by_line.setdefault(n.lineno, n)
                    by_name.setdefault(n.name, n)
                    self.defs.setdefault(n.name, isinstance(n, ast.AsyncFunctionDef))
        self.files[rel] = (tree, by_line, by_name)
        return self.files[rel]

    def func(self, rel, line, endpoint):
        tree, by_line, by_name = self.file(rel)
        n = by_line.get(line)
        if n is not None:
            return n
        # add_api_route/APIRoute: the endpoint is defined in the same module
        return by_name.get(endpoint) if endpoint else None


def bare_edges(fn):
    """checks3 L0 rule: bare Depends(...)/Security(...) as a parameter default
    whose first argument is a plain Name."""
    out = set()
    if fn is None:
        return out
    args = list(fn.args.posonlyargs) + list(fn.args.args)
    defaults = list(fn.args.defaults)
    off = len(args) - len(defaults)
    pairs = []
    for i, a in enumerate(args):
        pairs.append((a, defaults[i - off] if 0 <= i - off < len(defaults) else None))
    pairs += list(zip(fn.args.kwonlyargs, fn.args.kw_defaults))
    for a, d in pairs:
        if (isinstance(d, ast.Call) and isinstance(d.func, ast.Name)
                and d.func.id in DI and d.args and isinstance(d.args[0], ast.Name)):
            out.add(d.args[0].id)
    return out


def worker(args):
    mode, stem = args
    root = SRC / stem
    try:
        routes = _v2.extract(root)
    except Exception as e:
        return {'stem': stem, 'error': str(e), 'records': []}
    if mode == 'primary':
        routes = [r for r in routes if not any(m in r.get('file', '') for m in MARKERS)]
    else:
        tests = test_files(stem)
        routes = [r for r in routes if r.get('file', '') not in tests]

    src = Src(stem)
    seen = set()
    recs = []
    for r in routes:
        key = (r.get('path'), tuple(sorted(r.get('methods', []))), r.get('endpoint'), r.get('file'))
        if key in seen:
            continue
        seen.add(key)

        # provider edges deduped by final name
        edges = {}
        for p in r.get('providers', []):
            if p.get('unresolved'):
                continue
            q = p.get('qualified', '')
            # unnamed providers stay as one edge per handler so rung totals
            # match the corpus count table; they never match the L0 AST rule
            name = q.rsplit('.', 1)[-1] if q else ''
            e = edges.setdefault(name, {'atts': set(), 'is_async': None})
            att = p.get('attached', '')
            if att:
                e['atts'].add(att)
            if e['is_async'] is None and p.get('is_async') is not None:
                e['is_async'] = bool(p['is_async'])

        fn = src.func(r.get('file', ''), r.get('line', 0), r.get('endpoint', ''))
        bare = {}
        for name in bare_edges(fn):
            bare[name] = src.defs.get(name)

        recs.append({
            'repo': stem,
            'path': r.get('path', ''),
            'methods': list(r.get('methods', [])),
            'endpoint': r.get('endpoint', ''),
            'file': r.get('file', ''),
            'line': r.get('line', 0),
            'is_async': bool(r.get('is_async', False)),
            'edges': {k: {'atts': sorted(v['atts']), 'is_async': v['is_async']}
                      for k, v in edges.items()},
            'bare': bare,
        })
    return {'stem': stem, 'error': None, 'records': recs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['primary', 'sensitivity'], required=True)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    stems = [p.stem for p in sorted(V4.glob('*.json'))]
    if a.limit:
        stems = stems[:a.limit]
    t = time.time()
    with mp.get_context('fork').Pool(a.workers, initializer=init) as pool:
        parts = pool.map(worker, [(a.mode, s) for s in stems], chunksize=2)
    el = round(time.time() - t, 2)
    path = OUT / f'frozen_run/records_v21_{a.mode}.jsonl.gz'
    errors = {}
    n = 0
    with gzip.open(path, 'wt', encoding='utf-8') as fh:
        for p in parts:
            if p['error']:
                errors[p['stem']] = p['error'][:200]
                continue
            for rec in p['records']:
                fh.write(json.dumps(rec, separators=(',', ':')) + '\n')
                n += 1
    meta = {'mode': a.mode, 'repos': len(stems), 'records': n,
            'errors': errors, 'run_seconds': el}
    (OUT / f'frozen_run/records_v21_{a.mode}.meta.json').write_text(
        json.dumps(meta, indent=2) + '\n')
    print(json.dumps(meta, indent=2))


if __name__ == '__main__':
    main()
