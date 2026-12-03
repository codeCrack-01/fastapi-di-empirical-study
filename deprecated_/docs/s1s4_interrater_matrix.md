# S1-S4 kit — inter-rater agreement matrix (finalized)

Four raters over the 280-repo kit. Cell = **po / Cohen κ / Gwet AC1** (n = co-rated repos, listwise `{S1,S2,S3,S4}`).

- **Zain** — human, kit workbook (42 `unclear`).
- **Yahya** — human reference (13 `-`/blank).
- **Hassan Tayyab** — our third reviewer; the code-only scan (`analysis/ai_review_scan.py`), independent of every human label and of the parser.
- **AST parser v0.5** — the broad-S3-vocabulary extractor (`corpus/reports_v0.5`). *The raters were shown the older pinned v0.4 label in the kit's machine sheet, not v0.5.*

## Pooled matrix (280-repo kit)

| rater | Zain | Yahya | Hassan Tayyab | AST parser v0.5 |
|---|---|---|---|---|
| **Zain** | — | 0.978 / 0.9475 / 0.9750  (n=232) | 0.874 / 0.7063 / 0.8533  (n=238) | 0.891 / 0.7488 / 0.8725  (n=238) |
| **Yahya** | 0.978 / 0.9475 / 0.9750  (n=232) | — | 0.854 / 0.6734 / 0.8289  (n=267) | 0.873 / 0.7175 / 0.8505  (n=267) |
| **Hassan Tayyab** | 0.874 / 0.7063 / 0.8533  (n=238) | 0.854 / 0.6734 / 0.8289  (n=267) | — | 0.950 / 0.8868 / 0.9414  (n=280) |
| **AST parser v0.5** | 0.891 / 0.7488 / 0.8725  (n=238) | 0.873 / 0.7175 / 0.8505  (n=267) | 0.950 / 0.8868 / 0.9414  (n=280) | — |

## Per arm

### Arm 1 (zero-DI frame, n≤80)

| rater | Zain | Yahya | Hassan Tayyab | AST parser v0.5 |
|---|---|---|---|---|
| **Zain** | — | 0.941 / -0.0303 / 0.9400  (n=68) | 0.574 / 0.0343 / 0.5139  (n=68) | 0.618 / 0.0454 / 0.5700  (n=68) |
| **Yahya** | 0.941 / -0.0303 / 0.9400  (n=68) | — | 0.532 / -0.0003 / 0.4636  (n=79) | 0.582 / 0.0057 / 0.5284  (n=79) |
| **Hassan Tayyab** | 0.574 / 0.0343 / 0.5139  (n=68) | 0.532 / -0.0003 / 0.4636  (n=79) | — | 0.838 / 0.6814 / 0.8043  (n=80) |
| **AST parser v0.5** | 0.618 / 0.0454 / 0.5700  (n=68) | 0.582 / 0.0057 / 0.5284  (n=79) | 0.838 / 0.6814 / 0.8043  (n=80) | — |

### Arm 2b (has-DI frame, n≤200)

| rater | Zain | Yahya | Hassan Tayyab | AST parser v0.5 |
|---|---|---|---|---|
| **Zain** | — | 0.994 / 0.0000 / 0.9939  (n=164) | 0.994 / 0.0000 / 0.9941  (n=170) | 1.000 / undef / 1.0000  (n=170) |
| **Yahya** | 0.994 / 0.0000 / 0.9939  (n=164) | — | 0.989 / -0.0027 / 0.9893  (n=188) | 0.995 / 0.0000 / 0.9947  (n=188) |
| **Hassan Tayyab** | 0.994 / 0.0000 / 0.9941  (n=170) | 0.989 / -0.0027 / 0.9893  (n=188) | — | 0.995 / 0.0000 / 0.9950  (n=200) |
| **AST parser v0.5** | 1.000 / undef / 1.0000  (n=170) | 0.995 / 0.0000 / 0.9947  (n=188) | 0.995 / 0.0000 / 0.9950  (n=200) | — |

> Arm 2b κ is degenerate (`pe≈1`: nearly every repo is S2 for every rater). Read **AC1** there.

## Binary sensitivity `{none=S1, DI=S2/S3/S4}`

| pair | n | po | Cohen κ | Gwet AC1 |
|---|---|---|---|---|
| Zain vs Yahya | 232 | 0.9828 | 0.9576 | 0.9709 |
| Hassan Tayyab vs Zain | 238 | 0.8866 | 0.6761 | 0.8271 |
| Hassan Tayyab vs Yahya | 267 | 0.8652 | 0.6218 | 0.7931 |
| AST parser v0.5 vs Zain | 238 | 0.8992 | 0.7167 | 0.8447 |
| AST parser v0.5 vs Yahya | 267 | 0.8801 | 0.6697 | 0.8137 |
| AST parser v0.5 vs Hassan Tayyab | 280 | 0.9571 | 0.8440 | 0.9409 |

## Reading

- The two **humans agree with each other** (po 0.978 / κ 0.948 / AC1 0.975) and with the **old v0.4 label** ≈ 0.99.
- **Hassan Tayyab and the v0.5 parser are in the other camp**: Hassan-vs-v0.5 ≈ 0.95, because both detect the **manual-wiring (S3)** rows that the humans scored S1.
- So the disagreement is the **S3 boundary**, not the framework-DI rows: on Arm 2b everyone is at ceiling (AC1 ≈ 0.99). The lower pooled human-vs-Hassan numbers are the S3 gap, not a failure to reproduce the humans.

## Distributions

| rater | S1 | S2 | S3 | S4 | unclear / – |
|---|---|---|---|---|---|
| Zain | 66 | 172 | 0 | 0 | 42 |
| Yahya | 77 | 189 | 0 | 1 | 13 |
| Hassan Tayyab | 44 | 203 | 33 | 0 | 0 |
| AST parser v0.5 | 48 | 200 | 32 | 0 | 0 |

## Artifacts

| artifact | path |
|---|---|
| Hassan-filled kit | `review_results/peer_review_kit_hassan/S1S4_280.xlsx` |
| Hassan labels (source) | `analysis/out/ai_review_scan.csv` |
| Computation | `analysis/evaluate_s1s4_reviewers.py` |
| Numbers | `analysis/out/s1s4_interrater_matrix.json` |
| Rubric | `docs/s1s4_reviewer_rubric.md` |
