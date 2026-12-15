"""Drive one batch cell: attempt candidates in order until quota or 100 tries."""
import json
import subprocess
import sys
import time
from pathlib import Path

OUT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi/analysis/out/unseen')
ATTEMPT = OUT / 'attempt.py'
RESULTS = OUT / 'results'
MAX_ATTEMPTS = 100


def main():
    cell = sys.argv[1]
    order_file = Path(sys.argv[2])
    key = sys.argv[3]
    quota = int(sys.argv[4])
    exclude_file = sys.argv[5] if len(sys.argv) > 5 else ''
    candidates = json.loads(order_file.read_text())[key]
    exclude = set()
    if exclude_file and Path(exclude_file).is_file():
        exclude = set(json.loads(Path(exclude_file).read_text()))

    rdir = RESULTS / cell
    rdir.mkdir(parents=True, exist_ok=True)
    progress = rdir / 'progress.json'
    done = []
    if progress.is_file():
        p = json.loads(progress.read_text())
        done = p.get('attempted', [])
    attempted = list(done)
    successes = []
    for repo in candidates:
        if repo in exclude:
            continue
        if repo in attempted:
            res = rdir / f'{repo}.json'
            if res.is_file() and json.loads(res.read_text()).get('success'):
                successes.append(repo)
            if len(successes) >= quota or len(attempted) >= MAX_ATTEMPTS:
                break
            continue
        if len(successes) >= quota or len(attempted) >= MAX_ATTEMPTS:
            break
        attempted.append(repo)
        t0 = time.time()
        try:
            subprocess.run([sys.executable, str(ATTEMPT), repo, cell],
                           timeout=2400, check=False)
        except subprocess.TimeoutExpired:
            (rdir / f'{repo}.json').write_text(json.dumps({
                'cell': cell, 'repo': repo, 'success': False,
                'failure_category': 'other',
                'failure_detail': 'attempt process timeout'}, indent=1))
        res = rdir / f'{repo}.json'
        rec = json.loads(res.read_text()) if res.is_file() else {}
        if rec.get('success'):
            successes.append(repo)
        progress.write_text(json.dumps({
            'cell': cell, 'attempted': attempted, 'successes': successes,
            'quota': quota, 'attempts': len(attempted),
            'last_seconds': round(time.time() - t0, 1)}, indent=1))
        print(cell, len(attempted), rec.get('success'), repo,
              rec.get('failure_category'), flush=True)
        if len(successes) >= quota or len(attempted) >= MAX_ATTEMPTS:
            break
    print(json.dumps({'cell': cell, 'attempts': len(attempted),
                      'successes': successes}, indent=1))


if __name__ == '__main__':
    main()
