"""Build the eligible pool, star strata and the locked candidate orders.

Reads analysis/out/unseen/scan.json (metadata + text search only).
Writes eligible.csv, strata.json, d2_candidates.json.
"""
import csv
import json
import random
from pathlib import Path

OUT = Path('analysis/out/unseen')
data = json.loads((OUT / 'scan.json').read_text())
rows = [r for r in data['rows'] if r['eligible'] and r['pool']]
rows.sort(key=lambda r: (r['stars'], r['repo']))

n = len(rows)
bounds = [k * n // 4 for k in range(5)]
for i, r in enumerate(rows):
    for k in range(4):
        if bounds[k] <= i < bounds[k + 1]:
            r['stratum'] = f'S{k + 1}'
            r['stratum_rank'] = i - bounds[k] + 1
            break

strata = {}
for k in range(4):
    members = [r['repo'] for r in rows[bounds[k]:bounds[k + 1]]]
    strata[f'S{k + 1}'] = {
        'size': len(members),
        'stars_min': min(r['stars'] for r in rows[bounds[k]:bounds[k + 1]]),
        'stars_max': max(r['stars'] for r in rows[bounds[k]:bounds[k + 1]]),
        'members': members,
    }

groups = {}
for g in ('g1', 'g2', 'g3', 'g4'):
    members = sorted(r['repo'] for r in rows if r[g])
    rng = random.Random(11)
    rng.shuffle(members)
    groups[g] = members

# T order: seed 7 within stratum, D2 successes filtered by the driver
torder = {}
for s, info in strata.items():
    members = sorted(info['members'])
    rng = random.Random(7)
    rng.shuffle(members)
    torder[s] = members

(OUT / 'strata.json').write_text(json.dumps({
    'n': n, 'bounds': bounds,
    'cutpoints': [rows[bounds[k] - 1]['stars'] for k in (1, 2, 3)],
    'strata': strata, 't_order': torder,
}, indent=1) + '\n')
(OUT / 'd2_candidates.json').write_text(json.dumps(groups, indent=1) + '\n')

with (OUT / 'eligible.csv').open('w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['repo', 'stars', 'py_files', 'g1', 'g2', 'g3', 'g4',
                'stratum', 'stratum_rank'])
    for r in rows:
        w.writerow([r['repo'], r['stars'], r['py_files'], int(r['g1']),
                    int(r['g2']), int(r['g3']), int(r['g4']),
                    r['stratum'], r['stratum_rank']])

print(json.dumps({
    'n': n,
    'cutpoints': [rows[bounds[k] - 1]['stars'] for k in (1, 2, 3)],
    'strata': {k: {'size': v['size'], 'stars_min': v['stars_min'],
                   'stars_max': v['stars_max']} for k, v in strata.items()},
    'groups': {k: len(v) for k, v in groups.items()},
}, indent=2))
