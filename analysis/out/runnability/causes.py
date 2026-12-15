"""Causes follow-up: last errors and app-object categories."""
import ast
import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('.').resolve()
SRC = ROOT / 'study_repos/corpus'
APPS = Path('/home/zain_khan/Documents/fastapi/unseen/apps')
LOGS2 = Path('/home/zain_khan/Documents/fastapi/task1_v2_work/logs')
OUT = ROOT / 'analysis/out/runnability'
ERR = re.compile(
    r'(?i)^\s*(ERROR:|error:|FAILED|fatal error:|×|TIMEOUT after|'
    r'note: This error originates|The conflict is caused by|ResolutionImpossible|'
    r'No matching distribution|Could not find a version|'
    r'requires a different Python|Failed building wheel|Failed to build|'
    r'Cannot install|undefined reference|Read timed out)')
PATTERNS = [
    ('no dependency manifest found',
     [r'neither .* nor .* found', r'does not appear to be a Python project',
      r"No such file or directory: 'requirements\.txt'"]),
    ('Python version mismatch',
     [r'requires a different Python', r'Requires-Python', r'requires-python',
      r"not in '>=", r"not in '<", r'Python version']),
    ('package build failure',
     [r'Failed building wheel', r'Failed to build', r'error: subprocess-exited',
      r'subprocess-exited-with-error', r'Encountered error while generating package metadata',
      r'fatal error:', r'error: command', r'CMake Error', r'maturin', r'cargo',
      r'pg_config', r'\.h: No such file', r'undefined reference',
      r"No module named 'distutils'"]),
    ('version conflict between requirements',
     [r'ResolutionImpossible', r'conflict is caused by', r'The conflict is caused by',
      r'Cannot install', r'depends on']),
    ('package not found, yanked or private',
     [r'No matching distribution', r'Could not find a version', r'yanked',
      r'not available', r'\b404\b', r'\b403\b', r'\b401\b']),
    ('VCS or local-path dependency',
     [r'git\+', r'ssh://', r'file://', r'-e \.', r'@ file:',
      r'could not read Username', r'Repository not found']),
    ('timeout', [r'TIMEOUT after', r'Read timed out', r'timed out']),
]


def classify_error(line):
    for name, pats in PATTERNS:
        for p in pats:
            if re.search(p, line, re.I):
                return name
    return 'other'


def log_text_row(row):
    repo = row['repo']
    if row['source'] == 'S1':
        return ''.join((APPS / repo / n).read_text(errors='replace')
                       if (APPS / repo / n).is_file() else ''
                       for n in ('install_1.log', 'install_2.log',
                                 'fastapi_1.log', 'fastapi_2.log'))
    p = LOGS2 / f'{repo}_install.log'
    return p.read_text(errors='replace') if p.is_file() else ''


def import_text_row(row):
    repo = row['repo']
    if row['source'] == 'S1':
        return ''.join((APPS / repo / n).read_text(errors='replace')
                       if (APPS / repo / n).is_file() else ''
                       for n in ('import_1.log', 'import_2.log'))
    p = LOGS2 / f'{repo}_import.log'
    return p.read_text(errors='replace') if p.is_file() else ''


def last_error(text):
    lines = [x for x in text.splitlines() if x.strip()]
    for line in reversed(lines):
        if ERR.search(line):
            return line.strip()
    return lines[-1].strip() if lines else ''


def fastapi_calls(repo):
    calls = []
    factory = False
    root = SRC / repo
    for p in root.rglob('*.py'):
        if any(x in p.parts for x in ('venv', '.venv', 'node_modules',
                                      'site-packages', 'build', 'dist')):
            continue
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
            if not isinstance(n, ast.Call):
                continue
            f = n.func
            name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else '')
            if name != 'FastAPI':
                continue
            calls.append(n)
            cur = parents.get(n)
            while cur is not None:
                if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    factory = True
                    break
                cur = parents.get(cur)
    return len(calls), factory


def main():
    rows = list(csv.DictReader(open(OUT / 'attempts.csv')))
    s1 = [r for r in rows if r['source'] == 'S1']
    s2 = [r for r in rows if r['source'] == 'S2']

    err_rows = [r for r in rows if r['stage'] in {'install', 'dependency resolution'}]
    err_causes = Counter()
    err_examples = {}
    for r in err_rows:
        line = last_error(log_text_row(r))
        cat = classify_error(line)
        r['_cause3'] = cat
        err_causes[cat] += 1
        err_examples.setdefault(cat, line)

    app_rows = [r for r in rows if r['stage'] == 'app object']
    app_causes = Counter()
    for r in app_rows:
        n, factory = fastapi_calls(r['repo'])
        imp = import_text_row(r)
        if n == 0:
            cat = 'no FastAPI( call in the repo'
        elif factory:
            cat = 'app created inside a factory function'
        elif n > 1:
            cat = 'several FastAPI( objects and none chosen'
        elif re.search(r'ModuleNotFoundError|ImportError', imp):
            cat = 'app in a path the importer could not reach'
        else:
            cat = 'other'
        r['_cause4'] = cat
        app_causes[cat] += 1

    others = [r for r in rows if r.get('_cause3') == 'other' or r.get('_cause4') == 'other']
    rng = random.Random(7)
    sample = rng.sample(others, min(20, len(others)))
    hand = []
    for r in sample:
        if r.get('_cause3') == 'other':
            if r['source'] == 'S1':
                p = APPS / r['repo'] / 'install_2.log'
                if not p.is_file():
                    p = APPS / r['repo'] / 'install_1.log'
            else:
                p = LOGS2 / f"{r['repo']}_install.log"
        else:
            if r['source'] == 'S1':
                p = APPS / r['repo'] / 'import_2.log'
                if not p.is_file():
                    p = APPS / r['repo'] / 'import_1.log'
            else:
                p = LOGS2 / f"{r['repo']}_import.log"
        lines = p.read_text(errors='replace').splitlines()[-5:] if p.is_file() else []
        hand.append({'source': r['source'], 'repo': r['repo'],
                     'cause': r.get('_cause3') if r.get('_cause3') == 'other' else r.get('_cause4'),
                     'lines': lines})

    out = {
        's1_stages': dict(Counter(r['stage'] for r in s1)),
        's2_stages': dict(Counter(r['stage'] for r in s2)),
        'errors_total': len(err_rows),
        'error_causes': dict(err_causes),
        'app_total': len(app_rows), 'app_causes': dict(app_causes),
        'other_total': len(others), 'other_sampled': len(hand),
    }
    (OUT / 'causes.json').write_text(json.dumps(out, indent=1) + '\n')
    (OUT / 'causes_handcheck.json').write_text(json.dumps(hand, indent=1) + '\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
