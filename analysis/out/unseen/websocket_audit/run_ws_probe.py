"""Run probe_selected_ws.py in each already-installed app environment."""
from __future__ import annotations
import json, os, subprocess, time
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
BASE = ROOT / 'analysis/out/unseen/full_deps_reprobe'
OUT = ROOT / 'analysis/out/unseen/websocket_audit'
PROBE = ROOT / 'analysis/out/unseen/probe_selected_ws.py'
RESULTS = OUT / 'probe_results.jsonl'

# latest record per repo
recs = {}
for line in (BASE / 'results.jsonl').read_text().splitlines():
    if line.strip():
        r = json.loads(line)
        recs[r['repo']] = r

done = set()
if RESULTS.is_file():
    for line in RESULTS.read_text().splitlines():
        if line.strip():
            done.add(json.loads(line)['repo'])

for repo, r in sorted(recs.items()):
    if repo in done:
        print('skip', repo, flush=True)
        continue
    work = Path(r['work_dir'])
    repo_dir = work / 'repo'
    vpy = str(work / 'venv/bin/python')
    env = {k: v for k, v in os.environ.items() if not k.startswith('VIRTUAL_ENV')}
    env.update(r.get('env') or {})
    env['PYTHONUNBUFFERED'] = '1'
    out = OUT / 'probe' / f'{repo}.json'
    log = OUT / 'probe' / f'{repo}.log'
    t0 = time.time()
    with open(log, 'w') as fh:
        p = subprocess.run([vpy, str(PROBE), json.dumps(r.get('targets') or []), str(out)],
                           cwd=str(repo_dir), env=env, stdout=fh,
                           stderr=subprocess.STDOUT, timeout=240)
    secs = round(time.time() - t0, 1)
    data = {}
    if out.is_file():
        try: data = json.loads(out.read_text())
        except Exception: pass
    routes = data.get('routes') or []
    http = [x for x in routes if x.get('kind') == 'http']
    ws = [x for x in routes if x.get('kind') == 'websocket']
    rec = {
        'repo': repo, 'cell': r.get('cell'), 'entry': data.get('entry'),
        'selection': data.get('selection'), 'selection_source': data.get('selection_source'),
        'probe_rc': p.returncode, 'probe_seconds': secs,
        'route_count': len(routes), 'http_routes': len(http), 'websocket_routes': len(ws),
        'provider_pairs': sum(len(x.get('providers') or []) for x in routes),
        'http_pairs': sum(len(x.get('providers') or []) for x in http),
        'websocket_pairs': sum(len(x.get('providers') or []) for x in ws),
        'saved': bool(routes), 'work_dir': str(work),
        'targets': r.get('targets') or [],
    }
    with RESULTS.open('a') as fh:
        fh.write(json.dumps(rec) + '\n')
    print(json.dumps(rec), flush=True)
