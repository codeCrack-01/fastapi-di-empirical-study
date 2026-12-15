from __future__ import annotations
import json, os, subprocess, time
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
EXIST = ROOT / 'analysis/out/unseen/full_deps_reprobe/results.jsonl'
OUT = ROOT / 'analysis/out/labelling/instances'
PROBE = ROOT / 'analysis/out/labelling/probe_instances.py'
PROBE_OUT = OUT / 'probe'
RESULTS = OUT / 'probe_results.jsonl'

recs = {}
for line in EXIST.read_text().splitlines():
    if line.strip():
        r = json.loads(line)
        recs[r['repo']] = r

for repo, r in sorted(recs.items()):
    work = Path(r['work_dir'])
    repo_dir = work / 'repo'
    vpy = str(work / 'venv/bin/python')
    env = {k: v for k, v in os.environ.items() if not k.startswith('VIRTUAL_ENV')}
    env.update(r.get('env') or {})
    env['PYTHONUNBUFFERED'] = '1'
    out = PROBE_OUT / f'{repo}.json'
    log = PROBE_OUT / f'{repo}.log'
    t0 = time.time()
    with open(log, 'w') as fh:
        p = subprocess.run([vpy, str(PROBE), json.dumps(r.get('targets') or []), str(out)],
                           cwd=str(repo_dir), env=env, stdout=fh,
                           stderr=subprocess.STDOUT, timeout=240)
    data = json.loads(out.read_text()) if out.is_file() else {}
    routes = data.get('routes') or []
    rec = {'repo': repo, 'cell': r.get('cell'), 'entry': data.get('entry'),
           'probe_rc': p.returncode, 'route_count': len(routes),
           'provider_objects': len(data.get('provider_details') or {}),
           'seconds': round(time.time()-t0, 1), 'work_dir': str(work),
           'targets': r.get('targets') or []}
    with RESULTS.open('a') as fh:
        fh.write(json.dumps(rec) + '\n')
    print(json.dumps(rec), flush=True)
