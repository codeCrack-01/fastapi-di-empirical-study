"""Why apps fail to run: classify existing attempt records and logs."""
import csv
import json
import os
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('.').resolve()
SRC = ROOT / 'study_repos/corpus'
U = ROOT / 'analysis/out/unseen/results'
APPS = Path('/home/zain_khan/Documents/fastapi/unseen/apps')
LOGS2 = Path('/home/zain_khan/Documents/fastapi/task1_v2_work/logs')
OUT = ROOT / 'analysis/out/runnability'
CELLS = ['D2_g1', 'D2_g2', 'D2_g3', 'D2_g4', 'T_B0', 'T_B1_9', 'T_B10', 'HARNESS_TEST']
RESOLVER = ['Could not find a version', 'No matching distribution',
            'ResolutionImpossible', 'No solution found',
            'requires a different Python', 'Requires-Python']
SECOND = [
    ('missing module', [r'ModuleNotFoundError', r'No module named']),
    ('missing environment variable or settings',
     [r'environment variable', r'env var', r"KeyError: '.*(KEY|SECRET|TOKEN)",
      r'ImproperlyConfigured', r'field required']),
    ('database or network connection refused',
     [r'OperationalError', r'could not connect', r'Connection refused',
      r'Name or service not known', r'psycopg', r'asyncpg', r'redis',
      r'kafka', r'mongo', r'elasticsearch']),
    ('file or path missing', [r'FileNotFoundError', r'No such file or directory']),
    ('syntax or version error', [r'SyntaxError', r'requires-python',
                                 r'Requires-Python', r'only supported on Python',
                                 r"No module named 'distutils'"]),
]


def second_label(text):
    for name, pats in SECOND:
        for p in pats:
            if re.search(p, text, re.I):
                return name
    return 'other'


def read(p):
    try:
        return p.read_text(errors='replace')
    except Exception:
        return ''


def repo_texts(repo):
    out = {}
    root = SRC / repo
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in
                       {'venv', '.venv', 'node_modules', 'site-packages', 'build', 'dist'}]
        for fn in filenames:
            p = Path(dirpath) / fn
            try:
                out[p.relative_to(root).as_posix()] = p.read_text(errors='replace')
            except Exception:
                out[p.relative_to(root).as_posix()] = ''
    return out


def features(repo):
    files = repo_texts(repo)
    names = set(files)
    base = {k: v for k, v in files.items() if '/' not in k}
    req = '\n'.join(v for k, v in base.items() if k.startswith('requirements'))
    pyproj = base.get('pyproject.toml', '')
    dep_text = req + '\n' + pyproj
    pinned = any(Path(n).name in ('poetry.lock', 'Pipfile.lock', 'uv.lock', 'pdm.lock')
                 for n in names)
    if not pinned:
        pinned = any(Path(k).name.startswith('requirements') and '==' in v
                     for k, v in base.items())
    docker = (any(Path(n).name.startswith('Dockerfile') for n in names)
              or any(re.match(r'docker-compose.*\.(yml|yaml)$', Path(n).name) for n in names)
              or any(Path(n).name in ('compose.yml', 'compose.yaml') for n in names))
    env = any(Path(n).name in ('.env.example', '.env.sample', '.env.template', 'env.example')
              for n in names)
    dbpkgs = ('sqlalchemy', 'sqlmodel', 'psycopg', 'asyncpg', 'pymysql',
              'mysqlclient', 'pymongo', 'motor', 'redis', 'databases',
              'tortoise', 'peewee', 'alembic', 'prisma')
    db = any(p in dep_text.lower() for p in dbpkgs)
    pyver = ('requires-python' in pyproj or 'python_requires' in base.get('setup.py', '')
             or any(Path(n).name in ('.python-version', 'runtime.txt') for n in names)
             or any(re.search(r'FROM\s+python:', v, re.I) for k, v in files.items()
                    if Path(k).name.startswith('Dockerfile')))
    return {'pinned': pinned, 'docker': docker, 'env_example': env,
            'db_package': db, 'python_version': pyver}


def band(s):
    return '0' if s == 0 else ('1-9' if s <= 9 else '10+')


def s1_attempt(rec, repo):
    inst = [rec.get('install_ok_1'), rec.get('install_ok_2')]
    install_ok = any(x is True for x in inst)
    logs = ''
    for n in ('install_1.log', 'install_2.log', 'fastapi_1.log', 'fastapi_2.log'):
        logs += read(APPS / repo / n)
    if rec.get('success'):
        return 'usable', None
    if not install_ok:
        if any(p.lower() in logs.lower() for p in RESOLVER):
            return 'dependency resolution', None
        return 'install', None
    if rec.get('entry'):
        return 'route listing', None
    imp = ''
    for n in ('import_1.log', 'import_2.log'):
        imp += read(APPS / repo / n)
    text = imp + '\n' + (rec.get('failure_detail') or '')
    if 'no FastAPI app object found' in text:
        return 'app object', None
    return 'import', second_label(text)


def s2_attempt(repo):
    inst = read(LOGS2 / f'{repo}_install.log')
    imp = read(LOGS2 / f'{repo}_import.log')
    ok = 'Successfully installed' in inst or 'Requirement already satisfied' in inst
    if not ok:
        if any(p.lower() in inst.lower() for p in RESOLVER):
            return 'dependency resolution', None
        return 'install', None
    m = re.search(r'\{"routes":\s*(\d+)', imp)
    if m:
        return ('usable', None) if int(m.group(1)) > 0 else ('route listing', None)
    if 'no FastAPI app object' in imp:
        return 'app object', None
    if imp.strip():
        return 'import', second_label(imp)
    return 'import', 'other'


def main():
    man = json.loads((ROOT / 'corpus/manifest.json').read_text())['accepted']
    stars = {x['full_name'].replace('/', '__'): x.get('stars_gh') for x in man}
    rows = []
    for cell in CELLS:
        for p in sorted((U / cell).glob('*.json')):
            if p.name == 'progress.json':
                continue
            rec = json.loads(p.read_text())
            repo = rec.get('repo', p.stem)
            stage, label = s1_attempt(rec, repo)
            rows.append({'source': 'S1', 'cell': cell, 'repo': repo,
                         'band': band(stars.get(repo, 0)), 'stage': stage,
                         'label': label, 'success': stage == 'usable'})
    for p in sorted(LOGS2.glob('*_install.log')):
        repo = p.name[:-len('_install.log')]
        stage, label = s2_attempt(repo)
        rows.append({'source': 'S2', 'cell': 'task1_v2', 'repo': repo,
                     'band': band(stars.get(repo, 0)), 'stage': stage,
                     'label': label, 'success': stage == 'usable'})
    feats = {r: features(r) for r in {x['repo'] for x in rows}}
    for r in rows:
        r.update(feats[r['repo']])

    (OUT / 'attempts.csv').write_text('')
    with (OUT / 'attempts.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['source', 'cell', 'repo', 'band',
                                           'stage', 'label', 'success',
                                           'pinned', 'docker', 'env_example',
                                           'db_package', 'python_version'])
        w.writeheader()
        w.writerows(rows)

    # aggregates
    bands = ['0', '1-9', '10+']
    stage_counts = {b: Counter() for b in bands}
    stage_counts['all'] = Counter()
    label_counts = {b: Counter() for b in bands}
    label_counts['all'] = Counter()
    for r in rows:
        stage_counts[r['band']][r['stage']] += 1
        stage_counts['all'][r['stage']] += 1
        if r['stage'] in {'import', 'startup'}:
            label_counts[r['band']][r['label']] += 1
            label_counts['all'][r['label']] += 1
    feat_rows = {}
    for f in ['pinned', 'docker', 'env_example', 'db_package', 'python_version']:
        cells = {}
        for val in (True, False):
            sub = [r for r in rows if r[f] is val]
            cells['yes' if val else 'no'] = {
                'n': len(sub), 'usable': sum(1 for r in sub if r['success'])}
        feat_rows[f] = cells

    nonusable = [r for r in rows if not r['success']]
    causes = Counter()
    for r in nonusable:
        causes[r['stage'] if r['stage'] != 'import' else f"import:{r['label']}"] += 1
    top = causes.most_common()
    top2 = sum(v for _, v in top[:2]) / len(nonusable) if nonusable else 0
    mx = (top[0][1] / len(nonusable)) if nonusable else 0

    out = {'n_s1': sum(1 for r in rows if r['source'] == 'S1'),
           'n_s2': sum(1 for r in rows if r['source'] == 'S2'),
           'stages': {k: dict(v) for k, v in stage_counts.items()},
           'labels': {k: dict(v) for k, v in label_counts.items()},
           'features': feat_rows,
           'causes': dict(top), 'top2_share': round(100 * top2, 2),
           'max_share': round(100 * mx, 2),
           'missing_logs': 0}
    (OUT / 'summary.json').write_text(json.dumps(out, indent=1) + '\n')

    # hand-check
    others = [r for r in rows if r['label'] == 'other']
    rng = random.Random(7)
    sample = rng.sample(others, min(20, len(others)))
    hand = []
    for r in sample:
        repo = r['repo']
        if r['source'] == 'S1':
            p = APPS / repo / 'import_2.log'
            if not p.is_file():
                p = APPS / repo / 'import_1.log'
        else:
            p = LOGS2 / f'{repo}_import.log'
        lines = read(p).splitlines()[-5:]
        hand.append({'source': r['source'], 'repo': repo, 'stage': r['stage'],
                     'lines': lines})
    (OUT / 'handcheck.json').write_text(json.dumps(hand, indent=1) + '\n')
    print(json.dumps({'n_s1': out['n_s1'], 'n_s2': out['n_s2'],
                      'stages': out['stages'], 'labels': out['labels'],
                      'top2_share': out['top2_share'],
                      'max_share': out['max_share'],
                      'other_sample': len(hand)}, indent=2))


if __name__ == '__main__':
    main()
