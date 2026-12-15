"""Freeze the batch T order after D2 picks are known."""
import hashlib
import json
from pathlib import Path

BASE = Path('analysis/out/unseen')
strata = json.loads((BASE / 'strata.json').read_text())['t_order']
d2 = []
for cell in ('D2_g1', 'D2_g2', 'D2_g3', 'D2_g4'):
    p = BASE / 'results' / cell / 'progress.json'
    if p.is_file():
        d2 += json.loads(p.read_text()).get('successes', [])
picked = set(d2)
order = {s: [r for r in rows if r not in picked] for s, rows in strata.items()}
(BASE / 'batch_T_order.json').write_text(json.dumps(order, indent=1) + '\n')
h = hashlib.sha256((BASE / 'batch_T_order.json').read_bytes()).hexdigest()
(BASE / 'batch_T.order.sha256').write_text(h + '\n')
print('D2 picks', len(picked), 'T order sizes',
      {s: len(v) for s, v in order.items()}, 'sha256', h)
