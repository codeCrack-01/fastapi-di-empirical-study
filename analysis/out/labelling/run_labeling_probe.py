from __future__ import annotations
import json, os, subprocess, time
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
EXIST = ROOT / 'analysis/out/unseen/full_deps_reprobe/results.jsonl'
OUT = ROOT / 'analysis/out/labelling'
PROBE = OUT / 'probe_labeling.py'
PROBE_OUT = OUT / 'probe'
RESULTS = OUT / 'probe_results.jsonl'

recs = {}
for line in EXIST.read_text().splitlines():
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
        print('skip', repo, flush=True); continue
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
    secs = round(time.time() - t0, 1)
    data = {}
    if out.is_file():
        try: data = json.loads(out.read_text())
        except Exception: pass
    routes = data.get('routes') or []
    handler_errors = [
        {'path': x['path'], 'methods': x['methods'], 'endpoint': x.get('endpoint')}
        for x in routes if (x.get('endpoint') or {}).get('status') != 'ok'
    ]
    rec = {
        'repo': repo, 'cell': r.get('cell'), 'entry': data.get('entry'),
        'selection': data.get('selection'), 'selection_source': data.get('selection_source'),
        'probe_rc': p.returncode, 'probe_seconds': secs,
        'route_count': len(routes),
        'http_routes': sum(1 for x in routes if x.get('kind') == 'http'),
        'websocket_routes': sum(1 for x in routes if x.get('kind') == 'websocket'),
        'provider_pairs': sum(len(x.get('providers') or []) for x in routes),
        'http_pairs': sum(len(x.get('providers') or []) for x in routes if x.get('kind') == 'http'),
        'websocket_pairs': sum(len(x.get('providers') or []) for x in routes if x.get('kind') == 'websocket'),
        'provider_details': len(data.get('provider_details') or {}),
        'handler_errors': handler_errors,
        'work_dir': str(work), 'targets': r.get('targets') or [],
    }
    with RESULTS.open('a') as fh:
        fh.write(json.dumps(rec) + '\n')
    print(json.dumps({k: rec[k] for k in ['repo','route_count','provider_pairs','provider_details']} | {'handler_errors': len(handler_errors)}), flush=True)
