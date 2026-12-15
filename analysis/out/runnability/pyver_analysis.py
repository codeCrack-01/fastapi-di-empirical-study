"""Python-version constraint analysis for the non-usable attempts."""
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path('.').resolve()
SRC = ROOT / 'study_repos/corpus'
OUT = ROOT / 'analysis/out/runnability'
CANDS = [(3, 10), (3, 11), (3, 12), (3, 13), (3, 15)]


def parse_spec(s):
    s = s.strip().strip('"\'')
    if not s:
        return None
    lo = (0, 0)
    hi = (99, 0)
    for part in re.split(r',', s):
        p = part.strip()
        m = re.match(r'(>=|<=|==|~=|>|<)\s*(\d+)(?:\.(\d+))?(?:\.(\d+))?', p)
        if not m:
            continue
        op, a, b, c = m.group(1), int(m.group(2)), m.group(3), m.group(4)
        v = (a, int(b) if b else 0)
        if op == '>=':
            lo = max(lo, v)
        elif op == '>':
            lo = max(lo, (v[0], v[1] + 1))
        elif op == '<=':
            hi = min(hi, v)
        elif op == '<':
            hi = min(hi, v)
        elif op == '==':
            if b and c is None and p.endswith('.*'):
                lo = max(lo, v)
                hi = min(hi, (v[0], v[1] + 1))
            else:
                lo = max(lo, v)
                hi = min(hi, v)
        elif op == '~=':
            lo = max(lo, v)
            if c is None:
                hi = min(hi, (v[0] + 1, 0))
            else:
                hi = min(hi, (v[0], v[1] + 1))
    return lo, hi


def constraint(repo):
    root = SRC / repo
    p = root / 'pyproject.toml'
    if p.is_file():
        try:
            import tomllib
            d = tomllib.loads(p.read_text(encoding='utf-8-sig', errors='replace'))
            spec = d.get('project', {}).get('requires-python')
            if spec:
                return 'pyproject', spec
        except Exception:
            pass
    p = root / '.python-version'
    if p.is_file():
        v = p.read_text(errors='replace').strip().splitlines()
        if v:
            return '.python-version', v[0].strip()
    p = root / 'runtime.txt'
    if p.is_file():
        v = p.read_text(errors='replace').strip()
        m = re.search(r'python-(\d+\.\d+(?:\.\d+)?)', v)
        if m:
            return 'runtime.txt', m.group(1)
    for p in root.glob('Dockerfile*'):
        m = re.search(r'FROM\s+python:(\d+\.\d+)', p.read_text(errors='replace'), re.I)
        if m:
            return 'Dockerfile', m.group(1)
    best = None
    for p in (root / '.github' / 'workflows').glob('*.y*ml'):
        t = p.read_text(errors='replace')
        for m in re.finditer(r'python-version:\s*(?:\[([^\]]+)\]|([^\s#]+))', t):
            vals = m.group(1) or m.group(2)
            for x in re.split(r'[,\s]+', vals):
                x = x.strip().strip('"\'')
                mm = re.match(r'(\d+\.\d+)', x)
                if mm:
                    v = tuple(int(y) for y in mm.group(1).split('.'))
                    if best is None or v < best:
                        best = v
        if best:
            return 'ci', f'{best[0]}.{best[1]}'
    return None, None


def main():
    rows = [r for r in csv.DictReader(open(OUT / 'attempts.csv'))
            if r['stage'] != 'usable']
    out = []
    for r in rows:
        src, spec = constraint(r['repo'])
        parsed = parse_spec(spec) if spec else None
        if spec and '.' in spec and not any(ch in spec for ch in '<>=~'):
            parts = spec.split('.')
            if len(parts) == 2:
                parsed = ((int(parts[0]), int(parts[1])), (int(parts[0]), int(parts[1])))
        sat = []
        for v in CANDS:
            if parsed is None:
                sat.append(True)
            else:
                sat.append(parsed[0] <= v <= parsed[1])
        out.append({'repo': r['repo'], 'source': r['source'], 'stage': r['stage'],
                    'spec_source': src, 'spec': spec,
                    'satisfied': {f'{a}.{b}': s for (a, b), s in zip(CANDS, sat)}})
    counts = {f'{a}.{b}': sum(1 for x in out if x['satisfied'][f'{a}.{b}'])
              for a, b in CANDS}
    declared = [x for x in out if x['spec']]
    spec_dist = Counter(x['spec'] for x in declared)
    (OUT / 'pyver_analysis.json').write_text(json.dumps({
        'nonusable': len(out), 'declared': len(declared),
        'satisfied_counts': counts, 'specs': dict(spec_dist),
        'rows': out}, indent=1) + '\n')
    print(json.dumps({'nonusable': len(out), 'declared': len(declared),
                      'satisfied_counts': counts,
                      'top_specs': spec_dist.most_common(10)}, indent=2))


if __name__ == '__main__':
    main()
