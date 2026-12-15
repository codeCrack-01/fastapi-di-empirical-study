"""Freeze the amended batch T order: three fixed star bands, seed 7."""
import hashlib
import json
import random
from pathlib import Path

BASE = Path('analysis/out/unseen')
rows = [r for r in json.loads((BASE / 'scan.json').read_text())['rows']
        if r['eligible'] and r['pool']]
d2 = []
for cell in ('D2_g1', 'D2_g2', 'D2_g3', 'D2_g4'):
    p = BASE / 'results' / cell / 'progress.json'
    if p.is_file():
        d2 += json.loads(p.read_text()).get('successes', [])
picked = set(d2)

bands = {
    'B0': [r['repo'] for r in rows if r['stars'] == 0],
    'B1_9': [r['repo'] for r in rows if 1 <= r['stars'] <= 9],
    'B10': [r['repo'] for r in rows if r['stars'] >= 10],
}
order = {}
for name, members in bands.items():
    members = sorted(r for r in members if r not in picked)
    rng = random.Random(7)
    rng.shuffle(members)
    order[name] = members

(BASE / 'batch_T_order.json').write_text(json.dumps(order, indent=1) + '\n')
h = hashlib.sha256((BASE / 'batch_T_order.json').read_bytes()).hexdigest()
(BASE / 'batch_T.order.sha256').write_text(h + '\n')
print(json.dumps({'bands': {k: len(v) for k, v in bands.items()},
                  'after_d2_exclusion': {k: len(v) for k, v in order.items()},
                  'd2_picks': len(picked), 'sha256': h}, indent=2))
