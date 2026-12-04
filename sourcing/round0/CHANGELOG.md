# Change log — Round 0 freeze

**Date:** 2026-12-04
**Done by:** assistant, on Rater A's instruction; A adjudicated all 20 rows
**Scope:** freeze Round 0 into an instrument and prepare Rater B's packet

## 1. Codebook

- `round0/codebook_v1.md` written and frozen as **v1.0**.
- Six codes: `composition`, `scope`, `sync_async`, `injection`, `security`,
  `performance`. `testing` is a flag only.
- Round 0's five contested calls are recorded as settled rulings in §6, so
  they are not re-argued per thread.
- Provenance and the disclosure wording are in §7.
- SHA-256: `15b1aa5e36757051f833a8cca278f57558d799c8da07f74a03fc57dd50576e60`

The earlier draft (`CODEBOOK_draft.md`) and `REVIEW.md` are kept as the audit
trail. **Do not hand either to Rater B** — the packet has the frozen v1.0 only.

## 2. Coding sheet A

- Rows 1–20 (`round = 0`) filled from `round0/coding_draft.csv`.
- Rows 21–60 left blank, as they must be until Round 1.
- Unrelated rows carry `related = 0` and nothing else, `notes` included, per
  README §5. The justification for those rows lives in
  `handoff_raterB/round0_A_codes.csv`, not in the official sheet.
- `coding_sheet_A.csv` SHA-256: `3f4923d2b00eee8c2e1989b39b206be2ef61b9e0f92b4a54d38ceaf5a6d66d51`
- `coding_sheet_B.csv` is unchanged and still blank:
  `c180659f71625e15f4db8342422b6e0232e1fe65e244d74ef5e0511841e6abc2`

Blank originals were copied to `archive/blank_sheets_2026-12-04/` before
editing.

### Two consequences to record

1. **README §12's sheet hash is now stale for A.** It lists one hash for
   `coding_sheet_A.csv = coding_sheet_B.csv`. They are identical only while
   both are blank. Update the table, or add a line saying the hash is the
   blank-kit value.
2. **`check_kit.py` will now report one failure**: "sheet A has no pre-coded
   labels". That check validates the shipped blank kit. It is expected to fail
   after coding begins; run it before coding, not after, and note this in the
   methods.

## 3. Rater B packet

`handoff_raterB/` contains only what B needs for Round 0:

| File | Note |
|---|---|
| `README.md` | task, rules, provenance, what to return |
| `codebook_v1.md` | frozen v1.0 |
| `threads_round0.jsonl` | the 20 Round 0 threads only |
| `round0_A_codes.csv` | A's 20 calls with the supporting sentence |
| `B_proposals.md` | pre-filled review form |

Deliberately **not** included: the other 40 threads, B's blank sheet, the
draft codebook, the review sheet, and anything about the LLM pass beyond the
provenance line. B should not see Round 1 threads before the codebook is
frozen.

## 4. Still open before Round 1

- Decide what kappa is computed on: `unrelated` as a seventh category, or
  restrict to threads both raters call related. Recommend the former, with
  gate agreement reported separately. Write the choice down before seeing
  Round 1 labels.
- Update README §12's sheet hash and the "no pre-coded labels" check note.
- Resolve B's proposals, freeze v1.1, hash it, then code Round 1.
