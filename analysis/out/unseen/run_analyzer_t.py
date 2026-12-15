"""One allowed frozen v2.1 run on the T successes (and the D2 successes)."""
import json
import subprocess
import time
from pathlib import Path

ROOT = Path('.').resolve()
R = ROOT / 'analysis/out/extractor_v2'
U = ROOT / 'analysis/out/unseen'
SRC = ROOT / 'study_repos/corpus'
OUT = U / 'analyzer_v21'
CELLS = ['D2_g1', 'D2_g2', 'D2_g3', 'D2_g4', 'T_B0', 'T_B1_9', 'T_B10']
PY = 'python3'


def main():
    manifest = []
    for cell in CELLS:
        prog = U / 'results' / cell / 'progress.json'
        if not prog.is_file():
            continue
        successes = json.loads(prog.read_text()).get('successes', [])
        dest = OUT / cell
        dest.mkdir(parents=True, exist_ok=True)
        for repo in successes:
            out = dest / f'{repo}.json'
            if out.exists():
                manifest.append({'cell': cell, 'repo': repo, 'status': 'EXISTS',
                                 'seconds': 0, 'out': str(out)})
                continue
            t = time.time()
            p = subprocess.run([PY, str(R / 'v2_1_extract.py'), '--root',
                                str(SRC / repo), '--out', str(out)],
                               capture_output=True, text=True, timeout=600)
            manifest.append({'cell': cell, 'repo': repo,
                             'status': 'ok' if p.returncode == 0 else 'error',
                             'returncode': p.returncode,
                             'seconds': round(time.time() - t, 2),
                             'stdout': p.stdout.strip()[:200],
                             'stderr': p.stderr.strip()[-300:],
                             'out': str(out)})
            print(cell, repo, p.returncode, round(time.time() - t, 1), flush=True)
    (OUT / 'analyzer_manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    print('done', len(manifest))


if __name__ == '__main__':
    main()
