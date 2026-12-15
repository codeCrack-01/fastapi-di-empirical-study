"""Count dependency_overrides sites in the 2,179 corpus repos (counts only)."""
import ast
import csv
import json
import multiprocessing as mp
import os
from pathlib import Path

ROOT = Path('.').resolve()
SRC = ROOT / 'study_repos/corpus'
OUT = ROOT / 'analysis/out/overrides'
SKIP_DIRS = {'venv', '.venv', 'node_modules', 'site-packages', 'build', 'dist'}
METHODS = {'update', 'pop', 'clear', 'setdefault'}


def is_dep(e):
    return isinstance(e, ast.Attribute) and e.attr == 'dependency_overrides'


def is_reset_value(v):
    if isinstance(v, ast.Dict) and not v.keys:
        return True
    if isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == 'dict' and not v.args:
        return not v.keywords
    return False


class Visitor(ast.NodeVisitor):
    def __init__(self):
        self.over = 0
        self.reset = 0
        self.keys = set()

    def _assign(self, targets, value):
        for t in targets:
            if isinstance(t, ast.Subscript) and is_dep(t.value):
                self.over += 1
                if isinstance(t.slice, ast.Name):
                    self.keys.add(t.slice.id)
            elif is_dep(t):
                self.over += 1
                if is_reset_value(value):
                    self.reset += 1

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
            if f.attr in {'pop', 'setdefault'} and node.args and isinstance(node.args[0], ast.Name):
                self.keys.add(node.args[0].id)
        self.generic_visit(node)

    def visit_Delete(self, node):
        for t in node.targets:
            if isinstance(t, ast.Subscript) and is_dep(t.value):
                self.over += 1
                self.reset += 1
            elif is_dep(t):
                self.over += 1
                self.reset += 1
        self.generic_visit(node)


def is_test(rel):
    parts = rel.split('/')
    dirs = {p.lower() for p in parts[:-1]}
    name = parts[-1]
    return ('test' in dirs or 'tests' in dirs or name.startswith('test_')
            or name.endswith('_test.py') or name == 'conftest.py')


def scan_repo(stem):
    root = SRC / stem
    n_test = 0
    over_t = over_o = reset_t = 0
    keys = set()
    errors = 0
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
                elif e.is_file(follow_symlinks=False) and e.name.endswith('.py'):
                    rel = Path(e.path).relative_to(root).as_posix()
                    test = is_test(rel)
                    if test:
                        n_test += 1
                    try:
                        tree = ast.parse(Path(e.path).read_text(encoding='utf-8', errors='replace'))
                    except Exception:
                        errors += 1
                        continue
                    v = Visitor()
                    v.visit(tree)
                    if test:
                        over_t += v.over
                        reset_t += v.reset
                        keys |= v.keys
                    else:
                        over_o += v.over
            except OSError:
                continue
    return {'repo': stem, 'n_test_files': n_test, 'override_sites_test': over_t,
            'override_sites_outside': over_o, 'reset_sites_test': reset_t,
            'distinct_key_names_test': len(keys), 'parse_errors': errors}


def main():
    man = json.loads((ROOT / 'corpus/manifest.json').read_text())['accepted']
    rows = []
    with mp.get_context('fork').Pool(8) as pool:
        for i, r in enumerate(pool.imap_unordered(scan_repo,
                                                 [x['full_name'].replace('/', '__') for x in man],
                                                 chunksize=4)):
            rows.append(r)
    stars = {x['full_name'].replace('/', '__'): x.get('stars_gh') for x in man}
    for r in rows:
        r['stars_gh'] = stars.get(r['repo'])
        r['has_test_files'] = 'yes' if r['n_test_files'] > 0 else 'no'
    rows.sort(key=lambda r: r['repo'])
    with (OUT / 'per_repo.csv').open('w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['repo', 'stars_gh', 'has_test_files', 'n_test_files',
                    'override_sites_test', 'override_sites_outside',
                    'reset_sites_test', 'distinct_key_names_test'])
        for r in rows:
            w.writerow([r['repo'], r['stars_gh'], r['has_test_files'],
                        r['n_test_files'], r['override_sites_test'],
                        r['override_sites_outside'], r['reset_sites_test'],
                        r['distinct_key_names_test']])
    (OUT / 'summary.json').write_text(json.dumps(rows, indent=1) + '\n')
    print('repos', len(rows), 'parse errors', sum(r['parse_errors'] for r in rows))


if __name__ == '__main__':
    main()
