# Task 3 pass rule — protocol deviation

**Written after the first Task 3 form table, not before the run.** This is a
protocol deviation and is recorded here rather than hidden. The rule below is
the rule that was applied; it was not available to the run in advance.

## Rule used

- Every alias-aware site must receive exactly one form.
- Form order is fixed: app-level, router-level, `Security`, alias-resolved
  `Annotated`, inline `Annotated`, default-parameter, bare class,
  unresolved/other.
- The taxonomy passes if 100% of sites are assigned and `unresolved/other` is
  ≤5.0% of all sites.
- Report multi-form overlaps descriptively.
- All numbers are mechanical.

## Result

`unresolved/other` is 92/109,742 = 0.08%. The coverage criterion passes, but the
pass rule was not frozen before the run.
