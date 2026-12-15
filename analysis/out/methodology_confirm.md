# Methodology confirmation (read-only extraction)

Scope: read-only inspection of saved files in this workspace. No parser/extractor reruns, no T-app runs, no existing file edits. Every claim below has file:line evidence; where evidence was not found, this file says `NOT FOUND`.

## Label mapping (plain names used in this answer)

| Old label | Plain name used here | What it is (only where true) |
|---|---|---|
| `T` / `Batch T` / `T_B0,T_B1_9,T_B10` | **held-out apps** (test set) | Locked batch of unseen corpus apps selected after protocol; 24 successes (8 per star band). (`analysis/out/unseen/protocol.md:69-77`, `analysis/out/unseen/protocol.md:188-201`, `analysis/out/unseen/truth_report.md:11-19`) |
| `V` / `Protocol V` | **held-out validation apps** (validation set) | Protocol-defined validation set of usable corpus apps; protocol written before reading restoration output, but no V result artifacts were found (only protocol/predictions files). (`analysis/out/validation_v/protocol.md:1-4`, `analysis/out/validation_v/protocol.md:6-29`, `analysis/out/validation_v/predictions.md:1-2`) |
| `D2` / `Batch D2` | development/second development batch (text-search groups) | Second development set (12 successes, 3 per text-search group). Not called "held-out". (`analysis/out/unseen/protocol.md:60-67`) |
| `tbreakdown` | held-out-app error breakdown | Error breakdown on recorded held-out (T) outputs. (`analysis/out/tbreakdown/protocol.md:1-11`) |
| `arms` (Tier-1/S1-S4/C1-C4 bench) | benchmark versions/conditions | Benchmark conditions named by code (e.g., `s1_direct`, `s2_depends`, `p2_block`). (`docs/results_consolidated.md:176`, `scoped_plan/bench/apps.py:35-76`) |
| `tiers` (Tier-1/Tier-2) | benchmark families (synthetic micro-benchmark / real-app benchmark) | Tier-1 synthetic ReviewGate benchmark; Tier-2 real-repo benchmark. (`docs/results_consolidated.md:18-24`) |

Notes: I did not rename files/folders. `development apps` is used only where the source says analyzer-development/development apps (`analysis/out/unseen/protocol.md:10`, `analysis/out/validation_v/protocol.md:14-17`).

## 1) V (held-out validation apps)

- **What is V?** "Protocol V: validation on usable corpus apps" (`analysis/out/validation_v/protocol.md:1`). Unit is a repository, not an attempt (`analysis/out/validation_v/protocol.md:8`).
- **Population / inclusion rule:** "A repository enters V when it has a usable status in the original pipeline record (the 39 usable attempts) or in the restoration run, deduplicated across cells." (`analysis/out/validation_v/protocol.md:8-10`).
- **Exclusions:** all 24 held-out T apps (`T_B0`, `T_B1_9`, `T_B10`) and analyzer-development repos `vstorm-co__pydantic-ai-backend`, `Azure-Samples__chat-with-your-data-solution-accelerator`, `schniggie__openapi-anything` (`analysis/out/validation_v/protocol.md:12-17`). 40 synthetic apps are not corpus repos and not in V; D2 apps remain eligible; restoration-recovered repos remain eligible (`analysis/out/validation_v/protocol.md:19-21`).
- **Accuracy-table inclusion condition:** "A V repository is included in the accuracy tables only if its runtime key contains **at least one provider pair**. Repositories with zero pairs are reported separately..." (`analysis/out/validation_v/protocol.md:23-25`).
- **Size / n:** `n is reported first`; if fewer than 30 V repositories have >=1 runtime pair, protocol is underpowered and must be flagged (`analysis/out/validation_v/protocol.md:27-29`, also reporting order line 57). No numeric V population count/result table is present in `analysis/out/validation_v/` (directory contains only `predictions.md`, `predictions.sha256`, `protocol.hash`, `protocol.md`; command-observed listing).
- **Explain 73 vs 178:** NOT FOUND as a V-population definition. `73` appears in unrelated contexts (e.g., 73.01% tests in `HANDOFF.md:109`; py_files=73 in `analysis/out/unseen/scan.json` rows / `analysis/out/unseen/eligible.csv` rows), and `178` appears in unrelated contexts (e.g., "title-case class 178" in `docs/results_consolidated.md:127`; py_files=178 in unseen scan rows). No evidence ties 73/178 to V population.
- **How it differs from T (held-out test apps):** V is "usable corpus apps" validation protocol (repo enters by usable status in original pipeline record/restoration run, deduped) (`analysis/out/validation_v/protocol.md:1-10`); T is a locked test batch drawn from the unseen eligible pool by fixed star bands and random order (`analysis/out/unseen/protocol.md:69-77`, `analysis/out/unseen/protocol.md:188-201`). V explicitly excludes all 24 T apps (`analysis/out/validation_v/protocol.md:12-13`). T has recorded attempt/success counts (`analysis/out/unseen/truth_report.md:8-19`); V has no recorded result counts in `analysis/out/validation_v/`.
- **Has it been run?** NOT FOUND as completed V run/results. Evidence of protocol/predictions only: protocol written before reading any restoration output and nothing run for protocol (`analysis/out/validation_v/protocol.md:3-4`); predictions written after seeing T results and before seeing any V result (`analysis/out/validation_v/predictions.md:1-2`). No V result CSV/JSON/report beyond those files was found in `analysis/out/validation_v/`.
- **Predictions file location / written before any result?** Predictions file: `analysis/out/validation_v/predictions.md` (also hash `analysis/out/validation_v/predictions.sha256`). It states "Written after seeing the T results and before seeing any V result. No restoration output was read for this file." (`analysis/out/validation_v/predictions.md:1-2`). So: before any V result (stated), but after T results (stated).

## 2) T/V letters (where first defined)

- **T:** First explicit naming in inspected protocol is "## Batch T (locked test set)" (`analysis/out/unseen/protocol.md:69`). Also "T order is frozen..." (`analysis/out/unseen/protocol.md:75-76`) and batch labels `T_B0/T_B1_9/T_B10` (`analysis/out/unseen/truth_report.md:15-17`). "T" is not expanded as an acronym beyond "test set" in the inspected files; acronym expansion NOT FOUND.
- **V:** "Protocol V: validation on usable corpus apps" (`analysis/out/validation_v/protocol.md:1`). "V" is not expanded as an acronym beyond "validation" in the inspected file; acronym expansion NOT FOUND.

## 3) Corpus

- **Raw candidate count before filtering (is 5,009 right?):** Not 5,009 for this corpus. The active corpus manifest/config shows 5,000 candidates: `corpus/candidates.json` top-level `"candidate_count": 5000` and `candidates` list length 5000 (`corpus/candidates.json:1-8`, command-observed). `corpus/settings.py` sets `TARGET_CANDIDATES = 5000` (`corpus/settings.py:5-8`). Manifest reports 2,179 accepted (`corpus/manifest.json`: `accepted_count 2179`, `schema_version 0.2`, `generated_at 2026-09-18T15:35:32.725256+00:00`, command-observed). Exclusion log reports 2,821 excluded (`corpus/exclusion_log.json`: `excluded_count 2821`, command-observed), and 2,821 + 2,179 = 5,000. The "5,009" number appears as a stale/other-paper figure: `docs/EASE27_gap_audit.md:53` says "(402 repos, "5,009" candidates)..." as a superseded LaTeX-paper version.
- **Eligibility rule that gives 703 repos:** For the unseen-app pool: "A repo is eligible when both hold: 1. A root-level `requirements.txt`, `pyproject.toml` or `setup.py` exists. 2. At least one `.py` file in the repo contains the literal text `Depends(`." (`analysis/out/unseen/protocol.md:17-21`). Result: "Eligible in the pool: **703**. Ineligible: 1,446." (`analysis/out/unseen/protocol.md:23`). Context: pool after excluding 3 development apps and 27 other previously attempted venvs (30 total) is 2,149 from 2,179 corpus repos (`analysis/out/unseen/protocol.md:9-15`); scan data confirms eligible+pool=703 (`analysis/out/unseen/scan.json` command-observed summary).
- **What were the 337 failed install attempts?** NOT FOUND as "failed install attempts". The number 337 appears as E1 ReviewGate-R rerun retry rows: "E1 ReviewGate-R rerun: 1,302 rows, 960 design cells, 5 drift references, 337 retry rows." (`HANDOFF.md:41`). Also noted as not found for "337 of 1,302 benchmark attempts fail" (`analysis/out/methodology_facts.md:154-157`). The unseen-app truth report shows 185 total attempts and 149 failures across all cells, not 337 (`analysis/out/unseen/truth_report.md:8-28`).

## 4) Gold set (327)

- **How the 47 added rows were drawn:** "Added class-stratified repos (star sample, seed 42)" (`docs/peer_review_results.md:15`). Added-repo quota across strategy classes (corpus mix 518/1368/286/7, >=1 S4 forced): `{'S1': 11, 'S2': 29, 'S3': 6, 'S4': 1}` (`docs/peer_review_results.md:17`). "327-row gold set is Arm 1 (80) + Arm 2b (200) = 280 returned kit rows, plus 47 added class-stratified rows..." (`analysis/out/oldpaper/reconcile.md:74`).
- **Who labeled:** Table shows Zain's cell/Yahya's cell for returned kits and added class-stratified repos (`docs/peer_review_results.md:11-16`). For returned kits: "real, else scan" for both (`docs/peer_review_results.md:13-14`). For added repos: "Zain scan / Yahya independent v0.4 verdict" (`docs/peer_review_results.md:15`, also caveat lines 118-120). Imputed cells: Zain 42, Yahya 13 undefined cells replaced by reviewer scan (`docs/peer_review_results.md:19`).
- **Exact tie-break rule (third author or reviewer scan):** Reviewer scan (not a third author). "Rule: **agreement kept; disagreement → reviewer scan.**" (`docs/peer_review_results.md:67`). Gold-source table: "disagreement scan adjudicates 21; rater agreement 268; added extrapolated 38; total 327" (`docs/peer_review_results.md:69-76`). "The reviewer scan is never counted as a rater. It only fills undefined cells and adjudicates disagreements." (`docs/peer_review_results.md:21-22`). A third-author tie-break is not evidenced for this gold set; "third person adjudicates only the disagreements" appears as a hand-check process rule in `HANDOFF.md:27-28` / `scoped_plan/00_READ_ME.md:88-91`, but the 327 gold-set tie-break evidence names the reviewer scan.

## 5) Parser version

- **Docs say schema 0.4 / extractor 0.4.0:** `docs/ast_parser_classification.md:10` states "Scope: schema `0.4` / extractor `0.4.0` (`extractor/config.py:4-5`)..." (note: this conflicts with current config content).
- **Config says 0.2 / 0.2.1:** `corpus/settings.py:3` = `CORPUS_SCHEMA_VERSION = "0.2"`; `extractor/config.py:4` = `EXTRACTOR_VERSION = "0.2.1"`.
- **Observed saved report versions:** `corpus/reports_v0.4/0SansNom__holon.json` shows `schema_version 0.2`, `extractor_version 0.2.1` (command-observed). `corpus/reports_v0.5/0SansNom__holon.json` shows `schema_version 0.5`, `extractor_version 0.5.0` (command-observed).
- **"v0.5" naming in outputs:** corpus labels file is `analysis/out/corpus_labels_v0.5.csv` and S3 evidence is `analysis/out/s3_evidence_v0.5.csv` (files present; command-observed).
- **Which exact version/commit produced the RQ1 numbers?** The RQ1 confound pass script states: "It reads the latest available extraction artifacts for the fields they contain (v0.5 for graph edges and S1-S4 labels, v0.4 for handler-level fields)..." (`analysis/rq1_confound_pass.py:3-7`). Its run manifest/output README records "One final run: schema `rq1-confounds-1.0`, date `2026-12-04`, commit `0bce5c2+dirty`" (`analysis/out/rq1_confounds/README.md:3`). Baseline regression checked against archived baseline and v0.4/v0.5 report counts (`analysis/out/rq1_confounds/README.md`, `analysis/out/rq1_confounds/baseline_regression.json` referenced). Exact extractor source commit used to generate the v0.4/v0.5 report artifacts themselves: NOT FOUND in inspected report metadata (reports inspected show schema/extractor version, not generator git commit).

## 6) RQ1 mixing (from saved parser output only)

Source (saved parser output only): `corpus/reports_v0.5/*.json` (2,179 files; command-observed). Pattern presence definitions used for this count (explicit):
- `C1`: `aggregate.depends_total > 0` (`corpus/reports_v0.5/*.json`, aggregate field observed in scripts/files).
- `C2`: `aggregate.security_total > 0`.
- `C3`: `aggregate.annotated_depends_total > 0`.
- `C4`: `aggregate.yield_dep_total > 0`.
- `S3_evidence`: repo appears in `analysis/out/s3_evidence_v0.5.csv` (286 repos; CSV columns `repo,evidence_type,...`; row example shown by command). This is saved output evidence, not a new parser run.
- `S4_evidence`: repo label is S4 in `analysis/out/corpus_labels_v0.5.csv` (7 repos; command-observed). Saved label/output, not a new parser run.

Caveat: v0.5 aggregate reports do not expose an obvious S4/container-evidence count field (command-observed key scan found no container/external-di aggregate key in sample); S4_evidence is therefore taken from saved S4 labels.

### Per-repo pattern presence (all 2,179 repos)

NOT PRINTED INLINE (2,179 rows). Machine-readable per-repo list was derivable from saved outputs using the definitions above; no new file written except this report. Summary counts:

| Pattern | Repos with pattern present | Share of 2,179 |
|---|---:|---:|
| C1 (`Depends`) | 1,371 | 62.9188% |
| C2 (`Security`) | 104 | 4.7728% |
| C3 (`Annotated` Depends) | 384 | 17.6228% |
| C4 (yield dependency) | 759 | 34.8325% |
| S3 evidence (saved S3 evidence rows) | 286 | 13.1253% |
| S4 evidence (saved S4 label) | 7 | 0.3212% |

Evidence for denominators/totals: 2,179 reports in `corpus/reports_v0.5/` (command-observed), 2,179 labels in `analysis/out/corpus_labels_v0.5.csv` (command-observed), 286 repos in `analysis/out/s3_evidence_v0.5.csv` (command-observed).

### Mixing

| Measure | Value |
|---|---:|
| Repos using two or more listed patterns | 951 / 2,179 = 43.6439% |
| Repos using fewer than two listed patterns | 1,228 / 2,179 = 56.3561% |

### Most common pairs (by repos containing both)

| Pair | Repos | Share of 2,179 |
|---|---:|---:|
| C1 + C4 | 759 | 34.8325% |
| C1 + C3 | 384 | 17.6228% |
| C3 + C4 | 226 | 10.3717% |
| C1 + C2 | 101 | 4.6352% |
| C2 + C4 | 49 | 2.2487% |
| C2 + C3 | 41 | 1.8816% |
| C1 + S4_evidence | 6 | 0.2754% |
| C4 + S4_evidence | 3 | 0.1377% |
| C3 + S4_evidence | 2 | 0.0918% |
| C2 + S4_evidence | 1 | 0.0459% |

Notes: C1-C4 counts match v0.5 aggregate totals reported elsewhere (e.g., `docs/results_consolidated.md:96-109` gives C1 98,270 sites / 1,372 repos? but table shows 1,372 repos for C1 there; my saved-report count gives 1,371 repos with depends_total>0 — small difference should be treated cautiously and traced to the exact C1 definition). The pair counts above are computed directly from saved v0.5 report aggregates plus saved S3/S4 evidence/labels.

## 7) RQ3 (lab PC only, ignore cloud/Vultr)

### Lab-PC pattern-2/3 benchmark (scoped plan, synthetic)

- **Arms (versions) and code/library names:**
  - Pattern 2: `p2_block` = async route, `time.sleep(D)` (blocks event loop); `p2_thread` = sync route, `time.sleep(D)` (worker thread); `p2_async` = async route, `await asyncio.sleep(D)` (`scoped_plan/bench/apps.py:11-16`, `35-67`).
  - Pattern 3: `p3_per_request` = sync dependency loads array every request; `p3_startup` = sync dependency returns singleton loaded in lifespan (`scoped_plan/bench/apps.py:18-24`, `77-119`).
  - Libraries named in code: `fastapi`, `asyncio`/stdlib `time`, `numpy` (`scoped_plan/bench/apps.py:28-33`, `71-75`). Server/load tooling named: `uvicorn` (`scoped_plan/bench/apps.py:131-139`), `k6` harness (`scoped_plan/bench/run.py:98-142`, `scoped_plan/bench/harness.js` referenced).
- **Library versions:** Python 3.15.0 recorded (`scoped_results/p2.meta.json:6`, `p3.meta.json:6`, `smoke.meta.json:6`). FastAPI/AnyIO/Uvicorn/Starlette/numpy/k6 versions: NOT FOUND in `scoped_results/*.meta.json` or `scoped_plan/bench/run.py` provenance (provenance records host/cores/python/delay/window/model/endpoint only; `scoped_plan/bench/run.py:150-171`).
- **Load level / design:** P2 ran 10,20,40 r/s, 10 reps (`scoped_results/README.md:27-45`, `scoped_results/p2.tsv` rows). P2 design target also documented as 10/20/40 after pilot (`scoped_plan/03_benchmark_designs.md:47-69`). P3 pilot/full in separate `p3_results/` used 80/160/320 r/s (`scoped_results/README.md:79-99`, `HANDOFF.md:163-175`). Bad/discarded p3 files in `scoped_results/` also exist (`scoped_results/README.md:73-77`).
- **Number of runs:** 10 repetitions per cell (`scoped_results/README.md:27-31`, `HANDOFF.md:142-145`, `scoped_plan/03_benchmark_designs.md:26-28`).
- **Error bars / confidence intervals:** Medians with min-max across 10 repetitions are reported (`scoped_results/README.md:31-33`, table rows). No confidence interval reported. (No CI found.)
- **Machine and dates (lab PC):** Host `localhost-live`, server cores `2,4`, k6 core `6`, endpoint `/work`, delay 50 ms, warmup 5000 ms, window 20000 ms, cooldown 5000 ms, model 104,857,728 bytes sha256 `64d8...aea5` (`scoped_results/p2.meta.json:1-15`, `p3.meta.json:1-15`; summarized in `scoped_results/README.md:5-24`). P3 `p3_results/` used same host/cores/window but different 50 MiB model sha256 `1d16...c9a7` (`HANDOFF.md:163-166`, `scoped_results/README.md:79-83`). Dates: NOT FOUND in p2/p3 meta files; HANDOFF states "Last updated: 4 Dec 2026..." and "Pattern 2 lab run is complete..." (`HANDOFF.md:1-3`, `HANDOFF.md:47-49`), but not a per-run calendar timestamp in result metadata.
- **Four real-app runs (lab PC only):** NOT FOUND. Real-app Tier-2 runs documented are cloud/Vultr (e.g., `docs/results_consolidated.md:172` "Phase B (Vultr voc-c-8c-16gb, 2026-10-10)"; `docs/results_consolidated.md:90` lists Tier-2 hardware 2026-10-10), which are excluded by this question. The 2x2 real-endpoint run is mentioned but raw path/date/hardware not recorded (`analysis/out/oldpaper/reconcile.md:20`, `writeups/Writeup_EASE27.md` referenced there).

### H1-H3 registration file

- H1-H3 wording is recorded in `docs/experiment_proposal.md` §2.2 (`analysis/out/oldpaper/reconcile.md:109-115` quotes H1-H3 and cites `docs/experiment_proposal.md` §2.2, first committed 2026-09-13 `8715f12`). The exact H1-H3 lines in current file were not re-opened beyond this evidence in my read; `rg` for `H1:` in that file returned no match in current working copy search output (command-observed), so the section may be formatted differently now.
- A pre-registration/audit replacement is referenced as `docs/audit_preregistration.md` (`docs/paper_d1.md:20-21`, `docs/result_draft_01.md:20-21`) and `docs/prereg_execution_model.md` (`study_c1_4/results_5arm_final.md:11`). I did not confirm these files contain H1-H3.
- **Answer:** Likely registration/proposal source is `docs/experiment_proposal.md` §2.2 (cited by `analysis/out/oldpaper/reconcile.md:109-116`); exact H1-H3 registration artifact location: NOT FOUND with direct current-file line evidence for H1-H3 text in this pass.

## 8) Definitions

- **"Hub" definition used in the paper/results:** "Fan-in hubs (≥10 repos) 708" (`docs/results_consolidated.md:139`). Also "708 fan-in hub nodes with >=10 dependents. Top hubs..." (`analysis/out/usage_patterns_summary.md:28`) and "fan-in hubs 708 (≥10 repos)" (`analysis/out/oldpaper/summary.md:88`). The definition used is a dependency-graph node with fan-in >=10 repos/dependents (wording varies slightly: ">=10 repos" and ">=10 dependents").
- **Unclassified provider behind the 60 misses in Secure-Sleuths:** `verify_jwt` (60 misses). Evidence: "207 of the 221 absent providers are in `Secure-Sleuths__DHRUVA`: `HTTPBearer` 68 (framework security), `_check` 87, `verify_jwt` 60." (`analysis/out/unseen/t_rung_and_types.md:36`). Per-type table classifies framework security/OAuth2 as 68 and "other" as 147 (`analysis/out/unseen/t_rung_and_types.md:24-35`); `_check` is described as a closure returned by `require_role(...)` and `verify_jwt` misses occur where analyzer emitted unnamed provider (`analysis/out/unseen/t_rung_and_types.md:37-39`). "Unclassified" is not a column label in that table; the 60-count provider is `verify_jwt`.

## Evidence gaps / NOT FOUND summary

- V population numeric count (73/178 explanation): NOT FOUND.
- V run results/predictions-before-V-result artifact status: no V results found; predictions exist before V result.
- T/V acronym expansions: NOT FOUND.
- "5,009 candidates" for active corpus: not supported; active corpus evidence supports 5,000.
- "337 failed install attempts": NOT FOUND; 337 appears as ReviewGate-R retry rows.
- Exact extractor source commit for v0.4/v0.5 report generation: NOT FOUND in inspected metadata.
- Per-run timestamps in scoped P2/P3 metadata: NOT FOUND.
- FastAPI/AnyIO/Uvicorn/Starlette/numpy/k6 versions for scoped lab bench: NOT FOUND (Python 3.15.0 only).
- Four real-app lab-PC run machine/dates: NOT FOUND (real-app runs found are cloud/Vultr and excluded).
- H1-H3 registration file direct line evidence: partially FOUND by citation (`docs/experiment_proposal.md` §2.2 via reconcile), but direct current H1/H2/H3 text lines not located by this pass.
