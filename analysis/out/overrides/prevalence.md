# Prevalence of dependency_overrides in tests

Counts only. Protocol and decision rule fixed before counting: `analysis/out/overrides/protocol.md`, sha256 `f9a56aaba3abbf708867a885ff43ac2969b2c4af2da9b35acba6cd532d5829c7`.

Population: 2,179 corpus repos. Vendored/generated paths skipped. Test-file and override/reset definitions are in the protocol. 998 files across the population failed to parse and were skipped.

| Band | Repos | With test files | >=1 override in tests | >=3 overrides in tests | Override sites in tests | Override sites outside tests | Overrides set, no reset in tests |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 stars | 1491 | 1194 | 316 | 210 | 8,338 | 28 | 84 |
| 1-9 stars | 567 | 489 | 140 | 111 | 4,235 | 69 | 32 |
| 10+ stars | 121 | 107 | 27 | 20 | 397 | 4 | 9 |
| **total** | 2179 | 1790 | 483 | 341 | 12,970 | 101 | 125 |

## Decision rule

Rule: go if at least 200 repos have an override site in test files and every star band has at least one; stop below 80; discuss between 80 and 199.

Repos with at least one override site in test files: **483**. Per band: 0 stars 316, 1-9 stars 140, 10+ stars 27.

**Decision: GO** under the fixed rule.
