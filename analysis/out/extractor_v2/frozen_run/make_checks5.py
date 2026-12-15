"""Generate analysis/out/extractor_v2/checks5.md from the two JSON files."""
import json
from pathlib import Path

BASE = Path('analysis/out/extractor_v2')
U = json.loads((BASE / 'frozen_run/checks5_unnamed.json').read_text())
R = json.loads((BASE / 'frozen_run/checks5_resolve.json').read_text())

CAUSE_LABEL = {
    'call expression': 'call expression, e.g. `Depends(require_role("x"))`',
    'variable assigned from a call': 'name assigned from a call at module level',
    'lambda': 'lambda',
    'class instance': 'class instance call',
    'factory parameter': 'factory parameter name',
    'other': 'other (no unnamed-producing call found at the attachment site)',
}
ORDER = ['call expression', 'variable assigned from a call', 'lambda',
         'class instance', 'factory parameter', 'other']

lines = []
lines.append('# Checks 5: unnamed providers, exposure bounds, absent edges, '
             'resolved ladder\n')
lines.append('Read-only over the v2.1 primary dump and records. No extractor '
             'change and no extractor run. Sources: '
             '`frozen_run/records_v21_primary.jsonl.gz`, '
             '`frozen_run/checks4_data.json`; scripts '
             '`frozen_run/checks5_unnamed.py` and '
             '`frozen_run/checks5_resolve.py`.\n')

lines.append('## 1. Edges whose provider v2.1 records only as unnamed\n')
lines.append(f"An unnamed provider is a record edge whose qualified name is "
             f"empty. The primary dump has **{U['unnamed_edges']:,}** such "
             f"edges, one per handler. They arise when "
             f"`provider_from_expr` returns an empty qualified name; the "
             f"classification scans the source site that produced the edge and "
             f"labels the first unnamed-producing call.\n")
lines.append('| Cause | Edges |')
lines.append('|---|---:|')
for k in ORDER:
    lines.append(f"| {CAUSE_LABEL[k]} | {U['cause_counts'].get(k, 0):,} |")
lines.append(f"| **total** | **{U['unnamed_edges']:,}** |")
lines.append('')
lines.append(f"{U['multi_cause_handlers']:,} handlers have more than one "
             f"unnamed-producing default; each such handler still contributes "
             f"one unnamed edge, assigned to the first cause in parameter or "
             f"decorator order.\n")
lines.append('Why three requested causes are zero here:\n')
lines.append('- **lambda**: `Depends(lambda: ...)` yields no provider at all '
             'in v2.1 (`provider_from_expr` returns `None`), so it cannot '
             'produce an unnamed edge.')
lines.append('- **class instance**: `Depends(SomeClass())` resolves to the '
             'class and is recorded under the class qualified name, not as '
             'unnamed.')
lines.append('- **factory parameter**: `Depends(factory_param)` resolves to a '
             'named (unresolved) provider whose qualified name is the parameter '
             'name, not an empty name. The 116 cases with no provider at all '
             'are in section 4.')
lines.append('')
import ast as _ast
def _att(k):
    return '/'.join(_ast.literal_eval(k))
_other = sorted(U['other_by_attachment'].items(), key=lambda kv: -kv[1])
lines.append('The 320 "other" edges break down by recorded attachment as: '
             + ', '.join(f"{_att(k)} {v:,}" for k, v in _other) + '. These are '
             'unnamed providers reached through a transitive chain or through '
             'a non-literal dependency list that the site scan cannot open.')
lines.append('')

for cause in ('call expression', 'variable assigned from a call', 'other'):
    rows = U['examples'].get(cause, [])
    lines.append(f'### 10 random examples: {cause} '
                 f'({U["cause_counts"].get(cause, 0):,} edges)\n')
    lines.append('| Repo | File:line | Endpoint |')
    lines.append('|---|---|---|')
    for r in rows:
        lines.append(f"| {r['repo']} | {r['file']}:{r['line']} | {r['endpoint']} |")
    lines.append('')

lines.append('## 2. How exposure treats unnamed providers\n')
lines.append('The exposure rule in `corpus_v21.py` keeps providers with '
             '`unresolved` false and counts an async handler when any provider '
             'has `is_async is False`. Every unnamed provider in the dump has '
             '`is_async = None`; the rule therefore **ignores** them: they are '
             'neither sync nor async. The same rule reproduces the reported '
             '17,282 exactly from the records.\n')
lines.append('| Quantity | Handlers |')
lines.append('|---|---:|')
lines.append(f"| Async handlers | {U['exposure']['async_total']:,} |")
lines.append(f"| Exposed (reaching a sync provider) | {U['exposure']['exposed']:,} |")
lines.append(f"| Exposed handlers that include an unnamed provider | {U['exposure']['exposed_with_unnamed']:,} |")
lines.append(f"| Other async handlers that include an unnamed provider | {U['exposure']['other_async_with_unnamed']:,} |")
lines.append('')

lines.append('## 3. Bounds if every unnamed provider had a fixed asyncness\n')
lines.append('| Scenario | Exposure count | Share of async handlers |')
lines.append('|---|---:|---:|')
lines.append(f"| As recorded (unnamed ignored) | {U['exposure']['exposed']:,} | {U['exposure']['exposed_share']:.4f}% |")
lines.append(f"| Every unnamed provider sync | {U['exposure']['all_unnamed_sync']:,} | {U['exposure']['all_unnamed_sync_share']:.4f}% |")
lines.append(f"| Every unnamed provider async | {U['exposure']['all_unnamed_async']:,} | {U['exposure']['all_unnamed_async_share']:.4f}% |")
lines.append('')
lines.append('The all-async bound equals the recorded count because unnamed '
             'providers are currently ignored; making them all async changes '
             'nothing. The all-sync bound adds the 4,319 other async handlers '
             'that carry an unnamed provider.\n')

lines.append('## 4. The 116 absent edges and the resolved-name ladder\n')
lines.append('These are the 116 L0 bare edges whose handler has no provider '
             'edge at all (checks4 status "no provider recorded"). All occur '
             'in `add_api_route` endpoints defined inside factory functions, '
             'in two repos (`Enksodsoon__PathLab-Viewer` 108, '
             '`eNgine9r__nexolab-platform` 8).\n')
lines.append('| Reason | Edges |')
lines.append('|---|---:|')
for k, v in sorted(R['absent_reasons'].items(), key=lambda kv: -kv[1]):
    lines.append(f'| {k} | {v:,} |')
lines.append(f"| **total** | **{R['absent_total']:,}** |")
lines.append('')
lines.append('The factory-held endpoint is not in the module-level function '
             'table that v2.1 uses for `add_api_route`, so no providers are '
             'attached to the route; the L0 AST rule still finds the defaults '
             'on the nested endpoint. The names are factory parameters (96), a '
             'nested helper function (12), or a factory-local variable assigned '
             'from a call (8).\n')
lines.append('Resolving the L0 names through the same import and assignment '
             'resolution as v2.1 changes the ladder as follows.\n')
L = R['ladder']
lines.append('| Measure | Before | After resolution | Change |')
lines.append('|---|---:|---:|---:|')
lines.append(f"| L0 edges | {L['L0_edges_old']:,} | {L['L0_edges_new']:,} | {L['L0_delta']:+,} |")
lines.append(f"| L0 handlers with >=1 dep | {L['L0_handlers_old']:,} | {L['L0_handlers_new']:,} | 0 |")
lines.append(f"| L5 edges | {L['L5_edges_old']:,} | {L['L5_edges_new']:,} | {L['L5_delta']:+,} |")
lines.append(f"| L5 handlers with >=1 dep | {L['L5_handlers_old']:,} | {L['L5_handlers_new']:,} | 0 |")
lines.append('')
lines.append('The L5 change is exactly the identity repair: of the 2,241 '
             'bare names with no same-name record edge, 712 resolve to a named '
             'record edge and 1,413 resolve to the unnamed edge, so those 2,125 '
             'merge and disappear from the union. The 116 absent edges remain, '
             'so L5 becomes 175,371 record edges + 116 = 175,487. L0 loses 225 '
             'edges because different written names inside one handler resolve '
             'to the same provider (or to the empty name), collapsing at L0 '
             'itself; the handler count is unchanged.')

(BASE / 'checks5.md').write_text('\n'.join(lines) + '\n')
print('wrote', BASE / 'checks5.md', len(lines), 'lines')
