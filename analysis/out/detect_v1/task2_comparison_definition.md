# Task 2 comparison definition (written before results)

The pass rule is frozen in `task2_passrule.md`. This note fixes the join key
used for the rule-versus-alias-aware comparison; it does not change the 10%
threshold.

- **Rule-side site:** one matched declaration occurrence, with repo, file, line,
  context function, parameter (where available), and provider.
- **Alias-aware side:** one unique `(repo, handler file, handler name,
  provider)` pair. The alias-aware pass starts from route-handler dependency
  records and does not carry a parameter/line for every alias expansion.
- **Comparison key:** `(repo, handler file, handler name, provider)`. A rule
  site is treated as found if any rule site in the same handler has the same
  provider. Line and parameter are retained in the rule site tables but are not
  used as the join key.
- **Missed site:** an alias-aware `(repo, handler, provider)` pair with no
  matching rule site.
- **Missed handler:** an alias-aware handler with no matched rule site at all.
- **Missed repo:** an alias-aware repo with no matched rule site at all.
- `<empty>` and `...` are not counted as providers on either side.

All counts are mechanical; no human has checked them.
