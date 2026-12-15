# Pilot 20: sampling protocol

Written before the draw. Counts only; no code is read beyond what the output
columns need.

## Frame

The 481 repos from the follow-up that have at least one override-containing
test file whose normalised hash appears in no other repo. Hashing and test-file
definitions are identical to `followup_protocol.md` (tokenise, drop comments
and whitespace, SHA-256). Files that fail to parse stay excluded.

## Candidate sites

A candidate is an `ast.Assign` (plain `=`, not annotated or augmented) with a
target `x.dependency_overrides[key] = value`, where the target is a `Subscript`
whose value is an `Attribute` with attribute name `dependency_overrides`, and
the file is a test file (same rule as above) in a frame repo. One assignment
node counts once even if it has several targets.

Candidates are not restricted to the unique-hash file; the frame is repo-level.
(The follow-up found only 4 cross-repo duplicate files, so this choice has
little effect.)

## Draw

- Star bands: 0, 1-9, 10+ (manifest `stars_gh`).
- Quotas: 8, 8, 4; total 20.
- At most 2 sites per repo across the whole draw.
- Candidates per band are sorted by `(repo, file, line, key_text, value_text)`.
- One `random.Random(7)` instance is used. Bands are processed in the order
  0, 1-9, 10+, each shuffled with that instance; candidates are accepted while
  the repo has fewer than 2 selected sites, until the quota or the band's
  candidates are exhausted.
- An underfilled band is reported as its actual count; no substitution.

## Output columns

Per selected site:
- `repo`, `file`, `line` (assignment line), `band` (`0`, `1-9`, `10+`).
- `key_text`, `value_text`: `ast.unparse` of the subscript key and assigned
  value.
- `test_function`: name of the innermost enclosing `def`/`async def`, or
  `<module>`.
- `def_location`: if the key is a plain name or an attribute, its final name is
  the identifier/attribute. Look for `def`/`async def` with that name anywhere
  in the same repo (non-skipped paths): exactly one -> `file:line`; more than
  one -> `several`; none, or the key is not a name/attribute -> `none`.
- `reset_line`: first line in the same file with a reset site on
  `dependency_overrides` (`.clear()`, `.pop(...)`, `del`, or whole assignment
  to `{}` or `dict()`), else `none`.

## Reporting

Only the row count per band is reported.
