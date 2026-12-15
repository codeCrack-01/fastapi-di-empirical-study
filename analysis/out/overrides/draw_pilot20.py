"""Draw the pilot 20 (rules in pilot20_protocol.md)."""
import ast
import csv
import hashlib
import io
import json
import os
import random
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


def empty_reset(v):
    if isinstance(v, ast.Dict) and not v.keys:
        return True
    if isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == 'dict' and not v.args:
        return not v.keywords
    return False


class V(ast.NodeVisitor):
    def __init__(self):
        self.over = 0
        self.sites = []
        self.resets = []
        self.stack = []

    def visit_FunctionDef(self, node):
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def _assign(self, targets, value, node):
        for t in targets:
            if isinstance(t, ast.Subscript) and is_dep(t.value):
                self.over += 1
                if isinstance(node, ast.Assign):
                    self.sites.append({
                        'line': node.lineno,
                        'key_text': ast.unparse(t.slice),
                        'value_text': ast.unparse(value),
                        'func': self.stack[-1] if self.stack else '<module>',
                        'key_node': t.slice,
                    })
            elif is_dep(t):
                self.over += 1
                if empty_reset(value):
                    self.resets.append(node.lineno)

    def visit_Assign(self, node):
        self._assign(node.targets, node.value, node)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if node.value is not None:
            self._assign([node.target], node.value, node)
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        self._assign([node.target], None, node)
        self.generic_visit(node)

    def visit_Call(self, node):
        f = node.func
        if isinstance(f, ast.Attribute) and is_dep(f.value) and f.attr in METHODS:
            self.over += 1
            if f.attr in {'pop', 'clear'}:
                self.resets.append(node.lineno)
        self.generic_visit(node)

    def visit_Delete(self, node):
        for t in node.targets:
            if isinstance(t, ast.Subscript) and is_dep(t.value):
                self.over += 1
                self.resets.append(node.lineno)
            elif is_dep(t):
                self.over += 1
                self.resets.append(node.lineno)
        self.generic_visit(node)


def walk_py(root):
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
                    if e.name not in SKIP_DIRS:
                        stack.append(Path(e.path))
                elif e.is_file(follow_symlinks=False) and e.name.endswith('.py'):
                    yield Path(e.path)
            except OSError:
                continue


def scan_repo(repo):
    root = SRC / repo
    hashes = []
    sites = []
    resets = {}
    for p in walk_py(root):
        rel = p.relative_to(root).as_posix()
        if not is_test(rel):
            continue
        text = p.read_text(encoding='utf-8', errors='replace')
        try:
            tree = ast.parse(text)
        except Exception:
            continue
        v = V()
        v.visit(tree)
        if v.over:
            h = hashlib.sha256(normalize(text).encode()).hexdigest()
            hashes.append(h)
            if v.sites:
                for s in v.sites:
                    s.update({'repo': repo, 'file': rel})
                    sites.append(s)
                resets[rel] = min(v.resets) if v.resets else None
    return {'repo': repo, 'hashes': hashes, 'sites': sites, 'resets': resets}


def defs_for(repo, names):
    out = defaultdict(list)
    root = SRC / repo
    for p in walk_py(root):
        if any(x in p.parts for x in SKIP_DIRS):
            continue
        try:
            tree = ast.parse(p.read_text(encoding='utf-8', errors='replace'))
        except Exception:
            continue
        rel = p.relative_to(root).as_posix()
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in names:
                out[n.name].append((rel, n.lineno))
    return out


def main():
    rows = list(csv.DictReader(open(OUT / 'per_repo.csv')))
    stars = {r['repo']: int(r['stars_gh']) for r in rows}
    repos = [r['repo'] for r in rows if int(r['override_sites_test']) > 0]

    scans = [scan_repo(r) for r in repos]
    hash_repos = defaultdict(set)
    for s in scans:
        for h in s['hashes']:
            hash_repos[h].add(s['repo'])
    frame = {s['repo'] for s in scans if any(len(hash_repos[h]) == 1 for h in s['hashes'])}

    cands = []
    reset_map = {}
    for s in scans:
        if s['repo'] not in frame:
            continue
        for site in s['sites']:
            site['band'] = '0' if stars[site['repo']] == 0 else ('1-9' if stars[site['repo']] <= 9 else '10+')
            cands.append(site)
        reset_map.update({(s['repo'], f): v for f, v in s['resets'].items()})

    quotas = [('0', 8), ('1-9', 8), ('10+', 4)]
    rng = random.Random(7)
    selected = []
    per_repo = Counter()
    for band, quota in quotas:
        group = [c for c in cands if c['band'] == band]
        group.sort(key=lambda c: (c['repo'], c['file'], c['line'], c['key_text'], c['value_text']))
        rng.shuffle(group)
        got = 0
        for c in group:
            if got >= quota:
                break
            if per_repo[c['repo']] >= 2:
                continue
            selected.append(c)
            per_repo[c['repo']] += 1
            got += 1

    need = defaultdict(set)
    for c in selected:
        k = c['key_node']
        if isinstance(k, ast.Name):
            need[c['repo']].add(k.id)
        elif isinstance(k, ast.Attribute):
            need[c['repo']].add(k.attr)

    defmaps = {repo: defs_for(repo, names) for repo, names in need.items()}

    with (OUT / 'pilot20.csv').open('w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['repo', 'file', 'line', 'band', 'key_text', 'value_text',
                    'test_function', 'def_location', 'reset_line'])
        for c in selected:
            k = c['key_node']
            final = k.id if isinstance(k, ast.Name) else (k.attr if isinstance(k, ast.Attribute) else None)
            loc = 'none'
            if final:
                defs = defmaps.get(c['repo'], {}).get(final, [])
                if len(defs) == 1:
                    loc = f'{defs[0][0]}:{defs[0][1]}'
                elif len(defs) > 1:
                    loc = 'several'
            rl = reset_map.get((c['repo'], c['file']))
            w.writerow([c['repo'], c['file'], c['line'], c['band'], c['key_text'],
                        c['value_text'], c['func'], loc,
                        rl if rl is not None else 'none'])

    counts = Counter(c['band'] for c in selected)
    print(json.dumps({'band_counts': dict(counts), 'total': len(selected),
                      'frame': len(frame), 'candidates': len(cands)}, indent=2))


if __name__ == '__main__':
    main()
