"""Follow-up 2 counts (rules fixed in followup2_protocol.md)."""
import ast
import csv
import json
import multiprocessing as mp
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('.').resolve()
SRC = ROOT / 'study_repos/corpus'
OUT = ROOT / 'analysis/out/overrides'
SKIP_DIRS = {'venv', '.venv', 'node_modules', 'site-packages', 'build', 'dist'}
AUTH = re.compile(r'current_user|current_active|active_user|authenticat|token|jwt|permission|role|scope|superuser|admin|verify|require_|api_key|oauth', re.I)
DB = re.compile(r'\bdb\b|session|database|engine|conn', re.I)


def is_dep(e):
    return isinstance(e, ast.Attribute) and e.attr == 'dependency_overrides'


def is_test(rel):
    parts = rel.split('/')
    dirs = {p.lower() for p in parts[:-1]}
    name = parts[-1]
    return ('test' in dirs or 'tests' in dirs or name.startswith('test_')
            or name.endswith('_test.py') or name == 'conftest.py')


def is_patch_receiver(e):
    if isinstance(e, ast.Attribute):
        return e.attr == 'patch'
    if isinstance(e, ast.Name):
        return e.id == 'patch'
    return False


class V(ast.NodeVisitor):
    def __init__(self, test):
        self.test = test
        self.a = 0
        self.b = False
        self.keys = []
        self.authz = False
        self.path_login = False
        self.stack = []

    def visit_FunctionDef(self, node):
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def _key(self, k):
        if isinstance(k, ast.Name):
            self.keys.append(k.id)
        elif isinstance(k, ast.Attribute):
            self.keys.append(k.attr)

    def _assign(self, targets):
        for t in targets:
            if isinstance(t, ast.Subscript) and is_dep(t.value):
                self._key(t.slice)

    def visit_Assign(self, node):
        self._assign(node.targets)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        self._assign([node.target])
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        self._assign([node.target])
        self.generic_visit(node)

    def visit_Delete(self, node):
        for t in node.targets:
            if isinstance(t, ast.Subscript) and is_dep(t.value):
                self._key(t.slice)
        self.generic_visit(node)

    def visit_Constant(self, node):
        if isinstance(node.value, str):
            if node.value == 'Authorization':
                self.authz = True
            if node.value.startswith('/') and ('login' in node.value.lower()
                                               or 'token' in node.value.lower()):
                self.path_login = True
        self.generic_visit(node)

    def visit_Call(self, node):
        f = node.func
        name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else '')
        if self.test and isinstance(f, ast.Attribute):
            if f.attr == 'setitem' and node.args and is_dep(node.args[0]):
                self.a += 1
            elif f.attr == 'setattr':
                hit = bool(node.args and is_dep(node.args[0]))
                if not hit:
                    hit = any(isinstance(a, ast.Constant) and isinstance(a.value, str)
                              and a.value.endswith('dependency_overrides') for a in node.args)
                if hit:
                    self.a += 1
            elif f.attr == 'dict' and is_patch_receiver(f.value):
                hit = bool(node.args and is_dep(node.args[0]))
                if not hit:
                    hit = any(isinstance(a, ast.Constant) and isinstance(a.value, str)
                              and a.value.endswith('dependency_overrides') for a in node.args)
                if hit:
                    self.a += 1
        if self.test and name in {'FastAPI', 'create_app', 'get_application'} and self.stack:
            self.b = True
        self.generic_visit(node)


def scan(repo):
    root = SRC / repo
    a = 0
    b = False
    keys = []
    authz = path = False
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
                    continue
                if not (e.is_file(follow_symlinks=False) and e.name.endswith('.py')):
                    continue
                rel = Path(e.path).relative_to(root).as_posix()
                test = is_test(rel)
                try:
                    tree = ast.parse(Path(e.path).read_text(encoding='utf-8', errors='replace'))
                except Exception:
                    continue
                v = V(test)
                v.visit(tree)
                if test:
                    a += v.a
                    b = b or v.b
                    authz = authz or v.authz
                    path = path or v.path_login
                keys += v.keys
            except OSError:
                continue
    return {'repo': repo, 'a_sites': a, 'b_yes': b, 'keys': keys,
            'authz': authz, 'path_login': path}


def band(s):
    return '0' if s == 0 else ('1-9' if s <= 9 else '10+')


def main():
    rows = list(csv.DictReader(open(OUT / 'per_repo.csv')))
    stars = {r['repo']: int(r['stars_gh']) for r in rows}
    reset = {r['repo']: int(r['reset_sites_test']) for r in rows}
    over_test = {r['repo']: int(r['override_sites_test']) for r in rows}
    with mp.get_context('fork').Pool(8) as pool:
        parts = pool.map(scan, [r['repo'] for r in rows], chunksize=2)
    by = {p['repo']: p for p in parts}

    bands = ['0', '1-9', '10+']
    A = {'repos': Counter(), 'sites': Counter()}
    B = {b: {'yes': 0, 'no': 0} for b in bands}
    C = Counter()
    D = {'sites': defaultdict(Counter), 'repos': defaultdict(lambda: defaultdict(set))}
    E = {'auth_repos': 0, 'yes': 0, 'no': 0}

    for r in rows:
        repo = r['repo']
        st = stars[repo]
        bd = band(st)
        p = by[repo]
        a_yes = p['a_sites'] > 0
        if a_yes:
            A['repos'][bd] += 1
            A['sites'][bd] += p['a_sites']
        if over_test[repo] > 0:
            B[bd]['yes' if p['b_yes'] else 'no'] += 1
        if over_test[repo] > 0 and reset[repo] == 0:
            C[(a_yes, p['b_yes'])] += 1
        cats = set()
        for k in p['keys']:
            if AUTH.search(k):
                cat = 'auth'
            elif DB.search(k):
                cat = 'db'
            else:
                cat = 'other'
            D['sites'][bd][cat] += 1
            D['repos'][bd][cat].add(repo)
            if cat == 'auth':
                cats.add('auth')
        if 'auth' in cats:
            E['auth_repos'] += 1
            if p['authz'] or p['path_login']:
                E['yes'] += 1
            else:
                E['no'] += 1

    out = {
        'A': {'repos': dict(A['repos']), 'sites': dict(A['sites'])},
        'B': B,
        'C': {f'a={int(k[0])},b={int(k[1])}': v for k, v in C.items()},
        'D': {
            'sites': {b: dict(D['sites'][b]) for b in bands},
            'repos': {b: {c: len(s) for c, s in D['repos'][b].items()} for b in bands},
        },
        'E': E,
    }
    (OUT / 'followup2.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
