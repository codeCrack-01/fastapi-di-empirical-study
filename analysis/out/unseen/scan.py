"""Eligibility and text-group scan for the unseen-app protocol.

Uses only metadata (manifest stars) and plain text searches over .py files.
No extractor is imported or run.
"""
import json
import multiprocessing as mp
import re
from pathlib import Path

ROOT = Path('.').resolve()
SRC = ROOT / 'study_repos/corpus'
REPORTS = ROOT / 'corpus/reports_v0.4'
OUT = ROOT / 'analysis/out/unseen'
ATTEMPT_ROOT = Path('/home/zain_khan/Documents/fastapi/task1_v2_work/venvs')
FACTORY_RE = re.compile(r'def\s+(create_app|get_application|create_application)\s*\(')


def scan(stem):
    root = SRC / stem
    dep_files = []
    for name in ('requirements.txt', 'pyproject.toml', 'setup.py'):
        p = root / name
        if p.is_file():
            dep_files.append(name)
    has_depends = False
    g1 = g2 = g3 = False
    pyfiles = 0
    for p in root.rglob('*.py'):
        if '.git' in p.parts:
            continue
        pyfiles += 1
        try:
            text = p.read_text(encoding='utf-8', errors='replace')
        except Exception:
            continue
        if 'Depends(' in text:
            has_depends = True
        if not g1 and 'include_router(' in text and 'dependencies=' in text:
            g1 = True
        if not g2 and 'Annotated[' in text and 'Depends' in text:
            lines = text.splitlines()
            for i, line in enumerate(lines):
                if 'Annotated[' in line:
                    window = ' '.join(lines[i:i + 4])
                    if 'Depends' in window:
                        g2 = True
                        break
        if not g3 and FACTORY_RE.search(text):
            g3 = True
    g4 = not (g1 or g2 or g3)
    return {'repo': stem, 'dep_files': dep_files, 'has_depends': has_depends,
            'py_files': pyfiles, 'g1': g1, 'g2': g2, 'g3': g3, 'g4': g4}


def main():
    stems = sorted(p.stem for p in REPORTS.glob('*.json'))
    attempted = sorted(p.name for p in ATTEMPT_ROOT.iterdir() if p.is_dir())
    with mp.get_context('fork').Pool(8) as pool:
        rows = pool.map(scan, stems, chunksize=8)
    man = {x['full_name'].replace('/', '__'): x
           for x in json.load(open(ROOT / 'corpus/manifest.json'))['accepted']}
    for r in rows:
        r['stars'] = man[r['repo']].get('stars_gh')
        r['eligible'] = bool(r['dep_files']) and r['has_depends']
        r['attempted_before'] = r['repo'] in set(attempted)
        r['pool'] = (not r['attempted_before'])
    out = {'stems': stems, 'attempted_before': attempted, 'rows': rows}
    (OUT / 'scan.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({
        'repos': len(rows),
        'attempted_before': len(attempted),
        'eligible': sum(r['eligible'] for r in rows),
        'eligible_pool': sum(r['eligible'] and r['pool'] for r in rows),
        'with_stars': sum(1 for r in rows if r['eligible'] and r['pool'] and r['stars'] is not None),
        'g1': sum(r['eligible'] and r['pool'] and r['g1'] for r in rows),
        'g2': sum(r['eligible'] and r['pool'] and r['g2'] for r in rows),
        'g3': sum(r['eligible'] and r['pool'] and r['g3'] for r in rows),
        'g4': sum(r['eligible'] and r['pool'] and r['g4'] for r in rows),
    }, indent=2))


if __name__ == '__main__':
    main()
