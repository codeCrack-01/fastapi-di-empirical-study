"""Generate analysis/out/extractor_v2/checks4.md from checks4_data.json."""
import json
import random
from pathlib import Path

BASE = Path('analysis/out/extractor_v2')
D = json.loads((BASE / 'frozen_run/checks4_data.json').read_text())
ROWS = D['rows']
T = D['task2_totals']

FORM_LABEL = {
    'call': 'call expression (factory or instance alias)',
    'function': 'function definition',
    'external name': 'external imported name',
    'unresolved name': 'unresolved name (factory parameter or unknown)',
}
STATUS_LABEL = {
    'recorded under resolved name': 'recorded under the resolved name',
    'recorded only as unnamed': 'recorded without a provider name',
    'no provider recorded': 'no provider recorded',
}

lines = []
lines.append('# Checks 4: two reconciliations on v2.1 primary\n')
lines.append('Source: `frozen_run/records_v21_primary.jsonl.gz` (extractor '
             '`v2_1_extract.py`, tag `extractor-v2.1-frozen`). No extractor '
             'change and no new extractor run. Counts are mechanical; the '
             'generator is `frozen_run/checks4_recon.py` and '
             '`frozen_run/make_checks4.py`.\n')

lines.append('## 1. The 2,241 bare edges with no same-name v2.1 edge\n')
lines.append('The L0 AST rule admits only a bare `Depends(...)` or '
             '`Security(...)` written as a parameter default whose first '
             'argument is a plain `Name`. Table 1a records the argument form of '
             'the 2,241 matches. The other forms listed in the request cannot '
             'appear in this set because the rule rejects them before the '
             'comparison; they are not v2.1 misses.\n')
lines.append('| Argument form of the matched default | Count |')
lines.append('|---|---:|')
lines.append('| plain name (`Depends(x)`, `Security(x)`) | 2,241 |')
lines.append('| no argument (`Depends()`) | 0 |')
lines.append('| lambda | 0 |')
lines.append('| call expression | 0 |')
lines.append('| attribute chain | 0 |')
lines.append('| subscript | 0 |')
lines.append('| other | 0 |')
lines.append('')
lines.append('Table 1b follows the matched name through imports and '
             'assignments to its definition. This is what separates the 2,241 '
             'from the recorded edges.\n')
lines.append('| Resolved definition form | Edges |')
lines.append('|---|---:|')
for k in ('call', 'function', 'external name', 'unresolved name'):
    lines.append(f"| {FORM_LABEL[k]} | {sum(1 for r in ROWS if r['form'] == k):,} |")
lines.append(f"| **total** | **{len(ROWS):,}** |")
lines.append('')
lines.append('Table 1c cross-tabulates the resolved form with what v2.1 '
             'recorded for the same handler. "Recorded without a provider '
             'name" means the handler has an unnamed provider edge (`""`), '
             'which the corpus count table also counts once per handler.\n')
lines.append('| Resolved form | Recorded under resolved name | Recorded without a name | No provider |')
lines.append('|---|---:|---:|---:|')
for k in ('call', 'function', 'external name', 'unresolved name'):
    sub = [r for r in ROWS if r['form'] == k]
    a = sum(1 for r in sub if r['status'] == 'recorded under resolved name')
    b = sum(1 for r in sub if r['status'] == 'recorded only as unnamed')
    c = sum(1 for r in sub if r['status'] == 'no provider recorded')
    lines.append(f'| {FORM_LABEL[k]} | {a:,} | {b:,} | {c:,} |')
lines.append(f"| **total** | **712** | **1,413** | **116** |")
lines.append('')
lines.append('Reading of the three statuses, mechanised in '
             '`checks4_recon.py`:\n')
lines.append('- **Recorded under resolved name**: v2.1 follows the alias and '
             'records the target under its own qualified name. Example: '
             '`current_principal` is assigned `make_principal_dependency(...)`; '
             'v2.1 records `holon_common.make_principal_dependency`. The L0 '
             'name and the record name differ, so the record does not contain '
             'the bare name.')
lines.append('- **Recorded without a provider name**: v2.1 records an unnamed '
             'provider for the handler, typically because the name is a '
             'module-level `require_permission(...)` / `rate_limit(...)` alias '
             'or a factory parameter that the extractor cannot resolve.')
lines.append('- **No provider recorded**: the handler has no provider edge at '
             'all. These are route functions built inside factories whose '
             'dependency names are factory parameters, or endpoints reached '
             'through `add_api_route` where v2.1 records no provider.')
lines.append('')
lines.append('So of the 2,241: 2,125 are present in v2.1 under another '
             'identity or without a name, and 116 are genuinely absent from '
             'the record.\n')

for form in ('call', 'function', 'external name', 'unresolved name'):
    sub = [r for r in ROWS if r['form'] == form]
    rng = random.Random(4)
    sample = rng.sample(sub, min(10, len(sub)))
    sample.sort(key=lambda r: (r['repo'], r['file'], r['line'], r['name']))
    lines.append(f'### 10 random examples: {FORM_LABEL[form]} '
                 f'({len(sub):,} edges)\n')
    lines.append('| Repo | File:line | Default name | Resolved target | v2.1 status |')
    lines.append('|---|---|---|---|---|')
    for r in sample:
        target = r['resolved'] or r['detail'] or ''
        target = target.replace('|', '\\|')
        lines.append(f"| {r['repo']} | {r['file']}:{r['line']} | "
                     f"`{r['name']}` | `{target}` | {STATUS_LABEL[r['status']]} |")
    lines.append('')

lines.append('## 2. Direct edges and sub-dependencies under one identity\n')
lines.append('The earlier numbers and the ladder numbers use different edge '
             'identities and different form rules. The earlier counts are per '
             '`(handler, provider qualified name)` and use only the extractor '
             'attachment set. The ladder is per `(handler, provider final '
             'name)` and adds the L0 AST bare form to the attachment set.\n')
lines.append('### Earlier rules and counts\n')
lines.append('- Direct (count table, v2.1): edge has one of `default_param`, '
             '`inline_annotated`, `alias_annotated`, `route_decorator`, '
             '`add_api_route` in its qualified-name attachment set. Count '
             '99,422. The checks3 value on the v2.0 handler list is 99,420.')
lines.append('- Sub-dependency (count table): edge has `transitive` in its '
             'qualified-name attachment set, even if another attachment is '
             'also present. Count 69,954.')
lines.append('')
lines.append('### Ladder rules and counts\n')
lines.append('- Direct (L3): edge\'s form set intersects the five direct '
             'forms, where the form set is the union of recorded attachments '
             'and the L0 bare form when the edge name matches a bare default. '
             'Count 108,890; this equals all edges visible at L3, because '
             'L0-L3 add only direct forms.')
lines.append('- Added at L5: edge exists only through the transitive form, '
             'i.e. its form set is `{transitive}`. Count 62,112. Edges with a '
             'transitive form but also another form are already visible at L4 '
             'and are not added again.')
lines.append('')
lines.append('### Difference decomposition\n')
lines.append('| Quantity | Count | Components |')
lines.append('|---|---:|---|')
lines.append(f"| Direct, qualified identity, v2.1 count table | 99,422 | — |")
lines.append(f"| Direct, same attachments, final-name identity | {T['direct_record_atts']:,} | -15 edges collapsed by final name |")
lines.append(f"| + edges whose final name also appears in a bare default | {T['forced_default_union']:,} | bare form unions onto the same edge |")
lines.append(f"| + bare-only AST edges | {T['bare_only_edges']:,} | L0 edges absent from the record |")
lines.append(f"| **Direct, ladder L3** | **{T['direct']:,}** | 99,407 + 7,242 + 2,241 |")
lines.append('')
lines.append(f"| Quantity | Count | Components |")
lines.append('|---|---:|---|')
lines.append('| Sub-dependency, qualified identity, count table | 69,954 | — |')
lines.append(f"| Same transitive-attachment rule, final-name identity | {T['transitive_any']:,} | -145 edges collapsed by final name |")
lines.append(f"| - edges that also carry another form | -{T['transitive_multi_form']:,} | already visible before L5 |")
lines.append(f"| **Added at L5 (ladder L5-L4)** | **{T['transitive_only']:,}** | 69,809 - 7,697 |")
lines.append('')
lines.append('### Single agreed definition\n')
lines.append('Used for every number in this table:\n')
lines.append('1. An edge is one handler and one provider final name. An '
             'unnamed provider counts as one edge per handler. Two providers '
             'with the same final name on one handler are one edge.')
lines.append('2. An edge\'s form set is every attachment the record gives it, '
             'plus the bare default form when the handler AST matches the name '
             'in a bare `Depends`/`Security` default.')
lines.append('3. Direct means the form set intersects {bare default, '
             'module-qualified default, inline Annotated, alias Annotated, '
             'decorator/add_api_route}.')
lines.append('4. Sub-dependency means the form set contains transitive. '
             '"Added at L5" means the form set is exactly {transitive}.')
lines.append('5. A rung shows an edge when any of its forms is enabled; the '
             'rung counts in the table are cumulative.')
lines.append('')
lines.append('| Quantity under the agreed definition | Count |')
lines.append('|---|---:|')
lines.append(f"| All edges at L5 | {T['edges_L5']:,} |")
lines.append(f"| Direct edges (L3 and later) | {T['direct']:,} |")
lines.append(f"| Edges with a transitive form | {T['transitive_any']:,} |")
lines.append(f"| Edges added by the transitive form at L5 | {T['transitive_only']:,} |")
lines.append(f"| Edges added by the decorator/add_api_route form at L3 | 4,135 |")
lines.append('')
lines.append('The direct total at L3 (108,890) and the earlier direct total '
             '(99,420) therefore describe different quantities: 99,420 counts '
             'recorded qualified edges with a direct attachment; 108,890 adds '
             '7,242 edges whose bare name coincides with another edge and 2,241 '
             'bare-only AST edges, after collapsing 15 edges by final name. '
             'The sub-dependency total (62,112 versus 69,954) differs for the '
             'same identity reason plus the 7,697 transitive edges that were '
             'already visible through another form before L5.')

(BASE / 'checks4.md').write_text('\n'.join(lines) + '\n')
print('wrote', BASE / 'checks4.md', len(lines), 'lines')
