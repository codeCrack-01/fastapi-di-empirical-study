"""Follow-up counts: distribution, duplicate hashes, keys, failures."""
import ast
import csv
import hashlib
import io
import json
import multiprocessing as mp
import os
import re
import tokenize
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('.').resolve()
SRC = ROOT / 'study_repos/corpus'
OUT = ROOT / 'analysis/out/overrides'
SKIP_DIRS = {'venv', '.venv', 'node_modules', 'site-packages', 'build', 'dist'}
METHODS = {'update', 'pop', 'clear', 'setdefault'}
SKIP_TOK = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT,
            tokenize.DEDENT, tokenize.ENCODING, tokenize.ENDMARKER}


def is_dep(e):
    return isinstance(e, ast.Attribute) and e.attr == 'dependency_overrides'


def is_test(rel):
    parts = rel.split('/')
    dirs = {p.lower() for p in parts[:-1]}
    name = parts[-1]
    return ('test' in dirs or 'tests' in dirs or name.startswith('test_')
            or name.endswith('_test.py') or name == 'conftest.py')


def fixture_like(rel):
    parts = rel.lower().split('/')
    name = parts[-1]
    return ('conftest' in name or 'fixture' in name
            or any(p in {'fixtures', 'fixture'} for p in parts[:-1]))


def normalize(text):
    try:
        toks = []
        for t in tokenize.generate_tokens(io.StringIO(text).readline):
            if t.type in SKIP_TOK:
                continue
            toks.append(t.string)
        return ''.join(toks)
    except Exception:
        text = re.sub(r'#.*', '', text)
        return ''.join(text.split())


class Visitor(ast.NodeVisitor):
    def __init__(self):
        self.over = 0
        self.reset = 0
        self.keys = []

    def _key(self, k):
        if isinstance(k, ast.Name):
            self.keys.append(('name', k.id))
        elif isinstance(k, ast.Attribute):
            self.keys.append(('attribute', k.attr))
        else:
            self.keys.append(('other', ''))

    def _assign(self, targets, value):
        for t in targets:
            if isinstance(t, ast.Subscript) and is_dep(t.value):
                self.over += 1
                self._key(t.slice)
            elif is_dep(t):
                self.over += 1

    def visit_Assign(self, node):
        self._assign(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if node.value is not None:
            self._assign([node.target], node.value)
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        self._assign([node.target], None)
        self.generic_visit(node)

    def visit_Call(self, node):
        f = node.func
        if isinstance(f, ast.Attribute) and is_dep(f.value) and f.attr in METHODS:
            self.over += 1
            if f.attr in {'pop', 'clear'}:
                self.reset += 1
        self.generic_visit(node)

    def visit_Delete(self, node):
        for t in node.targets:
            if isinstance(t, ast.Subscript) and is_dep(t.value):
                self.over += 1
                self.reset += 1
                self._key(t.slice)
            elif is_dep(t):
                self.over += 1
                self.reset += 1
        self.generic_visit(node)


def scan(repo):
    root = SRC / repo
    hashes = []
    keys = []
    outside = []
    errors = []
    funcs = set()
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            try:
                if e.is_dir(follow_symlinks=False):
                    if e.name in SKIP_DIRS:
                        continue
                    stack.append(Path(e.path))
                    continue
                if not (e.is_file(follow_symlinks=False) and e.name.endswith('.py')):
                    continue
                rel = Path(e.path).relative_to(root).as_posix()
                text = Path(e.path).read_text(encoding='utf-8', errors='replace')
                try:
                    tree = ast.parse(text)
                except SyntaxError as ex:
                    errors.append((rel, is_test(rel), ex.msg or 'syntax error'))
                    continue
                except Exception as ex:
                    errors.append((rel, is_test(rel), type(ex).__name__))
                    continue
                for n in ast.walk(tree):
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        funcs.add(n.name)
                v = Visitor()
                v.visit(tree)
                keys += v.keys
                if v.over:
                    if is_test(rel):
                        h = hashlib.sha256(normalize(text).encode()).hexdigest()
                        hashes.append((rel, h, v.over))
                    else:
                        outside.append((rel, v.over))
            except OSError:
                continue
    return {'repo': repo, 'hashes': hashes, 'keys': keys, 'outside': outside,
            'errors': errors, 'funcs': funcs}


def nearest_rank(vals, p):
    if not vals:
        return 0
    vals = sorted(vals)
    idx = max(0, min(len(vals) - 1, int(-(-p * len(vals) // 1)) - 1))
    return vals[idx]


def main():
    rows = list(csv.DictReader(open(OUT / 'per_repo.csv')))
    stars = {r['repo']: int(r['stars_gh']) for r in rows}
    has_over = {r['repo']: int(r['override_sites_test']) + int(r['override_sites_outside']) > 0
                for r in rows}
    with mp.get_context('fork').Pool(8) as pool:
        parts = pool.map(scan, [r['repo'] for r in rows], chunksize=2)

    hash_repos = defaultdict(set)
    hash_files = Counter()
    for p in parts:
        for rel, h, n in p['hashes']:
            hash_repos[h].add(p['repo'])
            hash_files[h] += 1

    files_multi = sum(n for h, n in hash_files.items() if len(hash_repos[h]) >= 2)
    top_hashes = sorted(hash_repos.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:10]
    unique = {p['repo'] for p in parts
              if any(len(hash_repos[h]) == 1 for _, h, _ in p['hashes'])}

    key_counts = Counter()
    key_def = Counter()
    funcs = {p['repo']: p['funcs'] for p in parts}
    for p in parts:
        for kind, final in p['keys']:
            key_counts[kind] += 1
            if kind in {'name', 'attribute'} and final in funcs[p['repo']]:
                key_def[kind] += 1

    errs = [(p['repo'], e) for p in parts for e in p['errors']]
    err_total = len(errs)
    err_test = sum(1 for _, e in errs if e[1])
    err_override_repo = sum(1 for r, _ in errs if has_over.get(r))
    err_msgs = Counter(e[2] for _, e in errs)

    outside_sites = [(p['repo'], rel, n) for p in parts for rel, n in p['outside']]
    out_fixture = sum(n for _, rel, n in outside_sites if fixture_like(rel))
    out_app = sum(n for _, rel, n in outside_sites if not fixture_like(rel))

    distrib = sorted(int(r['override_sites_test']) for r in rows)
    top_repos = sorted(rows, key=lambda r: (-int(r['override_sites_test']), r['repo']))[:10]

    bands = {'0': lambda s: s == 0, '1-9': lambda s: 1 <= s <= 9, '10+': lambda s: s >= 10}
    unique_bands = {}
    for name, f in bands.items():
        repos = {r['repo'] for r in rows if f(stars[r['repo']])}
        unique_bands[name] = len(unique & repos)

    data = {
        'distribution': {
            'median': nearest_rank(distrib, 0.5), 'p75': nearest_rank(distrib, 0.75),
            'p90': nearest_rank(distrib, 0.90), 'max': max(distrib),
            'top': [{'repo': r['repo'], 'count': int(r['override_sites_test'])} for r in top_repos],
        },
        'duplicates': {
            'override_test_files': sum(hash_files.values()),
            'files_in_2plus_repos': files_multi,
            'top_hashes': [{'hash': h, 'repos': len(rs), 'files': hash_files[h]}
                           for h, rs in top_hashes],
        },
        'unique': {'overall': len(unique), 'bands': unique_bands},
        'keys': {'counts': dict(key_counts), 'with_function_def': dict(key_def)},
        'parse_errors': {'total': err_total, 'test_files': err_test,
                         'in_override_repos': err_override_repo,
                         'top_messages': err_msgs.most_common(3)},
        'outside': {'sites': sum(n for _, _, n in outside_sites),
                    'fixture_like': out_fixture, 'application': out_app,
                    'files': len(outside_sites)},
    }
    (OUT / 'followup.json').write_text(json.dumps(data, indent=1) + '\n')
    print(json.dumps(data, indent=2))


if __name__ == '__main__':
    main()
