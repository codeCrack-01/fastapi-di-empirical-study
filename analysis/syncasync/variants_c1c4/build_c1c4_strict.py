import csv
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
REPORTS_V4 = ROOT / 'corpus' / 'reports_v0.4'
OUT = ROOT / 'analysis' / 'syncasync' / 'variants_c1c4'

def classify_strict(report: dict) -> str:
    agg = report.get('aggregate') or {}
    d = int(agg.get('depends_total') or 0)
    s = int(agg.get('security_total') or 0)
    a = int(agg.get('annotated_depends_total') or 0)
    y = int(agg.get('yield_dep_total') or 0)
    # pure only
    if d>0 and s==0 and a==0 and y==0: return 'c1_depends_pure'
    if s>0 and d==0 and a==0 and y==0: return 'c2_security_pure'
    if a>0 and d==0 and s==0 and y==0: return 'c3_annotated_pure'
    if y>0 and d==0 and s==0 and a==0: return 'c4_yield_pure'
    # mixed
    if d==0 and s==0 and a==0 and y==0: return 'c0_none'
    return 'mixed'
