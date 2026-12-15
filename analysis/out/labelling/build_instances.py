from __future__ import annotations
import ast, csv, json, re
from collections import defaultdict
from pathlib import Path

ROOT = Path('/home/zain_khan/Documents/Fall\'26/research_fastapi')
OUT = ROOT / 'analysis/out/labelling'
INST = OUT / 'instances'
PROBE = INST / 'probe'
INST_RE = re.compile(r'^<(.+?) object at 0x[0-9a-fA-F]+>$')


def provider_name(qual: str) -> str:
    m = INST_RE.match(qual)
    if m:
        return m.group(1).rsplit('.', 1)[-1]
    return qual.rsplit('.', 1)[-1]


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
        return min([n.lineno] + [d.lineno for d in getattr(n, 'decorator_list', [])])
    return min(nodes, key=lambda n: abs(start(n) - (hint or n.lineno))).lineno


def main():
    task_a = list(csv.DictReader(open(OUT / 'task_a_provider_labelling_sheet.csv', encoding='utf-8')))
    task_b = list(csv.DictReader(open(OUT / 'task_b_endpoint_handlers.csv', encoding='utf-8')))
    b_by_app = defaultdict(list)
    for r in task_b:
        b_by_app[r['application']].append(r)

    a_by_key = {}
    a_by_id = {}
    for r in task_a:
        key = (r['application'], r['definition_file'], int(r['definition_line']), r['provider_name'])
        a_by_key[key] = r
        a_by_id[r['definition_id']] = r

    recs = {json.loads(l)['repo']: json.loads(l)
            for l in (INST / 'probe_results.jsonl').read_text().splitlines() if l.strip()}

    # Aggregate distinct callable objects over the chosen routes.
    objects = {}
    for app in sorted(recs):
        rec = recs[app]
        data = json.loads((PROBE / f'{app}.json').read_text())
        details = data['provider_details']
        routes = data['routes']
        brows = b_by_app[app]
        assert len(routes) == len(brows), (app, len(routes), len(brows))
        for idx, (route, brow) in enumerate(zip(routes, brows)):
            assert route['path'] == brow['path'], (app, idx, route['path'], brow['path'])
            assert ','.join(route['methods']) == brow['methods'], (app, idx, route['methods'], brow['methods'])
            ep_id = brow['endpoint_id']
            ep_str = f"{','.join(route['methods'])} {route['path']}"
            for dkey in route['provider_detail_keys']:
                det = details[dkey]
                if det['provider_kind'] not in ('class', 'callable_object', 'lru_cache_wrapper'):
                    continue
                okey = (app, dkey)
                if okey not in objects:
                    dfile, dscope = rel_path(det['definition_file'], rec['work_dir'])
                    pname = provider_name(det['qualified'])
                    dline = ast_def_line(det['definition_file'], pname, det['definition_line'])
                    akey = (app, dfile, dline, pname)
                    if akey not in a_by_key:
                        raise SystemExit(f'no Task A match for {akey}')
                    objects[okey] = {
                        'detail': det,
                        'definition_id': a_by_key[akey]['definition_id'],
                        'application': app,
                        'provider_name': pname,
                        'provider_kind': det['provider_kind'],
                        'endpoint_ids': [],
                        'endpoints': [],
                    }
                if ep_id not in objects[okey]['endpoint_ids']:
                    objects[okey]['endpoint_ids'].append(ep_id)
                    objects[okey]['endpoints'].append(ep_str)

    # Group by definition id.
    by_def = defaultdict(list)
    for okey, o in objects.items():
        by_def[o['definition_id']].append((okey, o))

    # Assign stable instance IDs: app, definition, state, first endpoint.
    def sort_key(item):
        okey, o = item
        det = o['detail']
        return (o['application'], o['definition_id'], json.dumps(det['instance_state'], sort_keys=True),
                o['endpoint_ids'][0] if o['endpoint_ids'] else '', det['call_id'])
    all_items = []
    for did, items in by_def.items():
        for item in sorted(items, key=sort_key):
            all_items.append((did, item))
    all_items.sort(key=lambda x: (x[1][1]['application'], x[0], sort_key(x[1])))

    class_callable_items = [x for x in all_items if x[1][1]['provider_kind'] in ('class', 'callable_object')]
    lru_items = [x for x in all_items if x[1][1]['provider_kind'] == 'lru_cache_wrapper']
    for i, (did, (okey, o)) in enumerate(class_callable_items, 1):
        o['instance_id'] = f'I{i:03d}'
    for i, (did, (okey, o)) in enumerate(lru_items, 1):
        o['instance_id'] = f'L{i:03d}'

    rows = []
    for did, (okey, o) in class_callable_items + lru_items:
        det = o['detail']
        arow = a_by_id[did]
        insts = by_def[did]
        auto_vals = {x[1]['detail'].get('auto_error') for x in insts}
        auto_vals.discard(None)
        rejection_diff = len(auto_vals) > 1
        if rejection_diff:
            split_reason = (f"auto_error differs across instances ({', '.join(sorted(str(x) for x in auto_vals))}); "
                            "HTTPBearer.__call__ raises HTTP 403 when auto_error=True and returns None when auto_error=False "
                            "(Garrett installed FastAPI: venv/lib/python3.12/site-packages/fastapi/security/http.py:307-320).")
        elif len(insts) > 1:
            split_reason = (f"no rejection-behaviour difference detected; {len(insts)} distinct instances have the same "
                            f"auto_error={next(iter(auto_vals)) if auto_vals else 'n/a'} and state.")
        else:
            split_reason = ''

        state = det.get('instance_state') or {}
        if det['provider_kind'] == 'callable_object':
            args_obj = {
                'auto_error': det.get('auto_error'),
                'scheme_name': state.get('scheme_name'),
                'model': state.get('model'),
            }
            args_src = 'runtime instance __dict__'
        elif det['provider_kind'] == 'class':
            args_obj = {
                'note': 'class provider; no preconstructed instance at app startup; FastAPI constructs it per request',
                'init_signature': det.get('init_signature'),
            }
            args_src = 'class signature; no startup instance'
        else:  # lru_cache_wrapper
            decorator = (arow['body'].splitlines()[0].strip() if arow['body'] else '')
            args_obj = {'decorator': decorator, 'init_signature': det.get('init_signature')}
            args_src = 'decorator source and wrapped-callable signature'

        rows.append({
            'instance_id': o['instance_id'],
            'definition_id': did,
            'application': o['application'],
            'provider_name': o['provider_name'],
            'provider_kind': o['provider_kind'],
            'definition_file': arow['definition_file'],
            'definition_line': arow['definition_line'],
            'instance_repr': det['repr'],
            'runtime_object_id': det['call_id'],
            'constructor_arguments': json.dumps(args_obj, sort_keys=True),
            'constructor_arguments_source': args_src,
            'init_signature': det.get('init_signature') or '',
            'auto_error': '' if det.get('auto_error') is None else str(det.get('auto_error')),
            'instance_state': json.dumps(state, sort_keys=True),
            'endpoint_count': len(o['endpoint_ids']),
            'pair_count': len(o['endpoint_ids']),
            'endpoint_ids': ';'.join(o['endpoint_ids']),
            'endpoints': ';'.join(o['endpoints']),
            'same_definition_instance_count': len(insts),
            'rejection_difference_within_definition': 'yes' if rejection_diff else 'no',
            'split_reason': split_reason,
            'body': arow['body'],
            'is_authorization': '',
        })

    instance_rows = [r for r in rows if r['provider_kind'] in ('class', 'callable_object')]
    lru_rows = [r for r in rows if r['provider_kind'] == 'lru_cache_wrapper']

    def write_csv(path, rows_):
        if not rows_:
            return
        with open(path, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows_[0].keys()))
            w.writeheader(); w.writerows(rows_)

    write_csv(OUT / 'task_a_provider_instances.csv', instance_rows)
    write_csv(OUT / 'task_a_lru_cache_wrappers.csv', lru_rows)

    # Full split labelling sheet: functions + lru definitions untouched; class/callable rows replaced by instances.
    split_rows = []
    instance_by_def = defaultdict(list)
    for r in instance_rows:
        instance_by_def[r['definition_id']].append(r)

    for ar in task_a:
        did = ar['definition_id']
        if ar['provider_kind'] not in ('class', 'callable_object'):
            row = {
                'row_type': 'lru_cache_wrapper_definition' if ar['provider_kind'] == 'lru_cache_wrapper' else 'function_definition',
                'instance_id': '',
                'definition_id': did,
                'application': ar['application'],
                'provider_name': ar['provider_name'],
                'provider_qualified_name': ar['provider_qualified_name'],
                'definition_file': ar['definition_file'],
                'definition_line': ar['definition_line'],
                'inspection_start_line': ar['inspection_start_line'],
                'definition_scope': ar['definition_scope'],
                'endpoint_count': ar['endpoint_count'],
                'pair_count': ar['pair_count'],
                'provider_kind': ar['provider_kind'],
                'called_method': ar['called_method'],
                'called_method_file': ar['called_method_file'],
                'called_method_line': ar['called_method_line'],
                'body_file': ar['body_file'],
                'body_line': ar['body_line'],
                'body': ar['body'],
                'instance_repr': '',
                'runtime_object_id': '',
                'constructor_arguments': '',
                'constructor_arguments_source': '',
                'init_signature': '',
                'auto_error': '',
                'instance_state': '',
                'endpoint_ids': '',
                'endpoints': '',
                'same_definition_instance_count': '1',
                'rejection_difference_within_definition': 'no',
                'split_reason': '',
                'is_authorization': '',
            }
            split_rows.append(row)
        else:
            for ir in instance_by_def.get(did, []):
                row = {
                    'row_type': 'class_or_callable_instance',
                    'instance_id': ir['instance_id'],
                    'definition_id': did,
                    'application': ir['application'],
                    'provider_name': ir['provider_name'],
                    'provider_qualified_name': ar['provider_qualified_name'],
                    'definition_file': ar['definition_file'],
                    'definition_line': ar['definition_line'],
                    'inspection_start_line': ar['inspection_start_line'],
                    'definition_scope': ar['definition_scope'],
                    'endpoint_count': ir['endpoint_count'],
                    'pair_count': ir['pair_count'],
                    'provider_kind': ir['provider_kind'],
                    'called_method': ar['called_method'],
                    'called_method_file': ar['called_method_file'],
                    'called_method_line': ar['called_method_line'],
                    'body_file': ar['body_file'],
                    'body_line': ar['body_line'],
                    'body': ar['body'],
                    'instance_repr': ir['instance_repr'],
                    'runtime_object_id': ir['runtime_object_id'],
                    'constructor_arguments': ir['constructor_arguments'],
                    'constructor_arguments_source': ir['constructor_arguments_source'],
                    'init_signature': ir['init_signature'],
                    'auto_error': ir['auto_error'],
                    'instance_state': ir['instance_state'],
                    'endpoint_ids': ir['endpoint_ids'],
                    'endpoints': ir['endpoints'],
                    'same_definition_instance_count': ir['same_definition_instance_count'],
                    'rejection_difference_within_definition': ir['rejection_difference_within_definition'],
                    'split_reason': ir['split_reason'],
                    'is_authorization': '',
                }
                split_rows.append(row)

    write_csv(OUT / 'task_a_provider_labelling_sheet_split.csv', split_rows)

    # Summary/readme
    split_groups = [r for r in instance_rows if r['rejection_difference_within_definition'] == 'yes']
    lines = [
        '# Provider instance split\n',
        f"- Distinct class/callable-object instances: **{len(instance_rows)}** across **{len({r['definition_id'] for r in instance_rows})}** definitions.",
        f"- Supplementary lru_cache_wrapper instances: **{len(lru_rows)}**.",
        f"- Full split labelling sheet rows: **{len(split_rows)}** (57 function definitions + 2 lru_cache_wrapper definitions + {len(instance_rows)} class/callable instances).",
        f"- Instances whose definition has a rejection-behaviour difference: **{len(split_groups)} rows in {len({r['definition_id'] for r in split_groups})} definition**.",
        '- Definition(s) split for rejection difference: '
        + (', '.join(f"`{r['application']}` `{r['provider_name']}` ({r['definition_id']})" for r in split_groups if r['instance_id'] == min(x['instance_id'] for x in split_groups if x['definition_id'] == r['definition_id'])) or 'none') + '.',
        '\n`task_a_provider_instances.csv` is the focused instance sheet for `provider_kind` in {class, callable_object}. '
        '`task_a_lru_cache_wrappers.csv` lists the two lru_cache_wrapper objects separately. '
        '`task_a_provider_labelling_sheet_split.csv` is the 71-row labelling sheet with class/callable rows split before labelling; `is_authorization` is empty.',
        '\nRejection-difference evidence: in Garrettc123__APEX-AI-ENGINE the two HTTPBearer instances have auto_error=True and auto_error=False. '
        'The installed HTTPBearer.__call__ raises HTTP 403 when auto_error=True and returns None when auto_error=False, at '
        '`venv/lib/python3.12/site-packages/fastapi/security/http.py:307-320` in that application environment.',
    ]
    (INST / 'README.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    print(json.dumps({
        'class_callable_instances': len(instance_rows),
        'class_callable_definitions': len({r['definition_id'] for r in instance_rows}),
        'lru_instances': len(lru_rows),
        'split_sheet_rows': len(split_rows),
        'rejection_split_definitions': sorted({r['definition_id'] for r in split_groups}),
        'rejection_split_rows': len(split_groups),
        'pair_sum_instances': sum(int(r['pair_count']) for r in instance_rows),
    }, indent=2))


if __name__ == '__main__':
    main()
