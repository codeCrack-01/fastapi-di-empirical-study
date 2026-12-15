# Revision audit — 14 Dec 2026

Four questions about claims that survived (or did not survive) the revision.
Nothing here ran the analyzer over an app, changed a frozen file, or touched the
extractor classifier. Every file reads recorded outputs and the app copies.

| File | Question | Answer in one line |
|---|---|---|
| `T1_provider_bodies.md` + `t1_missed_pairs.csv` | What do the 302 missed route-provider pairs do? | 13 definitions explain all 302; 259 (85.8%) are auth checks. |
| `T2_verify_jwt.md` | Where is `verify_jwt`, how do routes reach it, what stops the analyzer? | `src/api/auth.py:211`; 60 routes via a returned closure; `provider_from_expr` drops local function callees to an empty name. |
| `T3_manual_di_rule.md` | Exact rule for a manual wiring site, plus examples | 7 ordered conditions; exactly 4 sites exist in the 3,584-repo set. |
| `T4_provenance.md` | Which commit produced each v0.5 number? | Labels at `b18414d`, summary at `4ccbaa6`, strategy/phase-2 at `1eb7223`; the report inputs are untracked. |

Reproduce `T1` with `python3 t1_provider_bodies.py` (needs the recorded
`analysis/out/unseen` outputs and the app copies under
`/home/zain_khan/Documents/fastapi/unseen/apps`).

Headline findings that affect the paper:

1. The misses are not a long tail. Thirteen definitions explain 302 pairs, and
   the same factory-returns-a-closure shape explains 107 of them plus the 60
   `verify_jwt` misses in T2.
2. `corpus/reports_v0.4/` is not a v0.4 run; it is schema 0.2 / extractor 0.2.1.
   The checked-in `extractor/config.py` also still says 0.2.1 while every v0.5
   output says 0.5.0.
3. The v0.5 labels cannot be regenerated from the repository: the 2,179 input
   reports and the 3,584 cloned repositories are untracked.
4. Only 4 manual wiring sites exist in the whole repository set under the
   `manual_di.py` rule, so that pass cannot carry an S3 claim. The S3 rows in
   `s3_evidence_v0.5.csv` come mostly from `constructor_injection` (2,629 of
   2,841), which is produced by the separate `extractor/manual_di_forms.py`
   scanner, not by `manual_di.py`.
