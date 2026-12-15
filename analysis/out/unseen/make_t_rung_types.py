"""Render the rung comparison and post hoc type breakdown."""
import json
import math
from pathlib import Path

U = Path('analysis/out/unseen')
R = json.loads((U / 'rung_comparison.json').read_text())
T = json.loads((U / 'provider_type_breakdown.json').read_text())


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (100 * (c - h), 100 * (c + h))


lines = ['# L0-L5 versus the runtime key, and the absent/extra provider types (T)\n',
         'No analyzer change. Same 24 T apps. Rungs filter the analyzer provider '
         'set by its `attached` form: L0 = default parameter; L1 adds inline '
         '`Annotated`; L2 alias `Annotated`; L3 decorator/`add_api_route`; L4 '
         'router/include/app; L5 adds transitive. Analyzer `default_param` also '
         'includes module-qualified defaults, so this L0 is slightly wider than '
         'the study L0. Matched routes only. Route-level positive = the route has '
         'at least one dependency. Pair key = file + line + final name; external '
         'providers by final name. Post hoc: runtime instance names normalised.\n',
         '## Route and pair metrics by rung\n',
         '| Rung | Routes with deps (runtime) | Routes with deps (analyzer) | Route TP | Route FP | Route FN | Route recall | Route precision | Pair TP | Pair FN | Pair FP | Pair recall | Pair precision |',
         '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for r in ['L0', 'L1', 'L2', 'L3', 'L4', 'L5']:
    x = R[r]
    lines.append(f"| {r} | {x['runtime_routes_with_dep']} | {x['analyzer_routes_with_dep']} "
                 f"| {x['route_tp']} | {x['route_fp']} | {x['route_fn']} "
                 f"| {x['route_recall']:.2f}% | {x['route_precision']:.2f}% "
                 f"| {x['pair_tp']} | {x['pair_fn']} | {x['pair_fp']} "
                 f"| {x['pair_recall']:.2f}% | {x['pair_precision']:.2f}% |")
lines.append('')

a, b = R['L0'], R['L5']
lines.append(f"L5 minus L0: route recall {b['route_recall'] - a['route_recall']:+.2f} "
             f"points, route precision {b['route_precision'] - a['route_precision']:+.2f}, "
             f"pair recall {b['pair_recall'] - a['pair_recall']:+.2f}, pair precision "
             f"{b['pair_precision'] - a['pair_precision']:+.2f}.\n")
for name in ['L0', 'L5']:
    x = R[name]
    rc = wilson(x['pair_tp'], x['pair_tp'] + x['pair_fn'])
    pc = wilson(x['pair_tp'], x['pair_tp'] + x['pair_fp'])
    rrc = wilson(x['route_tp'], x['route_tp'] + x['route_fn'])
    lines.append(f"{name} 95% CI: pair recall {rc[0]:.2f}-{rc[1]:.2f}, pair precision "
                 f"{pc[0]:.2f}-{pc[1]:.2f}, route recall {rrc[0]:.2f}-{rrc[1]:.2f}.")
lines.append('')

lines.append('## Post hoc: type of the 221 absent and 66 extra providers\n')
lines.append('Definitions, fixed after inspecting the pairs: framework security/'
             'OAuth2 by name or `fastapi.security` module; class-based when the '
             'name resolves to a `class` in the app source (or analyzer kind is '
             'class/instance); file not reached when the runtime file never '
             'appears in that app\'s analyzer output at all; another app object '
             'when the route instance comes from a different app; other otherwise.\n')
lines.append('| Type | 221 absent | 66 extra |')
lines.append('|---|---:|---:|')
labels = ['framework security/OAuth2', 'class-based Depends', 'file not reached',
          'another app object', 'other']
for lab in labels:
    lines.append(f"| {lab} | {T['absent_breakdown'].get(lab, 0)} "
                 f"| {T['extra_breakdown'].get(lab, 0)} |")
lines.append(f"| **total** | **{T['absent_total']}** | **{T['extra_total']}** |")
lines.append('')
lines.append('Post hoc notes:\n')
lines.append('- 207 of the 221 absent providers are in `Secure-Sleuths__DHRUVA`: '
             '`HTTPBearer` 68 (framework security), `_check` 87, `verify_jwt` 60. '
             'The remaining 14 are `Page` 6 (class-based, `Thepizzapie__BuildersGate`) '
             'and `HTTPBearer` 8 (`mrwogu__factory-droid-openai`).')
lines.append('- `_check` is a closure returned by `require_role(...)`; the analyzer '
             'does not resolve nested factory closures. `verify_jwt` misses occur on '
             'routes where the analyzer emitted an unnamed (`""`) provider instead of '
             'the named function.')
lines.append('- All 66 extras are empty-name analyzer providers (`@ unres`), 66 of '
             '66 classified other; they are unresolved placeholders on routes where '
             'the runtime key has named providers.')
lines.append('- If "file not reached" is read per route rather than per app, the '
             '147 other absent providers move to that bucket (the analyzer route has '
             'no provider from `src/api/auth.py`); at app level the file is reached '
             '(49 providers), so the table reports 0.')
lines.append('- "Another app object" is 0 among these 221/66. The route-level '
             'version of that problem is the 60 pairs on unmatched routes outside '
             'this breakdown (59 routes in `oodaooda__watchTower`).')
lines.append('')
lines.append('Answer to the question: yes. L5 beats L0 at both levels on the same '
             'apps: route recall +7.91 points (precision stays 100%), pair recall '
             '+12.48 points and pair precision +5.57 points. The absolute pair '
             'recall remains low (40.20%), but the relative ordering survives.')

(U / 't_rung_and_types.md').write_text('\n'.join(lines) + '\n')
print('wrote', U / 't_rung_and_types.md')
