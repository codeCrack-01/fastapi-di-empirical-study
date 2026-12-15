"""Memory-safe sequential restoration for non-T non-usable attempts."""
import csv, json, os, re, shutil, subprocess, time
from pathlib import Path

ROOT = Path('.').resolve()
SRC = ROOT / 'study_repos/corpus'
APPS = Path('/home/zain_khan/Documents/fastapi/unseen/apps')
WORK = Path('/home/zain_khan/Documents/fastapi/restoration')
OUT = ROOT / 'analysis/out/runnability'
PROBE = ROOT / 'analysis/out/unseen/probe.py'
PY = {'3.10': '/usr/bin/python3.10', '3.11': '/usr/bin/python3.11',
      '3.12': '/home/zain_khan/.local/bin/python3.12', '3.13': '/home/zain_khan/.local/bin/python3.13',
      '3.15': '/usr/bin/python3.15'}
SKIP = {'venv', '.venv', 'node_modules', 'site-packages', 'build', 'dist'}
INSTALL_LIMIT = 1200
PROBE_LIMIT = 120


def parse_spec(s):
    s = (s or '').strip().strip('"\'')
    lo, hi = (0, 0), (99, 0)
    for part in re.split(',', s):
        m = re.match(r'(>=|<=|==|~=|>|<)\s*(\d+)(?:\.(\d+))?(?:\.(\d+))?', part.strip())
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
            lo, hi = max(lo, v), min(hi, v)
        elif op == '~=':
            lo = max(lo, v)
            hi = min(hi, (v[0] + 1, 0) if c is None else (v[0], v[1] + 1))
    return lo, hi


def constraint(repo):
    root = SRC / repo
    p = root / 'pyproject.toml'
    if p.is_file():
        try:
            import tomllib
            spec = tomllib.loads(p.read_text(encoding='utf-8-sig', errors='replace')).get('project', {}).get('requires-python')
            if spec:
                return spec
        except Exception:
            pass
    for name, pat in [('.python-version', r'(\d+\.\d+)'), ('runtime.txt', r'python-(\d+\.\d+)')]:
        p = root / name
        if p.is_file():
            m = re.search(pat, p.read_text(errors='replace'))
            if m:
                return m.group(1)
    for p in root.glob('Dockerfile*'):
        m = re.search(r'FROM\s+python:(\d+\.\d+)', p.read_text(errors='replace'), re.I)
        if m:
            return m.group(1)
    best = None
    for p in (root / '.github' / 'workflows').glob('*.y*ml'):
        for m in re.finditer(r'python-version:\s*(?:\[([^\]]+)\]|([^\s#]+))', p.read_text(errors='replace')):
            for x in re.split(r'[,\s]+', m.group(1) or m.group(2)):
                mm = re.match(r'(\d+\.\d+)', x.strip().strip('"\''))
                if mm:
                    v = tuple(int(y) for y in mm.group(1).split('.'))
                    best = v if best is None or v < best else best
    return f'{best[0]}.{best[1]}' if best else ''


def pick_python(spec):
    if not spec:
        return '3.11', 'no constraint'
    if '.' in spec and not any(c in spec for c in '<>=~'):
        lo = hi = tuple(int(x) for x in spec.split('.')[:2])
    else:
        lo, hi = parse_spec(spec)
    ok = [v for v in sorted(PY, key=lambda x: tuple(map(int, x.split('.'))))
          if lo <= tuple(map(int, v.split('.'))) <= hi and Path(PY[v]).exists()]
    return (ok[0] if ok else '3.11'), spec


def run(cmd, cwd, env, log, timeout):
    t = time.time()
    with open(log, 'w') as fh:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=fh, stderr=subprocess.STDOUT,
                             start_new_session=True)
        try:
            rc = p.wait(timeout=timeout)
            return rc == 0, round(time.time() - t, 1), ''
        except subprocess.TimeoutExpired:
            import os, signal
            try: os.killpg(os.getpgid(p.pid), signal.SIGKILL)
            except Exception: pass
            fh.write(f'\nTIMEOUT after {timeout}s\n')
            return False, round(time.time() - t, 1), 'timeout'


def mem_ok():
    try:
        m = dict(l.split(':')[1].strip() for l in open('/proc/meminfo') if l.startswith(('MemAvailable', 'MemTotal')))
        return int(m['MemAvailable'].split()[0]) > 2_000_000
    except Exception:
        return True


def copy_repo(repo, dest):
    src = (APPS / repo / 'repo') if (APPS / repo / 'repo').is_dir() else (SRC / repo)
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(['rsync', '-a', '--exclude', '.git', '--exclude', '.venv',
                        '--exclude', 'venv', '--exclude', 'node_modules',
                        str(src) + '/', str(dest) + '/'], capture_output=True, text=True)
    if r.returncode != 0:
        shutil.copytree(src, dest, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('.git', '.venv', 'venv', 'node_modules'))


def attempt(repo, cell):
    work = WORK / f'{cell}_{repo}'
    if work.exists():
        shutil.rmtree(work, ignore_errors=True)
    copy_repo(repo, work / 'repo')
    pyver, spec = pick_python(constraint(repo))
    venv = work / 'venv'
    subprocess.run([PY[pyver], '-m', 'venv', str(venv)], capture_output=True)
    vpy = str(venv / 'bin/python')
    env = {k: v for k, v in os.environ.items() if not k.startswith('VIRTUAL_ENV')}
    env.update({'PIP_CACHE_DIR': '/home/zain_khan/Documents/fastapi/task1_v2_work/pip-cache',
                'PIP_DISABLE_PIP_VERSION_CHECK': '1', 'PIP_NO_INPUT': '1'})
    repo_dir = work / 'repo'
    cmd = [vpy, '-m', 'pip', 'install']
    cmd += (['-r', 'requirements.txt'] if (repo_dir / 'requirements.txt').is_file() else ['.'])
    ok, secs, why = run(cmd, repo_dir, env, work / 'install.log', INSTALL_LIMIT)
    recovery = 0
    if ok:
        p = subprocess.run([vpy, str(PROBE), str(work / 'probe.json')], cwd=repo_dir,
                           env=env, timeout=PROBE_LIMIT, capture_output=True)
        data = json.loads((work / 'probe.json').read_text()) if (work / 'probe.json').is_file() else {}
        success = bool(data.get('entry') and data.get('routes'))
        if success:
            recovery = 1
    else:
        text = (work / 'install.log').read_text(errors='replace')
        if why == 'timeout':
            ok2, secs2, _ = run(cmd, repo_dir, env, work / 'install_retry.log', 3600)
            if ok2:
                p = subprocess.run([vpy, str(PROBE), str(work / 'probe.json')], cwd=repo_dir,
                                   env=env, timeout=PROBE_LIMIT, capture_output=True)
                data = json.loads((work / 'probe.json').read_text()) if (work / 'probe.json').is_file() else {}
                if data.get('entry') and data.get('routes'):
                    recovery = 3
        elif 'Failed building wheel' in text or 'Failed to build' in text or 'fatal error:' in text:
            headers = all(Path(p).exists() for p in ['/usr/include/libpq-fe.h', '/usr/include/openssl/ssl.h'])
            if headers:
                ok2, secs2, _ = run(cmd, repo_dir, env, work / 'install_r2.log', INSTALL_LIMIT)
                if ok2:
                    p = subprocess.run([vpy, str(PROBE), str(work / 'probe.json')], cwd=repo_dir,
                                       env=env, timeout=PROBE_LIMIT, capture_output=True)
                    data = json.loads((work / 'probe.json').read_text()) if (work / 'probe.json').is_file() else {}
                    if data.get('entry') and data.get('routes'):
                        recovery = 2
    shutil.rmtree(work, ignore_errors=True)
    return {'repo': repo, 'cell': cell, 'python': pyver, 'spec': spec,
            'install_ok': ok, 'seconds': secs, 'recovery': recovery}


def main():
    rows = [r for r in csv.DictReader(open(OUT / 'attempts.csv'))
            if r['stage'] != 'usable' and not r['cell'].startswith('T_')]
    done = set()
    if (OUT / 'restoration_results.jsonl').is_file():
        for line in (OUT / 'restoration_results.jsonl').read_text().splitlines():
            try:
                x = json.loads(line); done.add((x.get('repo'), x.get('cell')))
            except Exception:
                pass
    results = []
    for i, r in enumerate(rows, 1):
        if (r['repo'], r['cell']) in done:
            continue
        while not mem_ok():
            time.sleep(30)
        rec = attempt(r['repo'], r['cell'])
        results.append(rec)
        with (OUT / 'restoration_results.jsonl').open('a') as fh:
            fh.write(json.dumps(rec) + '\n')
        print(i, len(rows), r['repo'], rec['python'], rec['recovery'], flush=True)


if __name__ == '__main__':
    main()
