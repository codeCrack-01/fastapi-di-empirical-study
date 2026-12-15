import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
REPORTS_V4 = ROOT / 'corpus' / 'reports_v0.4'
MANIFEST = ROOT / 'corpus' / 'manifest.json'
OUT = ROOT / 'analysis' / 'syncasync' / 'variants_c1c4'
OUT.mkdir(parents=True, exist_ok=True)

CORE_CONSTRUCTS = ('depends_total', 'security_total', 'annotated_depends_total', 'yield_dep_total')

def classify_c1c4(report: dict) -> str:
    agg = report.get('aggregate') or {}
    depends = int(agg.get('depends_total') or 0)
    security = int(agg.get('security_total') or 0)
    annotated = int(agg.get('annotated_depends_total') or 0)
    yield_cnt = int(agg.get('yield_dep_total') or 0)
    # prioritize by specific patterns; but need to be careful
    # C3: annotated with depends - but aggregate gives total
    if annotated > 0 and depends >= 0:  # presence of annotated
        # if only annotated and no plain depends? possible; still C3
        pass
    # simple rule: count by which dominate? or assign based on presence
    # C4 yield
    if yield_cnt > 0 and depends == 0 and security == 0 and annotated == 0:
        return 'c4_yield'
    if annotated > 0 and depends == 0 and security == 0 and yield_cnt == 0:
        return 'c3_annotated'
    if security > 0 and depends == 0 and annotated == 0 and yield_cnt == 0:
        return 'c2_security'
    if depends > 0 and security == 0 and annotated == 0 and yield_cnt == 0:
        return 'c1_depends'
    # mixed cases - classify by primary? or skip
    # prefer most specific
    if annotated > 0:
        return 'c3_annotated'
    if yield_cnt > 0:
        return 'c4_yield'
    if security > 0:
        return 'c2_security'
    if depends > 0:
        return 'c1_depends'
    return 'c0_none'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='c1c4_assignments.csv')
    args = ap.parse_args()

    m = json.load(open(MANIFEST))
    # build repo name map
    rows = []
    for p in sorted(REPORTS_V4.glob('*.json')):
        try:
            d = json.load(open(p))
        except Exception:
            continue
        repo_name = p.stem
        agg = d.get('aggregate') or {}
        arm = classify_c1c4(d)
        rows.append({
            'repo': repo_name,
            'arm': arm,
            'depends_total': int(agg.get('depends_total') or 0),
            'security_total': int(agg.get('security_total') or 0),
            'annotated_depends_total': int(agg.get('annotated_depends_total') or 0),
            'yield_dep_total': int(agg.get('yield_dep_total') or 0),
            'fastapi_app_count': int(agg.get('fastapi_app_count') or 0),
        })
    outp = OUT / args.out
    with open(outp, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys() if rows else ['repo', 'arm'])
        w.writeheader()
        w.writerows(rows)
    # summary
    from collections import Counter
    c = Counter(r['arm'] for r in rows)
    for k in sorted(c):
        print(f'{k}: {c[k]}')
    print(f'total: {len(rows)}')


if __name__ == '__main__':
    main()
