# Audit: `Writeup_MSR_Formatted.md` vs. actual findings

**Date:** 2026-10-27
**Source audited:** `Writeup_MSR_Formatted.md` / `Writeup.pdf` (8 pp., MSR-formatted)
**Authoritative findings:** `docs/results_consolidated.md` (compiled 2026-10-13), `docs/peer_review_results.md`, `docs/c1c4_construct_results.md`, `docs/tier2_real_world_replacement_benchmark.md`, `corpus/manifest.json`
**Target venue:** EASE 2027 (Empirical Assessment and Evaluation in Software Engineering)

---

## 1. Executive summary

`Writeup_MSR_Formatted.md` is **substantially aligned** with the final corrected
results on the headline numbers (S1–S4 prevalence, Tier-1 480-cell benchmark,
Tier-2 real-world p99 tables, C1–C4 construct evaluation). It is **not** a bad
paper numerically, but it has **five real defects** that must be fixed before
submission, plus a set of **omissions** relative to the actual findings that a
EASE reviewer will notice.

**Defects (must fix):**

1. **Manual-review counts are internally inconsistent and overstated** (§1.4 says
   280 labelled repos; §2.3 says 327). The real both-human figure is **232** of
   **327** total (with 42/13 imputed cells); headline κ = 0.9475 / AC1 = 0.9750
   applies only to those 232.
2. **Filtering description is incomplete** — lists E1–E3 only; the accepted
   corpus (2,179) is the result of **E1–E4**, with E4 (≥ 2 distinct production
   files importing FastAPI) removing 1,281 repositories. The current text folds
   E1 and E4 into one rule.
3. **Construct counts are one revision behind** (v0.3 instead of v0.4): C1
   1,371 → **1,372** repos / 98,243 → **98,270** sites; C4 759 → **762**
   repos / 1,003 → **1,006** sites.
4. **Topic-search overlap is misstated** ("only two of the 1,000 overlapped");
   the measured overlap is **0.44%** (~4–5 of 1,000), not 0.2%.
5. **Typo / misattribution**: "Martin **Howler**'s check" → Martin **Fowler**;
   "(S1, S4)" → "(S1–S4)"; and the rate description "200 to 1,200 req/s"
   conflates the S1–S4 graded band (600–900) with the C1–C4 ladder (700–1,200)
   and the 200 req/s drift references.

**Omissions a reviewer will ask about:**

- No dependency-graph complexity results (RQ3 in the actual study: 1,338
  non-empty graphs, 62,200 function nodes, 88,198 edges, median max depth 2,
  708 hubs, top hub `get_db` with 24,014 dependents).
- No size/covariate analysis (Pearson r = +0.584 between
  `files_importing_fastapi` and core-construct count; S1 drops from 62.7% in Q1
  to 9.3% in Q4).
- No ecological C1–C4 group mapping (c0_none … ady) and the fact that pure C3 /
  pure C4 do not exist in the wild.
- No work-equivalence gate (one pooled-connection lease per request, byte-identical
  responses) that underwrites the benchmark comparison.
- No residual caveat (s4_container ~4–5% lower CPU than s1_direct, unexplained).
- The 402-repository LaTeX paper in `paper/` is a **stale, superseded** version
  (402 repos, "5,009" candidates) and must not be mixed into the EASE
  submission.

---

## 2. Verified accurate (no change needed)

| Claim in MSR writeup | Authoritative source |
|---|---|
| S1 758 (34.8%), S2 1,369 (62.8%), S3 45 (2.1%), S4 7 (0.3%), n = 2,179 | `results_consolidated.md` §2 |
| C1 1,371 repos (62.9%), 98,243 sites; C2 104 (4.8%), 620; C3 384 (17.6%), 12,478; C4 759 (34.8%), 1,003 | `results.md` §3 (v0.3; see defect 3) |
| Tier-1: 480 cells, 0 failed, 0 window errors, fidelity median 0.9999, range 0.9847–1.0026, all ≥ 0.98 | `results_consolidated.md` §6 + `cells.csv` |
| Tier-1 p99 table (sync/async × 600–900) | `results_consolidated.md` §6 |
| C1–C4 p99 table (700–1,200) and fidelity onsets | `docs/c1c4_construct_results.md` §6 |
| Tier-2 p99 tables (ciiceronee / vstorm / jhk / azure) and 0.619–1.000 fidelity | `docs/tier2_real_world_replacement_benchmark.md` §2 |
| Parser validation: 97.84% / κ 0.9475 / AC1 0.9750; AST 91.13% / κ 0.8064 / AC1 0.8954; confusion matrix | `docs/peer_review_results.md` §A–C |
| 5,000 candidates, 224 clone failures, 2,179 accepted | `corpus/manifest.json`, `results_consolidated.md` §1 |

---

## 3. Discrepancy table (must fix)

| ID | Location | Paper says | Actual finding | Severity |
|---|---|---|---|---|
| D1 | §1.4 Methodology | "two of the authors independently labelled **280** repositories" | 232 both-human rows of 327 total; 42 (Zain) / 13 (Yahya) imputed cells | High |
| D2 | §2.3 Results | "327 repositories for which both independently assigned labels" | Same 327 includes imputed/extrapolated cells; only 232 are both-human | High |
| D3 | §1.2 / §1.3 | Eligibility E1–E3 only; E1 = "FastAPI imported in > 1 Python file(s)" | Four rules E1–E4; E4 (≥ 2 distinct production files import FastAPI) removes 1,281 repos | High |
| D4 | §2.1 / §2.2 | C1 1,371 repos / 98,243 sites; C4 759 repos / 1,003 sites | v0.4: C1 1,372 / 98,270; C4 762 / 1,006 | Medium |
| D5 | §1.1 | "only **two** of the 1,000 repositories overlapped" | 0.44% overlap (~4–5 of 1,000) | Medium |
| D6 | §1.3 | "Martin **Howler**'s check" | Martin Fowler | Low |
| D7 | §2.3 | "Across the four … categories (**S1, S4**)" | S1–S4 | Low |
| D8 | §1.5 | "incrementally increasing … from **200 to 1,200** req/s" | S1–S4 graded band 600–900; C1–C4 ladder 700–1,200; drift refs at 200 | Medium |
| D9 | §2.4 | "C1 and C3 did not differ significantly (p = 1.00) at 700, 900 requests/s" | Exact-p = 1.00 at 700/800/900 (sync); statement is a subset, not wrong but incomplete | Low |
| D10 | §3.2 | "dependency-injector … produced **lower** p99 than … direct resolution" | Paired tests: s4_container vs s1 inconclusive vs 10% margin (p99 8.66 vs 9.34 ms @900); CPU residual 4–5% lower is unexplained | Medium |

---

## 4. Omissions vs. actual findings (add for EASE'27)

These are not errors in the MSR paper, but EASE reviewers (empirical-evaluation
venue) will expect them to be addressed or at least scoped:

1. **Dependency-graph complexity (RQ3 of the actual study).** 1,338 / 2,179
   repos yielded non-empty graphs: 62,200 function nodes, 2,682 class nodes,
   88,198 edges, median max depth 2 (max 7), 708 hubs (≥ 10 repos),
   largest hub `get_db` = 24,014 dependents. The MSR paper does not report graph
   structure at all.
2. **Size/covariate analysis.** Core-DI usage rises from 34.7% (Q1, 2–3
   importing files) to 88.9% (Q4, 13–493 files); S1 falls 62.7% → 9.3%;
   Pearson r(files_importing_fastapi, core-construct count) = +0.584
   (Spearman ρ = +0.616). The binary "has any core construct" form gives only
   r = +0.224 — a reporting trap.
3. **Ecological C1–C4 groups.** Pure C3 (n = 0) and pure C4 (n = 0) do not
   exist in the corpus; C3/C4 only appear mixed with C1 (groups `dy`, `ad`,
   `ady`). The controlled arms are constructed constructs; this must be
   disclosed (the C1–C4 doc already does).
4. **Work-equivalence gate.** Every arm leases exactly one pooled connection per
   request, runs identical SQL, and returns byte-identical bodies. This is the
   precondition for the DI comparison and should be stated as a validity gate.
5. **Residual caveat.** s4_container CPU is ~4–5% below s1_direct in the
   corrected run, unchanged by the lease fix and not reproducible in-process
   (+1.2%). It is unexplained and must not be claimed as a container speedup.
6. **Tier-2 is PRELIMINARY by protocol** (K3/K5 reps, min–max only, single box).
   The MSR paper calls it a completed benchmark; EASE reviewers will want the
   preliminary status stated and the replication plan.
7. **S4 is narrow by design** (7 repos, all `api` grade, none `wired`; 5
   `dependency_injector` + 2 `dishka`). Generalising S4 prevalence is unsafe.
8. **No commit SHA for the corrected Tier-1 run** (working-tree changes) and a
   config-hash discrepancy (box `04b60fe9…` vs local `3f916cd9…`). Provenance
   gap that should be disclosed under threats.

---

## 5. Recommendations for the EASE'27 submission

1. **Re-baseline on v0.4 numbers** (D4) and the E1–E4 funnel (D3); drop the
   402-repo `paper/` tree from the submission.
2. **Fix the manual-review paragraph** (D1/D2) to report 232 both-human rows,
   327 total with imputed cells, and the inflated all-327 figures only as a
   continuity footnote.
3. **Split the rate description** (D8) into three clearly labelled bands:
   S1–S4 graded 600–900, C1–C4 700–1,200, drift references 200.
4. **Add a graph-complexity subsection** (or a second RQ) so the paper matches
   what was actually measured; otherwise scope the RQs to prevalence +
   performance only and say so.
5. **Disclose Tier-2 preliminary status and the provenance gaps** (items 6, 8
   above) in Threats to Validity.
6. **State the work-equivalence gate** and the unexplained CPU residual
   (items 4, 5) explicitly.
7. **Venue/format:** EASE 2027 proceedings are ACM ICPS (sigconf). The MSR
   two-column layout is close but check page limits, anonymisation, and the
   required artefact-appendix / data-availability statement. Confirm the exact
   EASE'27 CFP (deadlines, format, open-science badge) before finalising.

---

## 6. Bottom line

`Writeup_MSR_Formatted.md` is **not "bad" on results** — its headline tables
reproduce the authoritative findings. It is **bad on hygiene**: inconsistent
reviewer counts, an incomplete eligibility funnel, one-revision-stale construct
counts, a misstated topic-overlap figure, and a set of omissions that an
empirical-evaluation venue will expect to see. Fixing D1–D5 and adding the §4
items would bring it to submission quality for EASE'27.
