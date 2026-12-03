# Peer Review Results — Gate Evaluation and Arm Summaries
Consolidated read-out of the two returned review kits, per the protocol fixed in docs/audit_preregistration.md. Inputs live under review_results/; the merge produces review_results/merged/.
Pre-registration: docs/audit_preregistration.md
Kit build / hashes: review_results/peer_review_kit_zain/DRAW_HASHES.txt
Merge tool: analysis/merge_peer_review.py → review_results/merged/*
## 1. Executive summary
The Arm-1 gate STOPs. The pre-registered estimator E3 (rows where either rater answered yes or unclear) reaches 16, far past the threshold of
Under the fixed rule this means:
STOP — the zero-DI share is not reportable as a headline number until the extractor is extended or the charged rows are resolved.
Supporting counts: E1 consensus_yes = 0, E2 union_yes = 4, E3 = 16.
Two raters, two answer vocabularies, one reconciled ledger (see §3). Ten of the sixteen charged rows are repositories that are 404/private/uncloneable rather than demonstrated misses — the pre-registration anticipates exactly this case and says the remedy is to *resolve those rows*, not to re-cut the estimator.
## 2. What was returned

### Registered frame and draws (unchanged)

## 3. Method — reconciling two instruments
The two returned files do not share an answer vocabulary:
Zain answered the v2 wording: Arm 1 yes / no / unclear; Arm 2b
S2 / S3 / S4 / unclear.
Yahya answered with strategy labels (S1/S2/S4). Per the PI, a
Yahya label is read as agreement with the AST parser: equal to the machine label = *agrees* (no DI beyond the machine label); any other label = *disagrees* (a DI mechanism was found).
For the Arm-1 gate the machine label is S1, so the recode is:

The stock analysis/merge_ratings.py accepts only yes/no/unclear and would file Yahya's labels as unparsed_answers, returning HOLD and masking the STOP. analysis/merge_peer_review.py therefore applies the recode explicitly and records it in provenance.json.
Rename reconciliation. Three repositories were renamed between the two kit builds. They are the same repository, confirmed by identical pinned COMMIT values. They are joined on the commit, so Arm 1 reconciles to 80 rows, not 83.

All three: Zain no, Yahya S1 → agreement, no effect on the gate.
## 4. Arm 1 — the zero-DI / gate arm
Frame: 803 detected-zero-DI repos; draw 80. Every row is machine-labelled S1.
### 4.1 Rater answers

Zain's NOTE field (a controlled rationale, not free text) breaks his answers down further:

### 4.2 Gate estimators (pre-registered; E3 decides)

Gate rule (fixed before rating): STOP if `E3 ≥ 4`. → STOP.
### 4.3 The 16 charged rows

Decomposed by kind: 2 demonstrated misses (missed Depends), 2 rater disagreements (Linkora, upperroom), 12 unavailable/uncloneable rows charged as unclear.
### 4.4 Yahya vs the AST parser — descriptive, not validity
This is agreement between one human and the machine label, and the machine label is not a reference standard. It is reported descriptively only; see §9 for why no accuracy figure exists.

Yahya's two Arm-1 disagreements are exactly the two rows the gate charges to him.
### 4.5 What the STOP means
The gate protects the zero-DI/non-zero-DI split, which is most of the corpus. Per the pre-registration's own rationale, when a STOP is driven largely by unclear, the remedy is to resolve those rows — 12 of the 16 here are unavailable repos, not confirmed extradetector misses. Resolving them (re-fetch or exclude with justification) could bring E3 under 4; re-cutting the estimator after seeing the data is not permitted. Until then, no headline zero-DI figure.
## 5. Arm 2b — S3/S4 prevalence bound
Frame: 1,376 detected-has-DI repos; draw 200. Every row is machine-labelled S2.

Both answered: 188. Exact agreement: 163 (86.7%).
The single substantive disagreement is Daniel1Maymon/israel-flights-etl
(Zain S2, Yahya S4; Yahya's note "JEW+S2"). It is not in the Arm-2a container list, so it is an unverified S4 claim.
The other 24 differences are all Zain unclear vs Yahya S2.
Zain's 30 unclear are all Repository unavailable (404/private/deleted);
Yahya's 12 non-answers are all Repo not working.
No `S3` label was used by either rater in this arm.
Because the arm is a *bound*, not an estimate: the external-container rate in the detected-has-DI stratum is at most the Arm-2a list plus any verified Arm-2b S4 claim; it is not a point estimate.
## 6. Arm 2a — signal-bearing candidates (single rater)
23 exhaustive, signal-bearing repositories, characterised by Zain. This is the authoritative list of known container users.
IS THIS DI? yes 14 / no 9.
MECHANISM: external container 8 · callable class 3 · DI framework 3 · not DI 9.

## 7. Disclosures and limitations
Mixed instruments. Zain used kit v2 (yes/no/unclear; machine sheet);
Yahya used a v1-layout workbook with strategy labels inline. The merge records both and applies the recode rule; κ across the two vocabularies is not a clean inter-rater statistic.
Yahya's S3 bias. Yahya exercised no S3 label in either arm (he did not
work the manual-DI option). Any genuine S3 case would be recorded by him as S2/S1; for manual-DI evidence Zain's marks govern, and the standing rule is "a repo Zain marks S3 is treated as agreed S3 by both."
No explicit S3 in the data. S3 appears only in the how_to text of both
kits; neither rater used the label, so the S3 rule has no rows to act on here.
Rename reconciliation. Three Arm-1 repositories were renamed between kit
builds and are joined on COMMIT; without this the arm would show 83 rows.
13 unrated rows. 1 (Arm 1) + 12 (Arm 2b) repositories could not be opened
("Repo not working" / not found). They carry no judgment.
Recode caveat. Reading a Yahya label as "agreement with the parser" is the
PI's instruction, applied here; the kits as built did not state it.
## 8. Inter-rater agreement (human × human)
All numbers below are computed from the actual per-repository labels, joined on the pinned COMMIT (3 Arm-1 renames, 1 Arm-2b rename reconciled) and read verbatim from each rater's own workbook. Recompute with analysis/interrater_and_parser.py; per-repo labels are in review_results/merged/per_repo_labels.xlsx.
### 8.1 What each rater actually wrote (literal, no recoding)
Arm 1 — 80 rows (Zain ↓ × Yahya →):

Arm 2b — 200 rows:

Vocabulary problem (Arm 1). The registered Arm-1 answers are yes / no / unclear (see the kit how_to). Zain used them; Yahya answered `S1`/`S2` instead — labels from a different (strategy) vocabulary. A human × human table therefore cannot be built without an assumption. The only defensible alignment is S1 → no, S2 → yes; it is applied below and flagged as an assumption. Arm 2b is clean: both raters used the registered S2 / S3 / S4 / unclear vocabulary.
### 8.2 Contingency tables on a common category universe
Cohen's κ and Gwet's AC1 require both raters to share the category set; a category one rater never uses is a legal empty column. Tables with mismatched universes are counts only.
Arm 1 — 3-cat `{no, unclear, yes}` (Yahya `S1→no`, `S2→yes`); n = 79:

Arm 1 — binary `{none, DI}`, `unclear` excluded; n = 68:

Arm 1 — binary, Zain `unclear` charged as DI (gate rule); n = 79:

Arm 2b — 4-cat `{S2, S3, S4, unclear}`; n = 188:

Arm 2b — binary `{S2, S3/S4}`, `unclear`/`-` excluded; n = 164:

### 8.3 Statistics computed from those counts

### 8.4 Why κ is ≈ 0 — the marginals, explicitly
κ = (po − pe)/(1 − pe), where pe is chance agreement from the marginals. In every table `pe` ≈ `po`, because one category owns almost all the mass:
A1 binary: Zain marginals none 66/68 = 0.971, DI 2/68 = 0.029; Yahya
identical. pe = 0.971² + 0.029² = 0.9430, versus po = 0.9412. So κ = (0.941 − 0.943)/(1 − 0.943) ≈ −0.03.
A2b binary: Zain S2 164/164 = 1.000, S3/S4 0.000; Yahya S2 163/164 =
0.994, S3/S4 0.006. pe = 0.994, po = 0.994 → κ = 0 by construction.
The two raters disagree on 100% of the rows that are not in the dominant class: all 4 non-none-vs-none Arm-1 cells, and the single Arm-2b S4 cell, are off-diagonal. That is the textbook prevalence/κ paradox: with near-constant marginals, κ → 0 (even negative) regardless of raw agreement. κ is uninformative here and must not be read as "chance-level agreement". Gwet's AC1 corrects pe for prevalence and returns 0.77–0.99, tracking po.
### 8.5 Bootstrap method
Non-parametric bootstrap over repositories (the sampling unit is a row, i.e. a repo): for each of 4,000 replicates, draw n rows with replacement from the listwise-complete pairs of that table (n as in the table), rebuild the contingency matrix, and recompute κ and AC1. RNG = Python random.Random (Mersenne Twister) seeded 20260928; CIs are the percentile method at the 2.5th and 97.5th percentiles. Replicates where κ is undefined (a single category fills the table, 1 − pe = 0) are skipped and counted — 67/4,000 skipped for the A1 binary table and 1,478/4,000 for the A2b binary table (the latter because ~37% of resamples are all-S2). This is why the A2b binary κ CI is degenerate at [0, 0] and its AC1 upper CI sits at the point estimate.
### 8.6 Unclear / non-verdict cases

Exact `unclear → DI` sensitivity procedure (Arm 1). Zain's unclear cells are re-coded to the DI-positive category (the pre-registered E3 rule charges unclear as a potential miss), Yahya's labels are left as-is, and κ/AC1 are recomputed on all 79 usable rows. Effect: po unchanged (0.810, since no unclear row is a mutual agreement anyway), κ moves −0.030 → −0.046, AC1 moves 0.938 → 0.771 — i.e. treating uncertainty as a miss *lower* both chance-corrected statistics. Results with/without the excluded rows are in the table above; the binary "without" figures (A1 0.941 / A2b 0.994) are the best-case and are still dominated by the prevalence caveat.
## 9. Parser agreement vs human labels — no reference standard
Question: does an adjudicated human reference label exist? No. There is no third adjudicator, no consensus conference, and no pre-registered tie-break between Zain and Yahya. What exists is two independent human judgments plus a machine label. Consequently:
Parser accuracy cannot be reported. Accuracy requires a reference. The AST
label is constant within each arm (S1 × 80; S2 × 200) because the arms are stratified draws, and the raters audited that label with it visible (the kits tell them to override it). So the parser is not a standard and is not even a blind comparator.
What can be reported is descriptive rater-vs-parser agreement, per repo, in
review_results/merged/per_repo_labels.xlsx (arm, repo, commit, AST_VERDICT, Zain_raw, Yahya_raw). Counts:

Neither column is "the parser is right X% of the time". Zain's Arm-2b "170/200" is identical to his S2 count — he agreed with the parser exactly where he answered S2, and every unclear is charged as a disagreement by construction, not by evidence.
If a reference is wanted, the defensible route is an *adjudicated* label:
e.g. PI-adjudicated consensus on the 39 rows where the two humans conflict (4 Arm-1 + 35 Arm-2b cells, counting blanks), documented *before* any parser metric is computed. Until then, no accuracy figure is justified.
## 10. Bottom line
Do the two humans agree? On the dominant class, yes, at high raw rates
(Arm 1 binary po = 0.941; Arm 2b binary po = 0.994). They do not have a clean chance-corrected statistic for it: κ ≈ 0 everywhere is the prevalence/κ paradox, and Gwet's AC1 (0.77–0.99) is the honest summary. All human–human discordance is structural, not noise: Yahya's 2 Arm-1 S2 overrides, the assessability gap (Zain unclear vs Yahya S1/-), and the 1 Arm-2b S4 claim.
Does the parser agree with a human reference? There is **no human
reference, so parser accuracy is not reportable**. Only descriptive rater-vs-parser agreement exists (table in §9).
What the data justify: (1) the pre-registered Arm-1 gate STOPs with
E3 = 16, and that count is re-derived from raw labels, not percentages; (2) the two raters converge on the framework-native mass and diverge on the thin tail the gate already flags; (3) any "parser accuracy" statement is unsupported until an adjudicated reference exists.
## 11. Artifacts


| Workbook | Arm | Rater | Filled |
|---|---|---|---|
| peer_review_kit_zain/AUDIT_80.xlsx | 1 | Zain | 80/80 |
| peer_review_kit_yahya/Finished AUDIT_80.xlsx | 1 | Yahya | 79/80 |
| peer_review_kit_zain/S3S4_200.xlsx | 2b | Zain | 200/200 |
| peer_review_kit_yahya/Completed S3S4_200.xlsx | 2b | Yahya | 188/200 |
| peer_review_kit_zain/S3S4_CANDIDATES.xlsx | 2a | Zain | 23/23 |


| Arm | Frame sha256[:16] | Draw n | Draw sha256[:16] | Seed |
|---|---|---|---|---|
| 1 | 803 · 7184095c4739c117 | 80 | 3763e311dad256e2 | 20260928 |
| 2a | 23 · e1f34ea893fb2cde | 23 | — (exhaustive) | — |
| 2b | 1,376 · 30224b8acfb944a8 | 200 | d497401503766ea6 | 20260928 |


| Yahya label | Meaning | Gate answer |
|---|---|---|
| S1 | agrees with parser (no DI) | no |
| S2 / S3 / S4 | disagrees (DI found) | yes |
| (blank) | not answered | — |
| unclear | uncertain | unclear |


| Canonical (registered) | Alias (Yahya's file) | Commit |
|---|---|---|
| godear6959-creator/PNLIO-Kernel-Neuromorfico | ...PNLIO-Kernel-Neuromorphic | d8930ca9 |
| robotx-ai/brand_creator_website | edenverse-ai/brand_creator_website | 16e02d4a |
| romland/itemLens | romland/troves | 76820060 |


|  | yes (DI found) | unclear | no (agrees) | not answered |
|---|---|---|---|---|
| Zain | 2 | 12 | 66 | 0 |
| Yahya | 2 | 0 | 77 | 1 |


| Rationale | Count | Ties to |
|---|---|---|
| Confirmed S1: no DI mechanism present | 63 | no |
| Non-Python repository template | 3 | no |
| Found FastAPI/non-FastAPI Depends in code missed by scanner | 2 | yes |
| Repository unavailable or uncloneable (404/private/deleted) | 12 | unclear |


| Estimator | Definition | Value |
|---|---|---|
| E1 consensus_yes | both raters said yes | 0 |
| E2 union_yes | at least one rater said yes | 4 |
| E3 conservative | either rater said yes or unclear | 16 |


| Repository | Zain | Yahya | Charged by | Rationale |
|---|---|---|---|---|
| Quantum-L9/Cognitive.Engine.Graphs | yes | S1 | Zain | missed Depends found in code |
| kt2saint-sec/braincell | yes | S1 | Zain | missed Depends found in code |
| 0x0021/Linkora | no | S2 | Yahya | Yahya disagrees with parser |
| lazaruslinux/upperroom | no | S2 | Yahya | Yahya disagrees with parser |
| 0xrezza/ai_meeting_assistant | unclear | S1 | Zain | repository unavailable |
| LiXuanyaun/cross-border-ecommerce-analysis | unclear | S1 | Zain | repository unavailable |
| Project-IRA/interactive-robotic-arm | unclear | S1 | Zain | repository unavailable |
| RoseWrightdev/Video-Conferencing | unclear | S1 | Zain | repository unavailable |
| fadfasfa/claude-code-test | unclear | S1 | Zain | repository unavailable |
| michaeldejournett/BannanaHacks | unclear | S1 | Zain | repository unavailable |
| muthuishere/cljgo | unclear | S1 | Zain | repository unavailable |
| nvphuoc-fit-hcmus/CQ_2025-AI_Sentiment_Support-Private | unclear | S1 | Zain | repository unavailable |
| raminmohammadi/CGX | unclear | S1 | Zain | repository unavailable |
| tavily-ai/tavily-industry-demos | unclear | — | Zain | repo not working |
| wenjiayi123/port-energy-carbon-cockpit | unclear | S1 | Zain | repository unavailable |
| zacniewski/RPi-cluster-2025 | unclear | S1 | Zain | repository unavailable |


| Arm | Machine label | Agree | Disagree | No answer | Agreement (of answered) |
|---|---|---|---|---|---|
| 1 | S1 | 77 | 2 | 1 | 77/79 = 97.5% |
| 2b | S2 | 187 | 1 | 12 | 187/188 = 99.5% |


|  | S2 | S3 | S4 | unclear | not answered |
|---|---|---|---|---|---|
| Zain | 170 | 0 | 0 | 30 | 0 |
| Yahya | 187 | 0 | 1 | 0 | 12 |


| Library / mechanism | n | Repositories |
|---|---|---|
| dependency_injector | 5 | OpenHealthAgents/MedIngest · darkspock/CareerPython · darkspock/renfeserver · gmlrep/tasker · gostgmaer/langchain-knoledgebase-rag |
| dishka | 2 | dzhalaevd/Donatello · ilyascw/UnitKeeperBot |
| injector | 1 | morpheuslord/PICOTTY |
| fastmcp | 1 | AlbanAndrieu/fastapi-sample |
| typer_injector | 1 | doronz88/pymobiledevice3 |
| fast_depends | 1 | julienpillaud/python-web-frameworks |
| callable dependency class | 3 | NeuroticGamer99/healthspan · PodZonePlatformEngineering/gitopsapi · vstorm-co/agenticos |
| not DI | 9 | (fastmcp/security/vendor false leads) |


| Zain \ Yahya | S1 | S2 | (blank) | row total |
|---|---|---|---|---|
| no | 64 | 2 | 0 | 66 |
| unclear | 11 | 0 | 1 | 12 |
| yes | 2 | 0 | 0 | 2 |
| col total | 77 | 2 | 1 | 80 |


| Zain \ Yahya | S2 | S4 | - | row total |
|---|---|---|---|---|
| S2 | 163 | 1 | 6 | 170 |
| unclear | 24 | 0 | 6 | 30 |
| col total | 187 | 1 | 12 | 200 |


| Zain \ Yahya | no | unclear | yes | row total |
|---|---|---|---|---|
| no | 64 | 0 | 2 | 66 |
| unclear | 11 | 0 | 0 | 11 |
| yes | 2 | 0 | 0 | 2 |
| col total | 77 | 0 | 2 | 79 |


| Zain \ Yahya | none | DI | row total |
|---|---|---|---|
| none | 64 | 2 | 66 |
| DI | 2 | 0 | 2 |
| col total | 66 | 2 | 68 |


| Zain \ Yahya | none | DI | row total |
|---|---|---|---|
| none | 64 | 2 | 66 |
| DI | 13 | 0 | 13 |
| col total | 77 | 2 | 79 |


| Zain \ Yahya | S2 | S3 | S4 | unclear | row total |
|---|---|---|---|---|---|
| S2 | 163 | 0 | 1 | 0 | 164 |
| S3 | 0 | 0 | 0 | 0 | 0 |
| S4 | 0 | 0 | 0 | 0 | 0 |
| unclear | 24 | 0 | 0 | 0 | 24 |
| col total | 187 | 0 | 1 | 0 | 188 |


| Zain \ Yahya | S2 | S3/S4 | row total |
|---|---|---|---|
| S2 | 163 | 1 | 164 |
| S3/S4 | 0 | 0 | 0 |
| col total | 163 | 1 | 164 |


| Table | n | exact | po | κ | κ pe | AC1 | AC1 pe | κ 95% CI | AC1 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| A1 3-cat | 79 | 64 | 0.810 | −0.026 | 0.815 | 0.792 | 0.088 | [−0.057, 0.000] | [0.682, 0.894] |
| A1 binary, drop unclear | 68 | 64 | 0.941 | −0.030 | 0.943 | 0.938 | 0.057 | [−0.063, 0.000] | [0.868, 0.985] |
| A1 binary, unclear→DI | 79 | 64 | 0.810 | −0.046 | 0.819 | 0.771 | 0.172 | [−0.105, 0.000] | [0.634, 0.888] |
| A2b 4-cat | 188 | 163 | 0.867 | −0.005 | 0.868 | 0.861 | 0.042 | [−0.015, 0.000] | [0.809, 0.913] |
| A2b 3-cat | 188 | 163 | 0.867 | −0.005 | 0.868 | 0.858 | 0.062 | [−0.015, 0.000] | [0.797, 0.911] |
| A2b binary, drop unclear | 164 | 163 | 0.994 | 0.000 | 0.994 | 0.994 | 0.006 | [0.000, 0.000] | [0.975, 0.994] |


| Arm | Non-verdict rows | of which Yahya also blank | dropped for the binary table | binary n (share kept) |
|---|---|---|---|---|
| 1 | 12 Zain unclear | 1 (that row) | 12 of 80 | 68 (85.0%) |
| 2b | 30 Zain unclear + 12 Yahya - | 6 overlap | 36 of 200 | 164 (82.0%) |


| Arm | parser label | Zain vs parser (agree/disagree) | Yahya vs parser (agree/disagree) |
|---|---|---|---|
| 1 | S1 | 66 / 14 | 77 / 2 |
| 2b | S2 | 170 / 30 | 187 / 1 |


| Path | Contents |
|---|---|
| review_results/merged/per_repo_labels.xlsx | Every repo: AST_VERDICT, Zain_raw, Yahya_raw, alias — the raw label table (§9) |
| review_results/merged/interrater_and_parser.json | Contingency matrices, marginals, po/κ/AC1 with bootstrap CIs, per-table |
| review_results/merged/interrater_agreement.json | Earlier recode-based κ/AC1 (kept for provenance) |
| analysis/interrater_and_parser.py | Counts-first human-agreement + parser-agreement computation |
| analysis/interrater_agreement.py | Earlier κ/AC1 script |
| review_results/merged/AUDIT_80_MERGED.xlsx | Arm 1 ledger (both raters + notes + alias) |
| review_results/merged/S3S4_200_MERGED.xlsx | Arm 2b ledger |
| review_results/merged/S3S4_CANDIDATES_MERGED.xlsx | Arm 2a taxonomy |
| review_results/merged/provenance.json | Sources, rename maps, gate summary |
| analysis/merge_peer_review.py | Merge + recode tool (read-only w.r.t. kits/extractor) |
