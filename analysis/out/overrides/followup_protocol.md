# Follow-up protocol: distribution, duplicates, keys, failures

Rules fixed before counting. Counts only; no code content is read or
summarised beyond matching. Population and test-file/override definitions are
those of `analysis/out/overrides/protocol.md`.

## 1. Distribution

Per-repo `override_sites_test` from `per_repo.csv`: median, p75, p90, maximum,
and the top 10 repos by count (name and count). Percentiles use the nearest-rank
definition; ties in the top 10 are broken by repo name.

## 2. Duplicate test files

Each test file with at least one override site is normalised by tokenising the
source and concatenating token strings while dropping `COMMENT`, `NL`,
`NEWLINE`, `INDENT`, `DEDENT`, `ENCODING` and `ENDMARKER`. If tokenising fails,
the fallback removes `#` to end of line and all whitespace. The SHA-256 of the
normalised bytes is the file hash.

- "Files identical across two or more repos": count of override-containing test
  files whose hash appears in at least two distinct repos.
- Top 10 hashes by number of distinct repos (ties by hash string).

## 3. Unique repos

A repo is unique when at least one of its override-containing test files has a
hash that appears in no other repo. Report overall and per star band.

## 4. Override keys

Subscript-key sites: item assignments and `del` targets of the form
`x.dependency_overrides[k]`. Each key is classified as plain name, attribute
(`a.b`), or other. For plain names and attributes, the final name is the
identifier or attribute. "Has a function definition" means a `def` or
`async def` with that name anywhere in the same repo (non-skipped paths).

## 5. Parse failures

Re-parse every non-skipped `.py` file. Count failures in test files, failures
in repos with at least one override site (test or outside), and the top three
`SyntaxError` messages.

## 6. Sites outside test files

For the override sites outside test files, classify each site by its file:
fixture-like when the basename contains `conftest` or `fixture`, or when a
directory component is `fixtures` or `fixture`; otherwise application code.
These files are outside the test-file rule by construction.

## Decision rule

GO stands if repos with a unique override-containing test file number at least
200 overall and at least one is present in every star band. 80-199 is a
discussion. Below 80 the GO is withdrawn. No recommendation beyond that.
