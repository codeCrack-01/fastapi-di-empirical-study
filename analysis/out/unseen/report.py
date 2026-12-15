"""Counts-only report for the unseen runtime-truth collection."""
import json
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path('analysis/out/unseen')
CELLS = ['D2_g1', 'D2_g2', 'D2_g3', 'D2_g4', 'T_B0', 'T_B1_9', 'T_B10']
SCAN = {r['repo']: r for r in json.loads((BASE / 'scan.json').read_text())['rows']}


def load_cell(cell):
    rows = []
    for p in sorted((BASE / 'results' / cell).glob('*.json')):
        if p.name == 'progress.json':
            continue
        rows.append(json.loads(p.read_text()))
    return rows


def median(xs):
    xs = sorted(xs)
    if not xs:
        return 0
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def main():
    data = {c: load_cell(c) for c in CELLS}
    lines = ['# Runtime answer keys for unseen apps: counts',
             '',
             'Counts only. Batch T results are not opened beyond these counts.',
             'Protocol: `analysis/out/unseen/protocol.md` '
             f"(sha256 `{(BASE / 'protocol.hash').read_text().split()[0]}`).",
             '']

    lines += ['## Attempts and successes by cell', '',
              '| Cell | Attempts | Successes | Success at attempt 1 | Success at attempt 2 |',
              '|---|---:|---:|---:|---:|']
    tot_a = tot_s = 0
    for c in CELLS:
        rows = data[c]
        succ = [r for r in rows if r.get('success')]
        a1 = sum(1 for r in succ if r.get('attempt') == 1)
        a2 = sum(1 for r in succ if r.get('attempt') == 2)
        tot_a += len(rows)
        tot_s += len(succ)
        lines.append(f'| {c} | {len(rows)} | {len(succ)} | {a1} | {a2} |')
    lines.append(f'| all | {tot_a} | {tot_s} | '
                 f'{sum(1 for c in CELLS for r in data[c] if r.get("success") and r.get("attempt") == 1)} | '
                 f'{sum(1 for c in CELLS for r in data[c] if r.get("success") and r.get("attempt") == 2)} |')
    lines.append('')

    lines += ['## Failures by category and cell', '',
              '| Cell | missing env/secret | DB/external service | missing system package | private/unavailable dep | Python version | other |',
              '|---|---:|---:|---:|---:|---:|---:|']
    cats = ['missing environment variable or secret',
            'needs a database or external service', 'missing system package',
            'private or unavailable dependency', 'Python version problem', 'other']
    for c in CELLS:
        cnt = Counter(r.get('failure_category') for r in data[c] if not r.get('success'))
        lines.append('| ' + c + ' | ' + ' | '.join(str(cnt.get(k, 0)) for k in cats) + ' |')
    lines.append('')

    t_cells = [c for c in CELLS if c.startswith('T_')]
    lines += ['## Install success rate by star band (batch T)', '',
              '| Band | Attempts | Installed | Install success rate | Successes | Underfilled |',
              '|---|---:|---:|---:|---:|---|']
    for c in t_cells:
        rows = data[c]
        inst = sum(1 for r in rows if r.get('installed'))
        succ = sum(1 for r in rows if r.get('success'))
        rate = 100 * inst / len(rows) if rows else 0
        lines.append(f"| {c[2:]} | {len(rows)} | {inst} | {rate:.2f}% | {succ} | "
                     f"{'yes' if succ < 8 else 'no'} |")
    lines.append('')

    attempted = [r for c in CELLS for r in data[c]]
    succeeded = [r for r in attempted if r.get('success')]
    lines += ['## Repo size and stars: attempted versus succeeded', '',
              '| Group | Repos | Median .py files | Median stars |',
              '|---|---:|---:|---:|']
    for label, rows in (('attempted', attempted), ('succeeded', succeeded)):
        files = [SCAN[r['repo']]['py_files'] for r in rows if r['repo'] in SCAN]
        stars = [SCAN[r['repo']]['stars'] for r in rows if r['repo'] in SCAN]
        lines.append(f'| {label} | {len(rows)} | {median(files):g} | {median(stars):g} |')
    lines.append('')

    lines += ['## Routes and provider pairs per batch', '',
              '| Batch | Successes | Routes | Provider pairs |',
              '|---|---:|---:|---:|']
    for label, cells in (('D2', [c for c in CELLS if c.startswith('D2_')]),
                         ('T', t_cells)):
        rows = [r for c in cells for r in data[c] if r.get('success')]
        routes = sum(r.get('route_count', 0) for r in rows)
        pairs = sum(r.get('provider_pairs', 0) for r in rows)
        lines.append(f'| {label} | {len(rows)} | {routes} | {pairs} |')
    lines.append('')

    lines += ['## Installed FastAPI versions', '',
              '| Version | Successes |', '|---|---:|']
    vers = Counter(r.get('fastapi') for r in succeeded)
    for v, n in sorted(vers.items(), key=lambda kv: str(kv[0])):
        lines.append(f'| {v} | {n} |')
    lines.append('')

    (BASE / 'truth_report.md').write_text('\n'.join(lines) + '\n')
    print('wrote truth_report.md', len(attempted), 'attempts', len(succeeded), 'successes')


if __name__ == '__main__':
    main()
