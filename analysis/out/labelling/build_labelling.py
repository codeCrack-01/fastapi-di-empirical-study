from __future__ import annotations
import ast, csv, json, re
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
OUT = ROOT / 'analysis/out/labelling'
PROBE = OUT / 'probe'
INST = re.compile(r'^<(.+?) object at 0x[0-9a-f]+>$')


def provider_name(qual: str) -> str:
    m = INST.match(qual)
    if m:
        return m.group(1).rsplit('.', 1)[-1]
    return qual.rsplit('.', 1)[-1]


def qualified_name(qual: str) -> str:
    m = INST.match(qual)
    if m:
        return m.group(1)
    return qual


def rel_path(path, work_dir):
    if not path:
        return None, 'unresolved'
    p = Path(path).resolve()
    w = Path(work_dir).resolve()
    repo = (w / 'repo').resolve()
    try:
        return p.relative_to(repo).as_posix(), 'project'
    except Exception:
        pass
    try:
        return p.relative_to(w).as_posix(), 'environment'
    except Exception:
        return str(p), 'external'


def ast_def_line(path, name, hint):
    """Actual def/class line for the AST node matching name nearest hint."""
    if not path or not name:
        return hint
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8', errors='replace'))
    except Exception:
        return hint
    nodes = [n for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
             and n.name == name]
    if not nodes:
        return hint
    def start(n):
        decs = [d.lineno for d in getattr(n, 'decorator_list', [])]
        return min([n.lineno] + decs)
    best = min(nodes, key=lambda n: abs(start(n) - (hint or n.lineno)))
    return best.lineno


def main():
    recs = {}
    for line in (OUT / 'probe_results.jsonl').read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            recs[r['repo']] = r

    endpoints = []
    defs = {}
    detail_key_to_defkey = {}

    for repo in sorted(recs):
        rec = recs[repo]
        data = json.loads((PROBE / f'{repo}.json').read_text())
        details = data.get('provider_details') or {}
        work = rec['work_dir']
        for ri, route in enumerate(data.get('routes') or []):
            ep = route.get('endpoint') or {}
            code_file = ep.get('code_file') or ep.get('file')
            hfile, hscope = rel_path(code_file, work)
            hdef_line = ast_def_line(code_file, ep.get('code_name') or ep.get('name'), ep.get('code_firstlineno') or ep.get('line'))
            endpoint = {
                'application': repo,
                'path': route.get('path'),
                'methods': ','.join(route.get('methods') or []),
                'route_kind': route.get('kind'),
                'route_class': route.get('route_class'),
                'handler_name': ep.get('name'),
                'handler_qualname': ep.get('qualname'),
                'handler_module': ep.get('module'),
                'handler_file': hfile,
                'handler_line': hdef_line,
                'handler_inspection_start_line': ep.get('line'),
                'handler_scope': hscope,
                'handler_status': ep.get('status'),
                'handler_error': ep.get('error'),
                'handler_code_name': ep.get('code_name'),
                'handler_code_firstlineno': ep.get('code_firstlineno'),
                'handler_has_wrapped': ep.get('has_wrapped'),
                'handler_wrapped_name': ep.get('wrapped_name'),
                'handler_wrapped_file': rel_path(ep.get('wrapped_file'), work)[0],
                'handler_wrapped_line': ep.get('wrapped_line'),
                'handler_wrapped_scope': rel_path(ep.get('wrapped_file'), work)[1],
                'handler_wrapped_error': ep.get('wrapped_error'),
                'providers': route.get('providers') or [],
                '_index': ri,
            }
            endpoints.append(endpoint)

            for p in route.get('providers') or []:
                det = details[p['detail_key']]
                dfile, dscope = rel_path(det.get('definition_file'), work)
                pname = provider_name(det.get('qualified', ''))
                insp_line = det.get('definition_line')
                ddef_line = ast_def_line(det.get('definition_file'), pname, insp_line)
                key = (repo, dfile, ddef_line, pname)
                detail_key_to_defkey[p['detail_key']] = key
                if key not in defs:
                    if det.get('called_method') and det.get('method_file'):
                        bfile, _ = rel_path(det.get('method_file'), work)
                        bline = det.get('method_line')
                    else:
                        bfile = dfile
                        bline = insp_line
                    cfile, _ = rel_path(det.get('method_file'), work) if det.get('method_file') else (None, None)
                    defs[key] = {
                        'application': repo,
                        'provider_name': pname,
                        'provider_qualified_name': qualified_name(det.get('qualified', '')),
                        'definition_file': dfile,
                        'definition_line': ddef_line,
                        'inspection_start_line': insp_line,
                        'definition_scope': dscope,
                        'endpoint_keys': set(),
                        'pair_count': 0,
                        'provider_kind': det.get('provider_kind'),
                        'called_method': det.get('called_method') or '',
                        'called_method_file': cfile,
                        'called_method_line': det.get('method_line') if cfile else None,
                        'body_file': bfile,
                        'body_line': bline,
                        'body': det.get('body_source') or '',
                    }
                defs[key]['pair_count'] += 1
                defs[key]['endpoint_keys'].add((repo, ri))

    endpoints.sort(key=lambda x: (x['application'], x['_index']))
    for i, e in enumerate(endpoints, 1):
        e['endpoint_id'] = f'E{i:04d}'
    endpoint_id_by_loc = {(e['application'], e['_index']): e['endpoint_id'] for e in endpoints}

    defs_sorted = sorted(defs.items(), key=lambda kv: (kv[0][0], kv[0][1] or '', kv[0][2] or 0, kv[0][3]))
    definition_id = {}
    for i, (key, _) in enumerate(defs_sorted, 1):
        definition_id[key] = f'D{i:03d}'

    # Task A
    task_a_rows = []
    for key, d in defs_sorted:
        did = definition_id[key]
        eids = sorted(endpoint_id_by_loc[lo] for lo in d['endpoint_keys'])
        task_a_rows.append({
            'definition_id': did,
            'application': d['application'],
            'provider_name': d['provider_name'],
            'provider_qualified_name': d['provider_qualified_name'],
            'definition_file': d['definition_file'],
            'definition_line': d['definition_line'],
            'inspection_start_line': d['inspection_start_line'],
            'definition_scope': d['definition_scope'],
            'endpoint_count': len(eids),
            'pair_count': d['pair_count'],
            'provider_kind': d['provider_kind'],
            'called_method': d['called_method'],
            'called_method_file': d['called_method_file'] or '',
            'called_method_line': d['called_method_line'] if d['called_method_line'] is not None else '',
            'body_file': d['body_file'] or '',
            'body_line': d['body_line'] if d['body_line'] is not None else '',
            'body': d['body'],
            'is_authorization': '',
        })
    with (OUT / 'task_a_provider_labelling_sheet.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(task_a_rows[0]))
        w.writeheader(); w.writerows(task_a_rows)

    # Task B
    task_b_rows = []
    for e in endpoints:
        task_b_rows.append({
            'endpoint_id': e['endpoint_id'],
            'application': e['application'],
            'path': e['path'],
            'methods': e['methods'],
            'route_kind': e['route_kind'],
            'route_class': e['route_class'],
            'handler_name': e['handler_name'],
            'handler_qualname': e['handler_qualname'],
            'handler_module': e['handler_module'],
            'handler_file': e['handler_file'],
            'handler_line': e['handler_line'],
            'handler_inspection_start_line': e['handler_inspection_start_line'],
            'handler_scope': e['handler_scope'],
            'handler_status': e['handler_status'],
            'handler_error': e['handler_error'] or '',
            'handler_code_name': e['handler_code_name'],
            'handler_code_firstlineno': e['handler_code_firstlineno'],
            'handler_has_wrapped': e['handler_has_wrapped'],
            'handler_wrapped_name': e['handler_wrapped_name'],
            'handler_wrapped_file': e['handler_wrapped_file'],
            'handler_wrapped_line': e['handler_wrapped_line'],
            'handler_wrapped_scope': e['handler_wrapped_scope'],
            'handler_wrapped_error': e['handler_wrapped_error'] or '',
        })
    with (OUT / 'task_b_endpoint_handlers.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(task_b_rows[0]))
        w.writeheader(); w.writerows(task_b_rows)

    # Task C
    handlers = {}
    for e in endpoints:
        hkey = (e['application'], e['handler_file'], e['handler_line'], e['handler_name'], e['handler_qualname'])
        h = handlers.setdefault(hkey, {
            'application': e['application'],
            'handler_file': e['handler_file'],
            'handler_line': e['handler_line'],
            'handler_inspection_start_line': e['handler_inspection_start_line'],
            'handler_scope': e['handler_scope'],
            'handler_name': e['handler_name'],
            'handler_qualname': e['handler_qualname'],
            'handler_module': e['handler_module'],
            'endpoint_ids': [],
            'provider_defs': set(),
        })
        h['endpoint_ids'].append(e['endpoint_id'])
        for p in e['providers']:
            key = detail_key_to_defkey[p['detail_key']]
            h['provider_defs'].add(definition_id[key])

    handlers_sorted = sorted(handlers.items(), key=lambda kv: (kv[0][0], kv[0][1] or '', kv[0][2] or 0, kv[0][3] or '', kv[0][4] or ''))
    handler_id = {}
    for i, (hkey, _) in enumerate(handlers_sorted, 1):
        handler_id[hkey] = f'H{i:04d}'

    def_by_id = {x['definition_id']: x for x in task_a_rows}
    task_c_long = []
    task_c_summary = []
    for hkey, h in handlers_sorted:
        hid = handler_id[hkey]
        pids = sorted(h['provider_defs'])
        if not pids:
            task_c_long.append({
                'handler_id': hid,
                'application': h['application'],
                'handler_file': h['handler_file'],
                'handler_line': h['handler_line'],
                'handler_inspection_start_line': h['handler_inspection_start_line'],
                'handler_name': h['handler_name'],
                'handler_qualname': h['handler_qualname'],
                'handler_endpoint_count': len(h['endpoint_ids']),
                'provider_definition_id': '',
                'provider_name': '',
                'provider_definition_file': '',
                'provider_definition_line': '',
            })
        else:
            for pid in pids:
                d = def_by_id[pid]
                task_c_long.append({
                    'handler_id': hid,
                    'application': h['application'],
                    'handler_file': h['handler_file'],
                    'handler_line': h['handler_line'],
                    'handler_inspection_start_line': h['handler_inspection_start_line'],
                    'handler_name': h['handler_name'],
                    'handler_qualname': h['handler_qualname'],
                    'handler_endpoint_count': len(h['endpoint_ids']),
                    'provider_definition_id': pid,
                    'provider_name': d['provider_name'],
                    'provider_definition_file': d['definition_file'],
                    'provider_definition_line': d['definition_line'],
                })
        pnames = [def_by_id[pid]['provider_name'] for pid in pids]
        task_c_summary.append({
            'handler_id': hid,
            'application': h['application'],
            'handler_file': h['handler_file'],
            'handler_line': h['handler_line'],
            'handler_inspection_start_line': h['handler_inspection_start_line'],
            'handler_scope': h['handler_scope'],
            'handler_name': h['handler_name'],
            'handler_qualname': h['handler_qualname'],
            'handler_module': h['handler_module'],
            'endpoint_count': len(h['endpoint_ids']),
            'endpoint_ids': ';'.join(h['endpoint_ids']),
            'provider_count': len(pids),
            'provider_definition_ids': ';'.join(pids),
            'provider_names': ';'.join(pnames),
        })

    with (OUT / 'task_c_handler_providers.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(task_c_long[0]))
        w.writeheader(); w.writerows(task_c_long)
    with (OUT / 'task_c_handler_summary.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(task_c_summary[0]))
        w.writeheader(); w.writerows(task_c_summary)

    unresolved = [e for e in endpoints if e['handler_status'] != 'ok']
    installed_handlers = [e for e in endpoints if e['handler_scope'] == 'environment']
    multi_endpoint_handlers = [h for h in task_c_summary if h['endpoint_count'] > 1]
    wrapped_handlers = [e for e in endpoints if e['handler_has_wrapped']]
    code_name_diff = [e for e in endpoints if e['handler_code_name'] and e['handler_code_name'] != e['handler_name']]
    lines = [
        '# Labelling inputs\n',
        f'Distinct provider definitions (Task A workload): **{len(task_a_rows)}**.',
        f'Provider pairs represented: **{sum(x["pair_count"] for x in task_a_rows)}** across **{len(recs)}** applications. '
        f'Endpoint rows (Task B): **{len(task_b_rows)}** (HTTP 1,951; WebSocket 10).\n',
        '## Files\n',
        '- `task_a_provider_labelling_sheet.csv` — one row per distinct provider definition; `is_authorization` is empty.',
        '- `task_b_endpoint_handlers.csv` — one row per endpoint with the handler taken from `route.endpoint`.',
        '- `task_c_handler_providers.csv` — long join: one row per handler–provider definition pair.',
        '- `task_c_handler_summary.csv` — one row per handler with distinct provider definitions listed.',
        '- `probe_results.jsonl` and `probe/*.json` — raw route-object probe output.\n',
        '## Line columns\n',
        '`definition_line` and `handler_line` are the actual AST `def`/`class` lines. '
        '`inspection_start_line` and `handler_inspection_start_line` are the start lines returned by '
        '`inspect.getsourcelines`, which include decorator lines where present.\n',
        '## Task B resolution\n',
        f'Endpoints whose handler could not be resolved to a file and line: **{len(unresolved)}**.',
        f'Handlers resolved inside the application repository: **{len(endpoints) - len(installed_handlers)}**. '
        f'Handlers resolved in installed packages: **{len(installed_handlers)}**.',
        f'Distinct handler functions: **{len(task_c_summary)}**; handler functions used by more than one endpoint: '
        f'**{len(multi_endpoint_handlers)}**.',
        f'Endpoints whose `route.endpoint` exposes a `__wrapped__` function: **{len(wrapped_handlers)}**; '
        f'endpoints whose code-object name differs from `__name__`: **{len(code_name_diff)}**. '
        'For these, `handler_name`/`handler_module` are the attributes FastAPI stores, while '
        '`handler_file`/`handler_line` locate the actual callable code; the `handler_wrapped_*` columns give the '
        'underlying function where present.',
        'Handler rows use the `route.endpoint` attribute directly; no handler was inferred from source names.',
        '\n## Task C\n',
        f'Handler–provider definition rows: **{len(task_c_long)}**. '
        f'Handlers with zero providers: **{sum(1 for h in task_c_summary if h["provider_count"] == 0)}**. '
        f'Handlers with at least one provider: **{sum(1 for h in task_c_summary if h["provider_count"] > 0)}**.',
    ]
    if unresolved:
        lines.append('\nUnresolved endpoints:\n')
        lines.append('| Endpoint | Application | Path | Handler | Reason |')
        lines.append('|---|---|---|---|---|')
        for e in unresolved:
            lines.append(f"| {e['endpoint_id']} | {e['application']} | `{e['path']}` | "
                         f"{e['handler_name']} | {e['handler_error']} |")
    else:
        lines.append('\nEvery endpoint handler resolved to a source file and definition line.')
    (OUT / 'README.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    print(json.dumps({
        'distinct_definitions': len(task_a_rows),
        'pairs': sum(x['pair_count'] for x in task_a_rows),
        'endpoints': len(task_b_rows),
        'unresolved_handlers': len(unresolved),
        'installed_package_handlers': len(installed_handlers),
        'distinct_handlers': len(task_c_summary),
        'multi_endpoint_handlers': len(multi_endpoint_handlers),
        'task_c_rows': len(task_c_long),
        'handlers_zero_providers': sum(1 for h in task_c_summary if h['provider_count'] == 0),
    }, indent=2))


if __name__ == '__main__':
    main()
