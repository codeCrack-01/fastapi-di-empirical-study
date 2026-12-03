import argparse
import csv
from pathlib import Path
from collections import Counter

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
ASSIGN = ROOT / 'analysis' / 'syncasync' / 'variants_c1c4' / 'c1c4_assignments.csv'
OUT = ROOT / 'analysis' / 'syncasync' / 'variants_c1c4'

def main():
    ap = argparse.ArgumentParser()
    args = ap.parse_args()
    rows = []
    with open(ASSIGN) as f:
        for r in csv.DictReader(f):
            rows.append(r)
    c = Counter(r['arm'] for r in rows)
    for k in ['c0_none', 'c1_depends', 'c2_security', 'c3_annotated', 'c4_yield']:
        print(f'{k:12} {c.get(k,0):6}')
    print(f'{"total":12} {len(rows):6}')

if __name__ == '__main__':
    main()
