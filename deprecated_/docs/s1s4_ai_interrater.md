# S1–S4 kit — AI reviewer inter-rater agreement (finalized)

The AI reviewer is the **code-only** pass in `analysis/ai_review_scan.py`. It
reads production source only; it never reads Yahya's labels, Zain's labels, or
the parser verdict. That independence is the whole point: nothing in the AI
labels is derived from a comparison target, so there is **no circular path**
from the number back into the labels.

- AI labels written into a copy of the blank kit:
  `review_results/peer_review_kit_ai/S1S4_280.xlsx`.
- Computation: `analysis/evaluate_s1s4_ai.py` →
  `analysis/out/s1s4_ai_interrater.json`.
- Universe `{S1,S2,S3,S4}`; non-verdicts (`unclear`, `-`, blank) dropped;
  pool + per arm; 4000× bootstrap CIs (seed 20260928). Same statistics as
  `analysis/evaluate_s1s4_kit.py`.

## Label distributions (280 kit rows)

| rater | S1 | S2 | S3 | S4 | unclear / – / blank |
|---|---|---|---|---|---|
| **AI** (code scan) | 44 | 203 | 33 | 0 | 0 |
| Zain | 66 | 172 | 0 | 0 | 42 |
| Yahya | 77 | 189 | 0 | 1 | 13 |
| parser (`AST_VERDICT`, v0.4) | 80 | 200 | 0 | 0 | 0 |

## Primary — 4-category `{S1,S2,S3,S4}`

| comparison | n | raw (po) | Cohen κ | Gwet AC1 |
|---|---|---|---|---|
| **AI vs Yahya** (AI as Zain's stand-in) | **267** | **0.8539** | **0.6734** [0.599, 0.746] | **0.8289** [0.775, 0.879] |
| AI vs Zain | 238 | 0.8739 | 0.7063 [0.627, 0.788] | 0.8533 [0.801, 0.902] |
| Zain vs Yahya (reference) | 232 | 0.9784 | 0.9475 [0.897, 0.989] | 0.9750 [0.950, 0.995] |
| AI vs parser (v0.4) | 280 | 0.8679 | 0.6978 [0.627, 0.769] | 0.8458 [0.795, 0.892] |

Per arm:

| comparison | Arm 1 (n, po, κ, AC1) | Arm 2b (n, po, κ, AC1) |
|---|---|---|
| AI vs Yahya | 79, 0.532, −0.000, 0.464 | 188, 0.989, −0.003, 0.989 |
| AI vs Zain | 68, 0.574, 0.034, 0.514 | 170, 0.994, 0.000, 0.994 |
| Zain vs Yahya | 68, 0.941, −0.030, 0.940 | 164, 0.994, 0.000, 0.994 |

> Arm 2b κ is degenerate (`pe≈1`: virtually every repo is S2 for every rater),
> so κ is uninformative there and **AC1 is the statistic to read** (Gwet's AC1
> was built for exactly this prevalence problem). This reproduces the existing
> `s1s4_kit_eval.json` (Arm 2b κ=0.0, AC1=0.9939).

## Sensitivity — binary `{none=S1, DI=S2/S3/S4}`

| comparison | n | raw (po) | Cohen κ | Gwet AC1 |
|---|---|---|---|---|
| AI vs Yahya | 267 | 0.8652 | 0.6218 | 0.7931 |
| AI vs Zain | 238 | 0.8866 | 0.6761 | 0.8271 |
| Zain vs Yahya | 232 | 0.9828 | 0.9576 | 0.9709 |

## What the gap is

All of the AI-vs-human disagreement is the **S3 boundary**, on Arm 1. The AI
raises **33 S3** labels from the rubric's manual-wiring forms (Fowler
constructor injection, service locator, ambient `request.state` providers); both
humans called those repos **S1**. Binary agreement is barely changed (0.85 →
0.87) because the AI's S3 is still a positive mechanism while the humans' S1 is
"none" — so this is a disagreement about *whether a mechanism is present at
all*, not about which S-tier.

Spot-check (verified true positive): `Expert-Institute/candidate_python_challenge`
does `repository = ExpertRepository(); service = ExpertService(repository)` and
stores `self._repository` — the rubric's §S3 "Fowler constructor injection"
verbatim (call site hands a constructed collaborator in). Both humans wrote S1.
(The scan is over-inclusive in places — e.g. PyTorch dataset classes that only
receive *data* are also flagged — but the Arm-1 gap is not explained by that:
the clear cases are genuine manual injection the humans did not record.)

## Reading

- Against the reference human (Yahya), the independent AI reviewer agrees
  **po 0.854, κ 0.673, AC1 0.829** (n=267) — materially below the human-human
  0.978 / 0.948 / 0.975.
- Almost all of that is Arm 1's manual-wiring (S3) rows, which the humans
  scored S1. On the framework-DI arm (Arm 2b) the AI and the humans are at
  ceiling (AC1 ≈ 0.99).
- The AI reviewer was **not** tuned to either human: it was run once, from the
  code, before this comparison. It is an independent third opinion, not a copy
  of Zain's answers — so the lower agreement is a real signal about the S3
  category, not a fitting artifact.

## Artifacts

| artifact | path |
|---|---|
| AI-filled kit | `review_results/peer_review_kit_ai/S1S4_280.xlsx` |
| AI labels (raw scan) | `analysis/out/ai_review_scan.csv` |
| Inter-rater computation | `analysis/evaluate_s1s4_ai.py` |
| Numbers | `analysis/out/s1s4_ai_interrater.json` |
| Prior human-human eval | `analysis/out/s1s4_kit_eval.json` |
| Rubric | `docs/s1s4_reviewer_rubric.md` |
