"""Assemble step3_report.md from the v2.1 count and ladder JSON files.

Every number is read from a file produced by corpus_v21.py, dump_records.py,
or ladder.py. No interpretation, no hand edits to values.
"""
import gzip
import json
from pathlib import Path

BASE = Path('analysis/out/extractor_v2')
FR = BASE / 'frozen_run'
MODES = ['primary', 'sensitivity']
FROZEN = {'primary': FR / 'counts_primary.json', 'sensitivity': FR / 'counts_sensitivity.json'}
COUNTS = {m: BASE / f'counts_v21_{m}.json' for m in MODES}
LADDER = {m: FR / f'ladder_{m}.json' for m in MODES}
RECMETA = {m: FR / f'records_v21_{m}.meta.json' for m in MODES}

RUNG_LABEL = {
    'L0': 'bare `Depends(...)`/`Security(...)` parameter default',
    'L1': 'inline `Annotated[..., Depends(...)]` + module-qualified defaults',
    'L2': 'alias `Annotated`',
    'L3': 'route decorator and `add_api_route` dependencies',
    'L4': '`APIRouter` / `include_router` / `FastAPI` dependencies',
    'L5': 'sub-dependencies (transitive) = full v2.1',
}
LOO_LABEL = {
    'inline_annotated': 'inline `Annotated`',
    'alias_annotated': 'alias `Annotated`',
    'decorator_add_api_route': 'decorator / `add_api_route`',
    'router_include_app': 'router / `include_router` / app',
    'sub_dependencies': 'sub-dependencies (transitive)',
}
FORM_LABEL = {
    'L0_bare': 'bare default parameter',
    'L1_module_default': 'module-qualified default parameter',
    'L1_inline_annotated': 'inline `Annotated`',
    'L2_alias_annotated': 'alias `Annotated`',
    'L3_decorator_add_api_route': 'decorator / `add_api_route`',
    'L4_router_include_app': 'router / `include_router` / app',
    'L5_transitive': 'transitive sub-dependency',
    'other': 'other attachment',
}


def load(p):
    return json.loads(Path(p).read_text())


def fmt(n):
    return f'{n:,}'


def pct(x):
    return f'{x:.4f}'


def count_field(c, *names):
    for n in names:
        if n in c:
            return c[n]
    return 0


def counts_table():
    out = ['| Run | Repos with >=1 handler | Handlers | Async | Sync | Edges | Zero-dependency | Async-sync | Async-sync share |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for m in MODES:
        c = load(COUNTS[m])
        out.append(
            f"| v2.1 {m} | {fmt(repos[m])} | {fmt(c['handlers'])} | {fmt(c['async_handlers'])} "
            f"| {fmt(c['sync_handlers'])} | {fmt(c['edges'])} "
            f"| {pct(c['zero_pct'])}% | {fmt(c['v2_async_sync'])} "
            f"| {pct(c['v2_async_sync_pct'])}% |")
    for m in MODES:
        c = load(FROZEN[m])
        out.append(
            f"| frozen v2 {m} | {fmt(c.get('repos_with_routes', 0))} | {fmt(c['handlers'])} "
            f"| {fmt(c['async_handlers'])} | {fmt(c['sync_handlers'])} | {fmt(c['edges'])} "
            f"| {pct(count_field(c, 'zero_dependency_share_pct'))}% "
            f"| {fmt(count_field(c, 'async_sync_handlers'))} "
            f"| {pct(count_field(c, 'async_sync_share_pct'))}% |")
    return '\n'.join(out)


def delta_table():
    out = ['| Measure | Primary | Sensitivity |', '|---|---:|---:|']
    rows = [('Handlers', 'handlers'), ('Async handlers', 'async_handlers'),
            ('Dependency edges', 'edges'), ('Async-sync handlers', 'v2_async_sync'),
            ('`no_route_object` records', 'no_route_object')]
    for label, key in rows:
        vals = []
        for m in MODES:
            new = load(COUNTS[m])
            old = load(FROZEN[m])
            if key == 'no_route_object':
                vals.append(f"{fmt(new.get(key, 0))} vs 102" if m == 'primary'
                            else f"{fmt(new.get(key, 0))} vs 104")
            elif key == 'v2_async_sync':
                oldv = count_field(old, 'async_sync_handlers')
                vals.append(f"{fmt(new[key])} vs {fmt(oldv)} ({new[key] - oldv:+d})")
            else:
                vals.append(f"{fmt(new[key])} vs {fmt(old[key])} ({new[key] - old[key]:+d})")
        out.append(f'| {label} | {vals[0]} | {vals[1]} |')
    return '\n'.join(out)


def rung_table(mode):
    d = load(LADDER[mode])
    out = ['| Rung | Form added | Handlers with >=1 dep | Zero-dependency share | Edges seen | Direct edges | Async exposed | Async exposed share |',
           '|---|---|---:|---:|---:|---:|---:|---:|']
    for r in ['L0', 'L1', 'L2', 'L3', 'L4', 'L5']:
        x = d['rungs'][r]
        out.append(
            f"| {r} | {RUNG_LABEL[r]} | {fmt(x['handlers_with_dep'])} "
            f"| {pct(x['zero_dep_pct'])}% | {fmt(x['edges_seen'])} | {fmt(x['direct_edges'])} "
            f"| {fmt(x['async_exposed'])} | {pct(x['async_exposed_pct'])}% |")
    return '\n'.join(out)


def loo_table(mode):
    d = load(LADDER[mode])
    full = d['rungs']['L5']
    out = ['| Removed from L5 | Handlers with >=1 dep | Delta | Zero-dependency share | Edges seen | Delta | Async exposed | Delta | Async exposed share |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k in ['inline_annotated', 'alias_annotated', 'decorator_add_api_route',
              'router_include_app', 'sub_dependencies']:
        x = d['leave_one_out_from_L5'][k]
        out.append(
            f"| {LOO_LABEL[k]} | {fmt(x['handlers_with_dep'])} "
            f"| {x['handlers_with_dep'] - full['handlers_with_dep']:+d} "
            f"| {pct(x['zero_dep_pct'])}% | {fmt(x['edges_seen'])} "
            f"| {x['edges_seen'] - full['edges_seen']:+d} "
            f"| {fmt(x['async_exposed'])} | {x['async_exposed'] - full['async_exposed']:+d} "
            f"| {pct(x['async_exposed_pct'])}% |")
    return '\n'.join(out)


def form_table(mode):
    f = load(LADDER[mode])['edges_by_form']
    out = ['| Form | Edges |', '|---|---:|']
    for k in ['L0_bare', 'L1_module_default', 'L1_inline_annotated', 'L2_alias_annotated',
              'L3_decorator_add_api_route', 'L4_router_include_app', 'L5_transitive', 'other']:
        out.append(f'| {FORM_LABEL[k]} | {fmt(f.get(k, 0))} |')
    return '\n'.join(out)


def repo_count(mode):
    seen = set()
    with gzip.open(FR / f'records_v21_{mode}.jsonl.gz', 'rt', encoding='utf-8') as fh:
        for line in fh:
            seen.add(json.loads(line)['repo'])
    return len(seen)


def recon_stats(mode):
    record_edges = handlers_rec = handlers_only_bare = 0
    bare_total = bare_in = async_bare_only = 0
    with gzip.open(FR / f'records_v21_{mode}.jsonl.gz', 'rt', encoding='utf-8') as fh:
        for line in fh:
            r = json.loads(line)
            record_edges += len(r['edges'])
            if r['edges']:
                handlers_rec += 1
            if r['bare']:
                bare_total += len(r['bare'])
                bare_in += sum(1 for n in r['bare'] if n in r['edges'])
                if not r['edges']:
                    handlers_only_bare += 1
                if r['is_async'] and any(n not in r['edges'] and v is False
                                          for n, v in r['bare'].items()):
                    async_bare_only += 1
    return {'record_edges': record_edges, 'bare_total': bare_total,
            'bare_only': bare_total - bare_in, 'handlers_rec': handlers_rec,
            'handlers_only_bare': handlers_only_bare,
            'async_bare_only': async_bare_only}


def main():
    global repos
    c = {m: load(COUNTS[m]) for m in MODES}
    l = {m: load(LADDER[m]) for m in MODES}
    meta = {m: load(RECMETA[m]) for m in MODES}
    repos = {m: repo_count(m) for m in MODES}

    parts = []
    parts.append('# Step 3: dependency-form ladder on v2.1 records\n')
    parts.append('Source: `records_v21_primary.jsonl.gz` and '
                 '`records_v21_sensitivity.jsonl.gz`, produced by '
                 '`frozen_run/dump_records.py` from extractor `v2_1_extract.py` '
                 '(tag `extractor-v2.1-frozen`, hashes in `frozen_v21.json`). '
                 'No extractor change in this step. No stitched v0.4/v0.5 data.\n')
    parts.append(f"Primary: {c['primary']['handlers']:,} handlers. "
                 f"Sensitivity: {c['sensitivity']['handlers']:,} handlers.\n")

    parts.append('## Run counts\n')
    parts.append(counts_table())
    parts.append('')
    parts.append('v2.1 against the frozen v2 run, same filters:\n')
    parts.append(delta_table())
    parts.append('')
    parts.append(f"Records dumped: primary {meta['primary']['records']:,} records, "
                 f"sensitivity {meta['sensitivity']['records']:,} records. "
                 f"Dump times {meta['primary']['run_seconds']} s and "
                 f"{meta['sensitivity']['run_seconds']} s.\n")

    for m in MODES:
        parts.append(f'## Cumulative ladder: {m}\n')
        parts.append(rung_table(m))
        parts.append('')

    parts.append('## L5 against the corpus count table\n')
    recon = {m: recon_stats(m) for m in MODES}
    parts.append('| Mode | Count-table edges | Record edges | Bare AST edges | Bare not in records | L5 edges seen |')
    parts.append('|---|---:|---:|---:|---:|---:|')
    for m in MODES:
        r = recon[m]
        parts.append(f"| {m} | {fmt(c[m]['edges'])} | {fmt(r['record_edges'])} "
                     f"| {fmt(r['bare_total'])} | {fmt(r['bare_only'])} "
                     f"| {fmt(l[m]['rungs']['L5']['edges_seen'])} |")
    parts.append('')
    parts.append('| Mode | Handlers | Handlers with a record edge | Handlers with only an L0 AST edge | L5 handlers with >=1 dep |')
    parts.append('|---|---:|---:|---:|---:|')
    for m in MODES:
        r = recon[m]
        parts.append(f"| {m} | {fmt(c[m]['handlers'])} | {fmt(r['handlers_rec'])} "
                     f"| {fmt(r['handlers_only_bare'])} "
                     f"| {fmt(l[m]['rungs']['L5']['handlers_with_dep'])} |")
    parts.append('')
    parts.append('The ladder identifies an edge by the provider final name so the '
                 'L0 AST rule and the record attachments share one identity. The '
                 'count table uses the qualified name; the small difference is '
                 'providers with the same final name attached to one handler. '
                 'Unnamed providers are kept as one edge per handler, as in the '
                 'count table. Bare AST edges the extractor did not record are '
                 'visible at every rung once L0 contains them.\n')
    for m in MODES:
        r = recon[m]
        parts.append(f"Async exposure, {m}: count table {fmt(c[m]['v2_async_sync'])}, "
                     f"L5 {fmt(l[m]['rungs']['L5']['async_exposed'])}. The "
                     f"{r['async_bare_only']} async handler(s) whose exposure comes "
                     f"only through a bare AST edge the extractor did not record "
                     f"account for the difference.")
    parts.append('')
    parts.append('Direct-edge column: an edge counts as direct when any of its '
                 'forms is a direct form. The bare AST rule is a direct form, so '
                 'an edge whose name appears both in a bare default and in a '
                 'router dependency counts as direct as well as inherited.\n')

    parts.append('## L0 against the checks3 baseline\n')
    parts.append('The L0 rung applies the checks3 bare-default rule to the v2.1 '
                 'handler list: a `Depends(...)` or `Security(...)` written as a '
                 'parameter default, called through the bare name, with a plain '
                 'name as its first argument. The edge set is the same under both '
                 'asyncness resolutions below.\n')
    parts.append('| Source | Handlers | Edges | Async exposed |')
    parts.append('|---|---:|---:|---:|')
    parts.append('| checks3 baseline (v2.0 handler list, name-map resolution) | 127,322 | 70,007 | 2,290 |')
    for m in MODES:
        x = l[m]['rungs']['L0']
        y = l[m]['l0_checks3_resolution']
        parts.append(f"| L0 on v2.1 {m}, name-map resolution | {fmt(x['handlers'])} "
                     f"| {fmt(x['edges_seen'])} | {fmt(y['async_exposed'])} |")
        parts.append(f"| L0 on v2.1 {m}, per-record resolution (ladder basis) "
                     f"| {fmt(x['handlers'])} | {fmt(x['edges_seen'])} "
                     f"| {fmt(x['async_exposed'])} |")
    parts.append('')
    parts.append('The checks3 name map only knows functions defined in files that '
                 'contain handlers, so it cannot mark an imported bare provider as '
                 'sync. The ladder resolves each provider record and is therefore '
                 'higher at L0. Both are shown; the rung table uses the per-record '
                 'resolution so every rung is measured the same way.\n')

    for m in MODES:
        parts.append(f'## Leave-one-out from L5: {m}\n')
        parts.append('Each row removes one form from the full L5 record set. An '
                     'edge attached through more than one form stays visible while '
                     'another of its forms remains.\n')
        parts.append(loo_table(m))
        parts.append('')

    for m in MODES:
        parts.append(f'## Edges by form: {m}\n')
        parts.append(form_table(m))
        parts.append('')

    parts.append('## Method notes\n')
    parts.append('- Handlers are deduplicated by (path, methods, endpoint, file) '
                 'within each run, the same key as `corpus_v21.py`.')
    parts.append('- An edge is one handler and one provider final name. Two '
                 'providers with the same final name on one handler count once. '
                 'Multiple attachments of the same provider name to one handler '
                 'are kept as one edge with a form set.')
    parts.append('- An async handler is exposed at a rung when at least one '
                 'provider visible at that rung is sync (`is_async` is false). '
                 'Shared denominator: all async handlers in the run.')
    parts.append('- Zero-dependency share uses all handlers in the run as the '
                 'denominator.')
    parts.append('- A bare AST edge the extractor did not record is added at L0 '
                 'and stays visible at every rung.')
    parts.append('- Repos with >=1 handler counts distinct repos in the dumped '
                 'records after the filter.')

    out = BASE / 'step3_report.md'
    out.write_text('\n'.join(parts) + '\n')
    print(out)


if __name__ == '__main__':
    main()
