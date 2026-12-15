"""Render step3_resolved.md from ladder_resolved.json."""
import json
from pathlib import Path

BASE = Path('analysis/out/extractor_v2')
D = json.loads((BASE / 'frozen_run/ladder_resolved.json').read_text())
RUNG = {
    'L0': 'bare `Depends(...)`/`Security(...)` parameter default',
    'L1': 'inline `Annotated` + module-qualified defaults',
    'L2': 'alias `Annotated`',
    'L3': 'route decorator and `add_api_route`',
    'L4': '`APIRouter` / `include_router` / `FastAPI`',
    'L5': 'sub-dependencies (transitive) = full v2.1',
}
LOO = {
    'inline_annotated': 'inline `Annotated`',
    'alias_annotated': 'alias `Annotated`',
    'decorator_add_api_route': 'decorator / `add_api_route`',
    'router_include_app': 'router / `include_router` / app',
    'sub_dependencies': 'sub-dependencies (transitive)',
}


def row(name, label, x):
    s = x['split']
    return (f"| {name} | {label} | {x['handlers_with_dep']:,} | {x['edges_seen']:,} "
            f"| {x['async_exposed']:,} | {x['async_exposed_pct']:.4f}% "
            f"| {s['direct']:,} | {s['inherited']:,} | {s['sub']:,} | {s['other']:,} |")


lines = ['# Ladder with resolved L0 names\n',
         'Read-only over the v2.1 primary records. No extractor change. The '
         'L0 AST names are resolved through the same import and assignment '
         'chain as v2.1 (`provider_from_expr`), then the full six-rung ladder '
         'and the leave-one-out table are recomputed. Identity: one handler '
         'and one provider final name; unnamed providers count once per '
         'handler. Source: `frozen_run/ladder_resolved.json`; script '
         '`frozen_run/ladder_resolved.py`.\n',
         'Split rule: each visible edge is assigned once, in the order direct '
         '> inherited > sub-dependency > other. Direct forms are bare default, '
         'module-qualified default, inline `Annotated`, alias `Annotated`, '
         'decorator/`add_api_route`; inherited is `APIRouter`/`include_router`/'
         'app; sub-dependency is the transitive form.\n']

lines.append('## Cumulative ladder\n')
lines.append('| Step | Form added | Handlers with >=1 dep | Dependencies seen | '
             'Async-on-sync | Share | Direct | Inherited | Sub-dependency | Other |')
lines.append('|---|---|---:|---:|---:|---:|---:|---:|---:|---:|')
for k in ('L0', 'L1', 'L2', 'L3', 'L4', 'L5'):
    lines.append(row(k, RUNG[k], D['rungs'][k]))
lines.append('')

lines.append('## Leave-one-out from L5\n')
lines.append('| Removed form | Handlers with >=1 dep | Delta | Dependencies seen | '
             'Delta | Async-on-sync | Delta | Direct | Inherited | Sub-dependency | Other |')
lines.append('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
full = D['rungs']['L5']
for k in ('inline_annotated', 'alias_annotated', 'decorator_add_api_route',
          'router_include_app', 'sub_dependencies'):
    x = D['leave_one_out'][k]
    s = x['split']
    lines.append(f"| {LOO[k]} | {x['handlers_with_dep']:,} "
                 f"| {x['handlers_with_dep'] - full['handlers_with_dep']:+d} "
                 f"| {x['edges_seen']:,} | {x['edges_seen'] - full['edges_seen']:+d} "
                 f"| {x['async_exposed']:,} | {x['async_exposed'] - full['async_exposed']:+d} "
                 f"| {s['direct']:,} | {s['inherited']:,} | {s['sub']:,} | {s['other']:,} |")
lines.append('')

lines.append('## Reconciliation with the unresolved ladder\n')
lines.append('| Measure | Unresolved names | Resolved names | Change |')
lines.append('|---|---:|---:|---:|')
lines.append('| L0 dependencies | 70,123 | 69,898 | -225 |')
lines.append('| L0 handlers with >=1 dep | 48,847 | 48,847 | 0 |')
lines.append('| L0 async-on-sync | 10,375 | 10,400 | +25 |')
lines.append('| L5 dependencies | 177,612 | 175,487 | -2,125 |')
lines.append('| L5 handlers with >=1 dep | 71,304 | 71,304 | 0 |')
lines.append('| L5 async-on-sync | 17,291 | 17,282 | -9 |')
lines.append('| L5 direct | 108,890 | 106,780 | -2,110 |')
lines.append('| L5 inherited | 6,610 | 6,610 | 0 |')
lines.append('| L5 sub-dependency | 62,112 | 62,097 | -15 |')
lines.append('')
lines.append('The L5 async-on-sync count now equals the corpus count table '
             '(17,282), and L5 dependencies equal 175,371 record edges plus the '
             '116 absent L0 edges. The L5 loss of 2,125 is the identity repair '
             'described in `checks5.md`; the direct and sub-dependency split '
             'moves with it.')

(BASE / 'step3_resolved.md').write_text('\n'.join(lines) + '\n')
print('wrote', BASE / 'step3_resolved.md')
