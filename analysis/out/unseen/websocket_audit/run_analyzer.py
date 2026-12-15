"""Run the frozen v2.1 analyzer once per app copy (read-only on the extractor)."""
from __future__ import annotations
import json, subprocess, time
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
BASE = ROOT / 'analysis/out/unseen/full_deps_reprobe'
OUT = ROOT / 'analysis/out/unseen/websocket_audit/analyzer'
EXT = ROOT / 'analysis/out/extractor_v2/v2_1_extract.py'
RESULTS = OUT / 'analyzer_manifest.json'

recs = {}
for line in (BASE / 'results.jsonl').read_text().splitlines():
    if line.strip():
        r = json.loads(line)
        recs[r['repo']] = r

manifest = []
for repo, r in sorted(recs.items()):
    repo_dir = Path(r['work_dir']) / 'repo'
    out = OUT / f'{repo}.json'
    t0 = time.time()
    p = subprocess.run(['python3', str(EXT), '--root', str(repo_dir), '--out', str(out)],
                       capture_output=True, text=True, timeout=600)
    manifest.append({
        'repo': repo, 'returncode': p.returncode,
        'seconds': round(time.time() - t0, 2),
        'stdout': p.stdout.strip()[-500:], 'stderr': p.stderr.strip()[-1000:],
        'out': str(out), 'exists': out.is_file(),
        'routes': (len(json.loads(out.read_text()).get('routes', [])) if out.is_file() else 0),
    })
    print(repo, p.returncode, manifest[-1]['routes'], flush=True)
RESULTS.write_text(json.dumps(manifest, indent=1) + '\n')
