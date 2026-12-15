"""One app attempt: isolated venv, install, import probe, categorised result."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

BASE = Path('/home/zain_khan/Documents/fastapi/unseen')
APPS = BASE / 'apps'
LOGS = BASE / 'logs'
SRC = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi/study_repos/corpus')
PROBE = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi/analysis/out/unseen/probe.py')
OUT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi/analysis/out/unseen/results')
PY = '/usr/bin/python3.11'
PIP_CACHE = '/home/zain_khan/Documents/fastapi/task1_v2_work/pip-cache'
INSTALL_TIMEOUT = int(os.environ.get('UNSEEN_INSTALL_TIMEOUT', '1800'))
IMPORT_TIMEOUT = 120

STUB = {
    'APP_ENV': 'test', 'ENVIRONMENT': 'test', 'ENV': 'test', 'DEBUG': 'false',
    'SECRET_KEY': 'stub-secret-key', 'JWT_SECRET': 'stub-secret-key',
    'JWT_SECRET_KEY': 'stub-secret-key',
    'DATABASE_URL': 'sqlite:///./stub.db', 'DATABASE_URI': 'sqlite:///./stub.db',
    'REDIS_URL': 'redis://localhost:6379/0',
    'OPENAI_API_KEY': 'stub-openai-key',
    'ANTHROPIC_API_KEY': 'stub-anthropic-key',
    'GOOGLE_API_KEY': 'stub-google-key', 'API_KEY': 'stub-api-key',
    'AWS_ACCESS_KEY_ID': 'stub', 'AWS_SECRET_ACCESS_KEY': 'stub',
    'AWS_DEFAULT_REGION': 'us-east-1',
    'AZURE_OPENAI_API_KEY': 'stub', 'AZURE_OPENAI_ENDPOINT': 'http://localhost:1',
    'SMTP_HOST': 'localhost', 'SMTP_PORT': '1025',
}

RULES = [
    ('missing environment variable or secret', [
        r'environment variable', r'env var', r"KeyError: '.*(KEY|SECRET|TOKEN)",
        r'ImproperlyConfigured', r'field required']),
    ('needs a database or external service', [
        r'OperationalError', r'could not connect', r'Connection refused',
        r'Name or service not known', r'psycopg', r'asyncpg', r'redis',
        r'kafka', r'mongo', r'elasticsearch', r'timeout']),
    ('missing system package', [
        r'fatal error: .*\.h: No such file', r'pg_config executable not found',
        r'lib.*\.so.*not found', r"command '.*gcc.*' failed"]),
    ('private or unavailable dependency', [
        r'Could not find a version', r'No matching distribution', r'\b404\b',
        r'\b403\b', r'\b401\b', r'Repository not found',
        r'could not read Username', r'does not appear to be a Python project']),
    ('Python version problem', [
        r'requires-python', r'Requires-Python', r'SyntaxError',
        r'only supported on Python', r"No module named 'distutils'"]),
]


def base_env(stub):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith('VIRTUAL_ENV')}
    env.update({'PIP_CACHE_DIR': PIP_CACHE, 'PIP_DISABLE_PIP_VERSION_CHECK': '1',
                'PIP_NO_INPUT': '1', 'PYTHONDONTWRITEBYTECODE': '1'})
    if stub:
        env.update(STUB)
    return env


def categorise(text):
    if re.search(r'TIMEOUT after', text):
        return 'other'
    for name, pats in RULES:
        for p in pats:
            if re.search(p, text, re.I):
                return name
    return 'other'


def copy_repo(repo, dest):
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    src = SRC / repo
    cmd = ['rsync', '-a', '--exclude', '.git', '--exclude', '.venv',
           '--exclude', 'venv', '--exclude', 'node_modules',
           '--exclude', '__pycache__', str(src) + '/', str(dest) + '/']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        shutil.copytree(src, dest, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('.git', '.venv', 'venv',
                                                      'node_modules', '__pycache__'))


def install_cmd(repo_dir):
    if (repo_dir / 'requirements.txt').is_file():
        return ['-r', 'requirements.txt']
    return ['.']


def has_fastapi(venv_py):
    r = subprocess.run([venv_py, '-c', 'import fastapi'], capture_output=True,
                       text=True, timeout=60)
    return r.returncode == 0


def ensure_fastapi(venv_py, repo_dir, env, log, rec, suffix):
    if has_fastapi(venv_py):
        return True
    ok, secs = run([venv_py, '-m', 'pip', 'install', 'fastapi'], repo_dir, env,
                   log, 600)
    rec[f'fastapi_install_{suffix}'] = {'ok': ok, 'seconds': secs}
    return ok and has_fastapi(venv_py)


def run(cmd, cwd, env, log, timeout):
    t = time.time()
    with open(log, 'w') as fh:
        fh.write('$ ' + ' '.join(cmd) + '\n')
        fh.flush()
        try:
            p = subprocess.run(cmd, cwd=cwd, env=env, stdout=fh,
                               stderr=subprocess.STDOUT, timeout=timeout)
            ok = p.returncode == 0
        except subprocess.TimeoutExpired:
            fh.write(f'\nTIMEOUT after {timeout}s\n')
            ok = False
    return ok, round(time.time() - t, 1)


def probe(app_dir, venv_py, env, tag):
    out = app_dir / f'probe_{tag}.json'
    ok, secs = run([venv_py, str(PROBE), str(out)], app_dir / 'repo', env,
                   app_dir / f'import_{tag}.log', IMPORT_TIMEOUT)
    data = None
    if out.is_file():
        try:
            data = json.loads(out.read_text())
        except Exception:
            data = None
    return data, ok, secs


def attempt(repo, cell):
    app_dir = APPS / repo
    rdir = OUT / cell
    rdir.mkdir(parents=True, exist_ok=True)
    res_path = rdir / f'{repo}.json'
    if res_path.is_file():
        return json.loads(res_path.read_text())

    LOGS.mkdir(parents=True, exist_ok=True)
    copy_repo(repo, app_dir / 'repo')
    venv_dir = app_dir / 'venv'
    venv_py = str(venv_dir / 'bin' / 'python')
    if not Path(venv_py).is_file():
        r = subprocess.run([PY, '-m', 'venv', str(venv_dir)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            rec = {'cell': cell, 'repo': repo, 'success': False,
                   'failure_category': 'other',
                   'failure_detail': 'venv creation failed: ' + r.stderr[-500:]}
            res_path.write_text(json.dumps(rec, indent=1))
            return rec

    repo_dir = app_dir / 'repo'
    cmd = [venv_py, '-m', 'pip', 'install'] + install_cmd(repo_dir)
    rec = {'cell': cell, 'repo': repo, 'installed': False, 'imported': False,
           'success': False}

    install_ok, install_secs = run(cmd, repo_dir, base_env(False),
                                   app_dir / 'install_1.log', INSTALL_TIMEOUT)
    rec['install_seconds_1'] = install_secs
    rec['install_ok_1'] = install_ok
    if install_ok:
        install_ok = ensure_fastapi(venv_py, repo_dir, base_env(False),
                                    app_dir / 'fastapi_1.log', rec, '1')
    data, pok, isecs = probe(app_dir, venv_py, base_env(False), '1')
    rec['import_seconds_1'] = isecs
    rec['import_ok_1'] = pok and data is not None and data.get('entry') is not None

    # budget rule: a timed-out install moves on; do not spend a second budget
    try:
        log1 = (app_dir / 'install_1.log').read_text(errors='replace')[-2000:]
    except Exception:
        log1 = ''
    rec['install_timed_out_1'] = 'TIMEOUT after' in log1
    if not install_ok and rec['install_timed_out_1']:
        rec.update({'attempt': 1, 'success': False, 'installed': False,
                    'imported': False, 'failure_category': 'other',
                    'failure_detail': 'install budget exceeded (20 min); '
                                      'attempt 2 skipped, next candidate'})
        res_path.write_text(json.dumps(rec, indent=1))
        return rec

    attempt_no = 1
    if not (install_ok and rec['import_ok_1']):
        attempt_no = 2
        if not install_ok:
            install_ok2, isecs2 = run(cmd, repo_dir, base_env(True),
                                      app_dir / 'install_2.log', INSTALL_TIMEOUT)
            rec['install_seconds_2'] = isecs2
            rec['install_ok_2'] = install_ok2
            if install_ok2:
                ensure_fastapi(venv_py, repo_dir, base_env(True),
                               app_dir / 'fastapi_2.log', rec, '2')
        else:
            rec['install_ok_2'] = install_ok
        data, pok, isecs = probe(app_dir, venv_py, base_env(True), '2')
        rec['import_seconds_2'] = isecs
        rec['import_ok_2'] = pok and data is not None and data.get('entry') is not None
        if rec['import_ok_2']:
            rec['import_ok_1'] = rec['import_ok_1']

    rec['attempt'] = attempt_no
    success = bool(data and data.get('entry') and data.get('routes'))
    rec['success'] = success
    rec['installed'] = bool(rec.get('install_ok_2', rec['install_ok_1']))
    rec['imported'] = bool(data and data.get('entry'))
    if success:
        rec['entry'] = data['entry']
        rec['fastapi'] = data.get('fastapi')
        rec['route_count'] = len(data['routes'])
        pairs = set()
        for i, rt in enumerate(data['routes']):
            for p in rt['providers']:
                pairs.add((i, p['qualified']))
        rec['provider_pairs'] = len(pairs)
        rec['routes'] = data['routes']
        rec['failure_category'] = None
    else:
        texts = []
        for name in ('install_1.log', 'install_2.log', 'import_1.log',
                     'import_2.log'):
            p = app_dir / name
            if p.is_file():
                texts.append(p.read_text(errors='replace')[-8000:])
        text = '\n'.join(texts)
        cat = categorise(text)
        rec['failure_category'] = cat
        detail = ''
        for line in reversed(text.splitlines()):
            if re.search(r'Error|error|failed|No matching|Could not|ModuleNotFound',
                         line):
                detail = line.strip()[:500]
                break
        rec['failure_detail'] = detail
        if data and data.get('error'):
            rec['failure_detail'] = (rec['failure_detail'] + ' | ' + data['error'])[:500]

    res_path.write_text(json.dumps(rec, indent=1))
    return rec


if __name__ == '__main__':
    repo, cell = sys.argv[1], sys.argv[2]
    print(json.dumps(attempt(repo, cell), indent=1)[:2000])
