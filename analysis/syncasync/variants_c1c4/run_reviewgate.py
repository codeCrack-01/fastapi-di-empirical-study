import json
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
REPORTS = ROOT / 'corpus' / 'reports_v0.4'
GROUPS = [
    'c0_none', 'c1_pure', 'c2_pure', 'dy', 'ad', 'ady', 'other'
]

def load_group(name):
    p = Path(f'{name}_repos.txt')
    if not p.exists():
        return []
    return [line.strip() for line in p.read_text().splitlines() if line.strip()]

def verdict_label(report):
    # quick local S1-S4 using same logic as verdict.classify but with dicts
    try:
        from verdict import classify, RepoAggregate, FileReport
        from models import FileReport as FR
        files = [FR(**fd) for fd in report.get('file_details', [])]
        v = classify(RepoAggregate(**report.get('aggregate', {})), files)
        return v.label
    except Exception:
        # fallback simple
        agg = report.get('aggregate', {})
        d = agg.get('depends_total', 0) or 0
        s = agg.get('security_total', 0) or 0
        a = agg.get('annotated_depends_total', 0) or 0
        if d or s or a:
            return 'S2'
        return 'S1'
