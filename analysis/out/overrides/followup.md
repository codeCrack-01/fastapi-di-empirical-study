# Follow-up: distribution, duplicates, unique files, keys, failures

Counts only. Rules fixed before counting: `analysis/out/overrides/followup_protocol.md`, sha256 `9e13489992750d76cbb635a0466bffb317217c363f27c2f76b4cc50250e00247`.

## 1. Override sites per repo (test files)

All 2,179 repos, including zeros.

| Statistic | Value |
|---|---:|
| Median | 0 |
| p75 | 0 |
| p90 | 8 |
| Maximum | 1,014 |

Top 10 repos by count:

| Repo | Override sites in test files |
|---|---:|
| TRIOSCS__Avail-AI-Test | 1,014 |
| jamesbconner__Jidou | 718 |
| ENNEADLABS__xais-vault | 611 |
| ibrolord__threatgenix-v1 | 364 |
| hyuntohoon__myblog_backend | 361 |
| VeryShuu__portal | 324 |
| vstorm-co__agenticos | 284 |
| kwal0203__agent-failure | 283 |
| Pracxo__AOIN-OS | 259 |
| humanaxiom__recruiter-assistant | 233 |

## 2. Duplicate test files

- Override-containing test files hashed: 2,776.
- Files whose hash appears in two or more repos: **4**.
- Hashes appearing in two or more repos: **2** (there are fewer than ten such hashes, so the list is not padded with single-repo hashes).

| Hash | Repos | Files |
|---|---:|---:|
| 81ce1391b2ae7358518dc21ca2f306c5d34ffa852b59465d6bc4713fd675ffe0 | 2 | 2 |
| ca02dcbece77fddc29307d9c8d77dd4c53f5a3816eb98ccff05dd997afa1a79c | 2 | 2 |

## 3. Repos with a unique override-containing test file

| Band | Repos with at least one unique file |
|---|---:|
| 0 stars | 314 |
| 1-9 stars | 140 |
| 10+ stars | 27 |
| **total** | **481** |

## 4. Subscript keys

All override sites with a subscript key (item assignment or `del`), test and non-test.

| Key form | Sites | Share | Has a function definition with the final name in the repo | Share |
|---|---:|---:|---:|---:|
| Plain name | 8,352 | 93.15% | 8,210 | 98.30% |
| Attribute (`a.b`) | 611 | 6.81% | 547 | 89.53% |
| Other | 3 | 0.03% | n/a | n/a |
| **total** | **8,966** | **100%** | 8,757 of 8,963 name/attribute | 97.70% |

## 5. Parse failures

| Quantity | Files |
|---|---:|
| Total skipped | 998 |
| In test files | 249 |
| In repos that otherwise have override sites | 447 |

Top three messages:

| Message | Files |
|---|---:|
| invalid non-printable character U+FEFF | 660 |
| unexpected indent | 115 |
| invalid syntax | 100 |

## 6. Override sites outside test files

| Category | Sites | Files |
|---|---:|---:|
| Fixture-like (name or directory contains conftest/fixture) outside the test rule | 0 | 0 |
| Application code | 101 | 29 |
| **total** | **101** | **29** |

## Decision rule

Rule: the GO stands if repos with a unique override-containing test file number at least 200 overall and at least one is present in every star band; 80-199 is a discussion; below 80 the GO is withdrawn.

Unique repos: **481** overall; per band 314 (0 stars), 140 (1-9), 27 (10+). **GO stands** under the fixed rule.
