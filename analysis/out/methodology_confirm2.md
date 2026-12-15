# Methodology confirmation 2 (read-only)

Scope: read-only inspection of saved files in this workspace. No parser/extractor reruns, no held-out app runs, no existing file edits. File:line evidence given; `NOT FOUND` where absent.

## Plain names

| Old label | Plain name used here | What it is |
|---|---|---|
| `T` / `T_B0,T_B1_9,T_B10` | held-out apps (test set) | 24 successful unseen apps in 3 star bands (`analysis/out/unseen/protocol.md:69-77`, `:188-201`; `analysis/out/unseen/truth_report.md:15-19`). |
| `V` | held-out validation apps (validation set) | Protocol-defined usable-corpus validation set; no result artifacts found (`analysis/out/validation_v/protocol.md:1-10`, `:27-29`). |
| `D2` | second development batch | 12 successes, 3 per text-search group (`analysis/out/unseen/protocol.md:60-67`). |
| `tbreakdown` | held-out-app error breakdown | Error breakdown on recorded held-out app outputs (`analysis/out/tbreakdown/protocol.md:1-11`). |

## 1) S1/S2/S3/S4 counts in `corpus_labels_v0.5.csv`; where "758" S1 comes from

Command-observed from `analysis/out/corpus_labels_v0.5.csv` (2,179 rows): `S2=1368, S1=518, S3=286, S4=7` (total 2179).

The "758" S1 figure is from the v0.4/frozen corpus classification, not v0.5:
- `docs/results_consolidated.md:68-74` (v0.4 table): S1 758 (34.8%), S2 1369 (62.8%), S3 45 (2.1%), S4 7 (0.3%), total 2179.
- `docs/s1s4_reviewgate_results.md:79` shows v0.4 (frozen) `758/1369/45/7`; line 111 shows same corpus totals.
- `docs/s1s4_c1c4_tables.md:31` shows `758 (34.8%) ... 1369 ... 45 ... 7`.
- `paper/sections/results.tex:118` states v0.5 corpus-level S1-S4 are 518/1368/286/7 (n=2179); v0.4 gives 758/1369/45/7.
- Drafts using 758: `writeups/Writeup_EASE27.md:155`, `:152`, `:11`; `writeups/Writeup_MSR_Formatted.md:55`; `writeups/Writeup_Final.md:217`.

## 2) S2-labeled repos that also have manual-DI (S3) sites

Using saved v0.5 report aggregates (`corpus/reports_v0.5/*.json`) joined to `analysis/out/corpus_labels_v0.5.csv` labels (command-observed):
- S2 repos total: 1368.
- S2 repos with `manual_di_site_total > 0`: **627**.
- S2 repos with `ambient_state_provider_total > 0`: 123.
- S2 repos with either manual or ambient evidence: 654.

Also, `analysis/out/s3_evidence_v0.5.csv` contains 286 repos and all are labeled S3 (command-observed; 0 overlap with S1/S2/S4 labels). This means the S3-evidence file is not a list of all manual-DI evidence in S2 repos; it aligns with S3-labeled repos.

Interpretation constraint (evidence): S4>S2>S3>S1 precedence means S2 can coexist with S3-like/manual evidence (`extractor/verdict.py:160-178`, `:187-210`; `docs/ast_parser_classification.md:41-43`).

## 3) Pooled recall on held-out apps, and excluding Secure-Sleuths; misses/pairs per app; why 87+68+60 differs from "207 of 221"

Source: `analysis/out/unseen/analyzer_comparison.json` (held-out T section, 24 apps) and `analysis/out/tbreakdown/report.md`/`analysis/out/unseen/t_rung_and_types.md`.

### Per-app (held-out apps, runtime-provider pairs / misses)

| Held-out app | runtime pairs | matched-runtime pairs | TP | FN | FP | pooled recall |
|---|---:|---:|---:|---:|---:|---:|
| ejupi-djenis30__careeros-local | 0 | 0 | 0 | 0 | 0 | n/a |
| rmayen__halotrace | 12 | 12 | 2 | 10 | 10 | 0.1667 |
| toineenzo__tprint | 56 | 56 | 5 | 51 | 51 | 0.0893 |
| Garrettc123__APEX-AI-ENGINE | 3 | 3 | 3 | 0 | 0 | 1.0 |
| oodaooda__watchTower | 120 | 60 | 60 | 60 | 0 | 0.5 |
| edp5__kompagnon-algo | 0 | 0 | 0 | 0 | 0 | n/a |
| moy-boy__agenticdb-registry | 7 | 7 | 7 | 0 | 0 | 1.0 |
| gowrishacv__azure-ai-agent-poc | 2 | 2 | 2 | 0 | 0 | 1.0 |
| ChrysFu__hermes-feishu-a2a | 12 | 12 | 0 | 12 | 12 | 0.0 |
| AmitabhainArunachala__dharma_swarm | 0 | 0 | 0 | 0 | 0 | n/a |
| notarobot63__excerpta | 0 | 0 | 0 | 0 | 0 | n/a |
| Tanush-Jain__kelan | 20 | 20 | 20 | 0 | 0 | 1.0 |
| tbdavid2019__telegram-bot-summary | 2 | 2 | 2 | 0 | 0 | 1.0 |
| Tanishpd__linkedin-insights-microservice | 0 | 0 | 0 | 0 | 0 | n/a |
| Secure-Sleuths__DHRUVA | 304 | 304 | 97 | 207 | 66 | 0.3191 |
| amanjha7783__ai-crime-analytics-platform | 0 | 0 | 0 | 0 | 0 | n/a |
| SquidSec__SquidC5 | 0 | 0 | 0 | 0 | 0 | n/a |
| breim__TAlib-altcoins-api | 0 | 0 | 0 | 0 | 0 | n/a |
| mypaios__mypaios | 0 | 0 | 0 | 0 | 0 | n/a |
| Mmodarre__Lakehouse_Plumber | 0 | 0 | 0 | 0 | 0 | n/a |
| mrwogu__factory-droid-openai | 16 | 16 | 0 | 16 | 8 | 0.0 |
| Thepizzapie__BuildersGate | 6 | 6 | 0 | 6 | 0 | 0.0 |
| Ciiceronee__Ciiceronee | 5 | 5 | 5 | 0 | 0 | 1.0 |
| theSamPadilla__montaj | 0 | 0 | 0 | 0 | 0 | n/a |

(Computed from `analysis/out/unseen/analyzer_comparison.json` T entries; fields `runtime_pairs/matched_runtime_pairs/tp/fn_matched/fn_unmatched/fp_matched`.)

### Pooled recall

- All held-out apps: TP=203, FN=362, FP=147, runtime pairs=565, matched-runtime pairs=505. Pooled recall = 203/(203+362) = **0.3593** (35.93%). Pooled precision = 203/(203+147)=0.58.
- Excluding `Secure-Sleuths__DHRUVA`: TP=106, FN=155, FP=81, runtime pairs=261, matched-runtime pairs=201. Pooled recall = 106/(106+155) = **0.4061** (40.61%). Pooled precision = 106/(106+81)=0.5668.

Cross-check: `analysis/out/tbreakdown/report.md:71-79` gives L5 strict TP 203 / FN 302 / FP 147, strict recall 40.20%, precision 58.00% (and says apps with runtime provider pairs 13 of 24). The denominator difference (362 vs 302) is because `analyzer_comparison.json` FN includes unmatched-route misses (`fn_unmatched`) as well as matched-route misses; tbreakdown states "Matched routes only" for L0-L5 (`analysis/out/tbreakdown/protocol.md:63-66`, `analysis/out/tbreakdown/report.md:3-5`).

### Why 87+68+60 (215) differs from "207 of 221"

- `analysis/out/unseen/t_rung_and_types.md:36` states: "207 of the 221 absent providers are in `Secure-Sleuths__DHRUVA`: `HTTPBearer` 68 (framework security), `_check` 87, `verify_jwt` 60."
- The 207 figure is **Secure-Sleuths only** and is correct by name counts inside Secure-Sleuths: `_check=87`, `HTTPBearer=60`, `verify_jwt=60`, total 207 (command-observed from Secure-Sleuths misses in `analysis/out/unseen/analyzer_comparison.json`).
- The 68 is the **global** HTTPBearer miss count across all held-out apps: Secure-Sleuths has 60 HTTPBearer misses and `mrwogu__factory-droid-openai` has 8 (`analysis/out/unseen/analyzer_comparison.json`, command-observed; also t_rung_and_types notes remaining 14 include `HTTPBearer 8 (mrwogu__factory-droid-openai)` at `:36`).
- Therefore `87+68+60 = 215` wrongly mixes global HTTPBearer (68) with Secure-Sleuths-only `_check` (87) and `verify_jwt` (60), double-counting 8 mrwogu HTTPBearer misses as if they were in Secure-Sleuths. Correct Secure-Sleuths total is `87+60+60 = 207`.
- "207 of 221": 221 is total absent providers across held-out apps (`analysis/out/tbreakdown/report.md:7`, `:11-22`; `analysis/out/unseen/t_rung_and_types.md:24-35`). Remaining 14 absent are Page 6 (`Thepizzapie__BuildersGate`) + HTTPBearer 8 (`mrwogu__factory-droid-openai`) (`analysis/out/unseen/t_rung_and_types.md:36`).

## 4) Lab-PC results for direct/Depends/middleware/container conditions (`study_c1_4/results_5arm_final.md`) + machine/dates/library versions + any real-app run on lab PC?

- File: `study_c1_4/results_5arm_final.md` (RQ3 five-condition DI resolution benchmark). It is marked SUPERSEDED as DI-strategy comparison (Amendment 15, 2026-10-03) and retained as record of measured pre-correction conditions (`study_c1_4/results_5arm_final.md:1-14`).
- Run/date/cells: "Run `main`, completed 2026-10-02. **960/960 study cells + 5 drift references, 0 failures, 0 retries, 0 duplicate cells.** Wall clock 14.13 h." (`:16-18`).
- Hashes/artifacts: config hash `44ae5daf...eabf`; raw `cells.csv` sha256 `d034d06f...a2ed`; per-condition/rate table `latency_by_arm_rate.csv` (`:19-21`).
- Machine: "Single host, 3 server cores, 8-connection SQLite pool. No replication across machines." (`:106`). Validity text says "The machine was effectively constant..." (`:33-35`) but no hostname/CPU model/OS/RAM is recorded in this file. **Host model/CPU/RAM/OS: NOT FOUND in `results_5arm_final.md`.**
- Library/tool versions: **NOT FOUND in `results_5arm_final.md`.** (The file gives no Python/FastAPI/uvicorn/k6/AnyIO versions.)
- Real-app run on lab PC? **NOT FOUND.** This file is ReviewGate-R synthetic benchmark (`HANDOFF.md` context; study_c1_4 is synthetic). Real-app Tier-2 runs are documented as Vultr (`docs/results_consolidated.md:172`) and excluded.

## 5) Did the second development batch (D2) change the extractor in any way?

Evidence indicates D2 was not used to change the frozen extractor:
- D2 is a second development set selected by protocol (`analysis/out/unseen/protocol.md:60-67`), with D2 ordering/selection rules and amendments (`:224-265`).
- Unseen protocol states "No extractor v2.1 or any extractor is run on these apps. Selection uses only corpus metadata and plain text searches..." (`analysis/out/unseen/protocol.md:3-5`).
- `analysis/out/unseen/run_analyzer_t.py:1-3,32-35` says "One allowed frozen v2.1 run on the T successes (and the D2 successes)" and invokes `analysis/out/extractor_v2/v2_1_extract.py` (frozen v2.1 path) to produce outputs under `analysis/out/unseen/analyzer_v21/...`.
- `analysis/out/unseen/analyzer_v21/analyzer_manifest.json` includes D2_g1/g2/g3/g4 and T cells (observed in manifest structure), showing analyzer outputs were recorded; this is an analyzer run, not extractor modification.
- "D2 is not restarted..." appears only as protocol note for pick overlap (`analysis/out/unseen/protocol.md:264-265`).

No evidence found of extractor code edits caused by D2. **Extractor changed by D2: NOT FOUND.**

## 6) Section 2.2 (H1-H3) of `docs/experiment_proposal.md` at commit 8715f12

Command evidence: `git show --name-only 8715f12 -- docs/experiment_proposal.md` shows that file; commit `8715f120571bbe3b9afeac702c9a19d567cd553c` (2026-09-13 16:00:25 +0500).

`docs/experiment_proposal.md` section 2.2 at 8715f12 (`git show 8715f12 -- docs/experiment_proposal.md`, lines around 57-75):

```md
### 2.2 Hypotheses

All four preregistered (fixed before data collection):

- **H1 (resolvable differences):** under a DI-dominated workload (Mode A), mean
  per-request latency and CPU time differ across strategies, at the microsecond
  scale, with S0 fastest.
- **H2 (diminishing returns):** under a realistic workload (Mode B), the
  strategy difference is smaller than the run-level measurement error — i.e.
  the resolver overhead is *practically negligible* relative to handler work.
- **H3 (saturation invariance):** the throughput-saturation knee does not
  differ across strategies beyond run-to-run variability.
- **H4 (resource parity):** mean/peak RSS and CPU utilization differ by < 5%
  across strategies under Mode B; measurable differences are confined to
  Mode A.
```

Note: this version uses S0/S1/S2/S3 naming and includes H4; later text in current workspace references H1-H3 (`analysis/out/oldpaper/reconcile.md:109-116`).

## 7) For 47 added gold rows, was "Yahya independent v0.4 verdict" the parser's output?

Yes, by construction in code/docs:
- `analysis/evaluate_s1s4_327.py:11-18` states: added 47 rows drawn class-stratified from frozen star-stratified sample... "On those rows the two raters hold DIFFERENT views — Zain = reviewer scan, Yahya = the independent v0.4 extractor verdict — so they differ on the uncertain cases."
- `analysis/evaluate_s1s4_327.py:234-239` adds rows with `yahya: parser_v04_label(repo)` and comment "Zain = scan, Yahya = independent v0.4 verdict".
- `docs/peer_review_results.md:15` table row for added 47: Zain scan / Yahya independent v0.4 verdict.
- `docs/peer_review_results.md:118-120` caveat: "The 47 added rows are **not** independent second human judgements: Zain's value is the reviewer scan and Yahya's is the v0.4 extractor verdict..."
- `analysis/out/peer_review_327.json` construction rule includes `added rows -> Zain=scan, Yahya=v0.4` (command-observed).

## 8) 24 held-out apps plus failed installs: stars, size, failure reason

Sources: per-attempt JSONs in `analysis/out/unseen/results/T_B0|T_B1_9|T_B10/*.json` (129 attempt records across the 3 held-out cells, command-observed), stars/py_files from `analysis/out/unseen/scan.json`, success list from each `progress.json`.

### Held-out successes (24)

| cell | app | stars | py_files | successful attempt |
|---|---|---:|---:|---:|
| T_B0 | ejupi-djenis30__careeros-local | 0 | 6 | 1 |
| T_B0 | rmayen__halotrace | 0 | 5 | 2 |
| T_B0 | toineenzo__tprint | 0 | 5 | 1 |
| T_B0 | Garrettc123__APEX-AI-ENGINE | 0 | 2 | 1 |
| T_B0 | oodaooda__watchTower | 0 | 4 | 1 |
| T_B0 | edp5__kompagnon-algo | 0 | 12 | 1 |
| T_B0 | moy-boy__agenticdb-registry | 0 | 3 | 1 |
| T_B0 | gowrishacv__azure-ai-agent-poc | 0 | 6 | 2 |
| T_B1_9 | ChrysFu__hermes-feishu-a2a | 1 | 13 | 1 |
| T_B1_9 | AmitabhainArunachala__dharma_swarm | 1 | 15 | 1 |
| T_B1_9 | notarobot63__excerpta | 1 | 34 | 1 |
| T_B1_9 | Tanush-Jain__kelan | 2 | 13 | 1 |
| T_B1_9 | tbdavid2019__telegram-bot-summary | 2 | 2 | 1 |
| T_B1_9 | Tanishpd__linkedin-insights-microservice | 2 | 4 | 1 |
| T_B1_9 | Secure-Sleuths__DHRUVA | 2 | 194 | 1 |
| T_B1_9 | amanjha7783__ai-crime-analytics-platform | 3 | 32 | 1 |
| T_B10 | SquidSec__SquidC5 | 10 | 2 | 1 |
| T_B10 | breim__TAlib-altcoins-api | 10 | 4 | 1 |
| T_B10 | mypaios__mypaios | 16 | 22 | 1 |
| T_B10 | Mmodarre__Lakehouse_Plumber | 34 | 43 | 1 |
| T_B10 | mrwogu__factory-droid-openai | 44 | 10 | 1 |
| T_B10 | Thepizzapie__BuildersGate | 46 | 3 | 2 |
| T_B10 | Ciiceronee__Ciiceronee | 544 | 226 | 1 |
| T_B10 | theSamPadilla__montaj | 809 | 57 | 1 |

### Failed install/import attempts (held-out T_B0/T_B1_9/T_B10)

| cell | app | stars | py_files | attempt | ok | failure category | failure detail |
|---|---|---:|---:|---:|---:|---|---|
| T_B0 | 1wgrumph__citypulse-austin | 0 | 4 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | Akshays-2006__enterprise-doc-intelligence | 0 | 10 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | Alaa-Eldeen-Essam__Nile-Connect-Support-AI | 0 | 5 | 2 | False | missing env/secret | KeyError: 'GOOGLE_API_KEY' |
| T_B0 | Alteoziel__Shadow-AI-Gateway | 0 | 6 | 2 | False | needs db/external service | "No such file or directory: '/etc/llm-gateway/config.json'" |
| T_B0 | AnudeepPasupuleti__Copadosupport | 0 | 6 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | NeuroticGamer99__healthspan | 0 | 6 | 2 | False | missing env/secret | OSError: HUGGINGFACE_TOKEN not found in environment. Set it in .env or export it. |
| T_B0 | ROJIT270__DSANexus_Capstone | 0 | 28 | 2 | False | needs db/external service | ModuleNotFoundError: No module named 'sqlalchemy' |
| T_B0 | SEO-Dynamics__Wind-Turbine-Predictive-Maintenance-Platform | 0 | 52 | 2 | False | needs db/external service | Database connection failed: (psycopg2.OperationalError) connection to server at "127.0.0.1", port 5432 failed: C... |
| T_B0 | Zapolskikh__daily-rent-web | 0 | 1 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | bdjoseluis__toDo-app-backend-fastapi | 0 | 11 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | cameronhallau__Sprinter-OSS | 0 | 9 | 2 | False | needs db/external service | MongoDB connection failed: localhost:27017: [Errno 111] Connection refused... |
| T_B0 | ddklein__festlist | 0 | 23 | 2 | False | needs db/external service | pydantic_core._pydantic_core.ValidationError: 4 validation errors for Settings |
| T_B0 | dewdewdewangel__TechDocAI | 0 | 10 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | edwin-okun__smart-weather | 0 | 3 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | efigueroaa1-cpu__agentdesk | 0 | 1 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | granules-india-limited__NYRA-Dev | 0 | 12 | 2 | False | other | RuntimeError: Failed to import API routers: cannot import name 'ItemScope' from 'backend.models' |
| T_B0 | ifelsedotonestd__lens | 0 | 5 | 2 | False | missing env/secret | pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings |
| T_B0 | jupes__game-guide-ai | 0 | 13 | 2 | False | other | ImportError: cannot import name 'Undefined' from 'pydantic.fields' |
| T_B0 | liu-kan__pdf2othersAPI | 0 | 23 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | lsst-sqre__jira-data-proxy | 0 | 4 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | mateoclarke__naba-membership | 0 | 10 | 2 | False | needs db/external service | sqlalchemy.exc.OperationalError: (sqlite3.OperationalError) unable to open database file |
| T_B0 | michaelmcnicholl__Engineering-Intelligence-Platform- | 0 | 2 | 2 | False | missing env/secret | pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings |
| T_B0 | nana4rider__face-detector | 0 | 4 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | olivierouellet__Splouch | 0 | 3 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | pgomez35__webhook | 0 | 6 | 2 | False | other | IndentationError: unexpected indent (backend/routers/recibido.py, line 258) |
| T_B0 | sueun-dev__open-seed | 0 | 1 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | sywung__local-jarvis-macos | 0 | 11 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | teaching-practice-lab-oral__oral | 0 | 5 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | vaibhav-dev-arch__aiops | 0 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B0 | wangmeiwen__hypertension-kg-qa | 0 | 25 | 2 | False | needs db/external service | neo4j.exceptions.ServiceUnavailable: Couldn't connect to localhost:7687... |
| T_B0 | willcassell__scorched | 0 | 2 | 2 | False | other | pydantic.errors.PydanticUserError: `regex` is removed. use `pattern` instead |
| T_B0 | xfenix__archdocs | 0 | 32 | 2 | False | needs db/external service | OSError: API_DB_PATH env var is not set |
| T_B0 | AdilsonLopes__VoteBem | 0 | 91 | 1 | False | other | install budget exceeded |
| T_B1_9 | davide-ferraro-dodo__portfolio-ai-backend | 1 | 4 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | adegroat__product-recommendation-chatbot | 1 | 7 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | yige999__paper-visualizer | 1 | 4 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | ArthasJax__TGWatch | 1 | 7 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | mikiyas-girma__paybridge | 1 | 85 | 2 | False | other | ImportError: cannot import name 'Undefined' from 'pydantic.fields' |
| T_B1_9 | 0x0funky__aura | 1 | 26 | 2 | False | needs db/external service | Redis error 111 connecting localhost:6380. Connection refused. |
| T_B1_9 | MoistyMonsoonMods__MESGateway | 1 | 11 | 2 | False | missing env/secret | pydantic_core._pydantic_core.ValidationError: 1 validation error for GatewaySettings |
| T_B1_9 | miguelmurga__nyx_core | 1 | 81 | 2 | False | needs db/external service | Exception: PYME_DB_SECRET no está configurado |
| T_B1_9 | CryptoCOB__Jericho | 1 | 142 | 2 | False | other | RuntimeError: Working outside of application context. |
| T_B1_9 | Vraj-Tank__AI-Based-Attendance-System-using-Computer-Vision | 1 | 5 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | doryang1019__WFM-system | 1 | 12 | 2 | False | other | ModuleNotFoundError: No module named 'pandas' |
| T_B1_9 | Nekoyue__SillyTavernClub | 1 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | MarioMastr__vix-cobra-ai-trader | 1 | 13 | 2 | False | needs db/external service | pydantic_core._pydantic_core.ValidationError: 4 validation errors for Config |
| T_B1_9 | bhanuprasanna2005__automated-cicd-pipeline-simulator | 2 | 3 | 2 | False | other | pydantic.errors.PydanticUserError: `regex` is removed. use `pattern` instead |
| T_B1_9 | sinofeng__DeepFund | 2 | 18 | 2 | False | needs db/external service | UnboundLocalError: cannot access local variable 'logger' where it is not associated with a value |
| T_B1_9 | wenlianghuang__stocks_news_agent | 2 | 10 | 2 | False | other | ModuleNotFoundError: No module named 'dotenv' |
| T_B1_9 | Axionis47__uniinfo-aggregator | 2 | 24 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | wangbn99__traffic-vlm-system | 2 | 53 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | alrik11es__offline-tts | 2 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | rsomcio__promptforge | 2 | 8 | 2 | False | missing env/secret | pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings |
| T_B1_9 | garvit1166__legal-chat-bot | 2 | 36 | 2 | False | other | OSError: We couldn't connect to 'https://huggingface.co' to load the files... |
| T_B1_9 | upstash__context7-skills | 2 | 20 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | PradeepaKandasamy__Simple-Job-Board-Application | 2 | 5 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | chungchihhan__rss-tldr | 2 | 5 | 2 | False | other | RuntimeError: Directory 'static' does not exist |
| T_B1_9 | Aryan-202__Hotel-Chat-Bot | 2 | 9 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | cyprus09__autosend | 2 | 19 | 2 | False | other | pydantic_core._pydantic_core.ValidationError: 1 validation error for MailSettings |
| T_B1_9 | shiningsun1988__VeriFact | 2 | 28 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | hamzakat__url-phishing-detector | 2 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | joelmbaka__swiftsend | 2 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'dotenv' |
| T_B1_9 | marketcalls__openalgo | 3 | 281 | 2 | False | needs db/external service | RuntimeError: 'cryptography' package is required for encrypted authentication |
| T_B1_9 | mitsuha0258__meet-planner-mcp | 3 | 4 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | Ankit-yadav9838__Smart_email_assistant | 3 | 6 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | timkrans__spec-kit-mcp | 3 | 15 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | accaruto__AIMadeMeDoIt | 3 | 25 | 2 | False | private/unavailable dep | No module named 'agents' (plus missing fastapi/pydantic/dotenv) |
| T_B1_9 | NaimTheDev__NewsSage | 3 | 3 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B1_9 | psmrishi__ask-whatsapp-chat-using-whatsapp-web-js-mcp-langchain-ai | 3 | 2 | 2 | False | needs db/external service | sqlite3.OperationalError: unable to open database file |
| T_B1_9 | 0xLaylo__pactus-wallet | 3 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | karaposu__ahesk | 10 | 50 | 1 | False | other | install budget exceeded |
| T_B10 | tatsuiman__claude-code-sdk-python | 10 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | rajanarahul93__prompt-optimizer | 10 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | PhilipiGomes__review-classification-nlp | 10 | 14 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | ecodelearn__I.A.R.A | 10 | 61 | 2 | False | needs db/external service | sqlite3.OperationalError: unable to open database file |
| T_B10 | getzep__graphiti-sample-mcp | 12 | 1 | 2 | False | other | ModuleNotFoundError: No module named 'dotenv' |
| T_B10 | Redtius__SynapseRAG | 12 | 41 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | lbovet__docling-fast-server | 12 | 1 | 2 | False | needs db/external service | FileNotFoundError: [Errno 2] No such file or directory: '/opt/app-root/src/.EasyOCR' |
| T_B10 | mkm29__stock-trader | 13 | 50 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | Oqura-ai__oqura-ai | 13 | 20 | 2 | False | missing env/secret | pydantic_core._pydantic_core.ValidationError: 9 validation errors for Settings |
| T_B10 | luandro__api-avisos | 14 | 5 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | t4skforce__DeepVault | 15 | 14 | 2 | False | other | ModuleNotFoundError: No module named 'deepvault' |
| T_B10 | BunsDev__anycrawl | 15 | 1 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | zinohome__DiffSense | 15 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | bhaskatripathi__pdfGPT | 15 | 1 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | mattmmtt__ai-resume-screener-FastAPI | 16 | 4 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | amaralkaff__saas_email_marketing | 18 | 20 | 2 | False | other | pydantic.errors.PydanticUserError: `regex` is removed. use `pattern` instead |
| T_B10 | maxfraieho__mcp-server-mother-skills | 20 | 11 | 2 | False | other | ModuleNotFoundError: No module named 'runtime' |
| T_B10 | adeelahmad__book-inventory | 20 | 15 | 1 | False | other | install budget exceeded |
| T_B10 | MSNP1381__kaggle-fst | 20 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | Shy2593666979__Agentic-RAG-Framework-for-legal | 22 | 50 | 2 | False | needs db/external service | ModuleNotFoundError: No module named 'src.monitoring.langfuse_config' |
| T_B10 | 3choff__FESTIfr | 22 | 20 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | spaceghost69__yt-knowledge-extractor | 23 | 9 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | Cheng-hun-gu-ren__TianshanNet | 24 | 13 | 1 | False | other | install budget exceeded |
| T_B10 | bigsk1__voice-chat-ai | 26 | 41 | 2 | False | missing env/secret | ValueError: Required character configuration is missing. |
| T_B10 | tryolabs__video-qna | 27 | 5 | 2 | False | other | FileNotFoundError: [Errno 2] No such file or directory: '/usr/local/lib/python3.11/site-packages/opik/integrations/adk/llm_response_wrapper.py' |
| T_B10 | JD488__chatLLM | 29 | 8 | 2 | False | needs db/external service | RuntimeError: Failed to connect to ollama. Please check that ollama is downloaded... |
| T_B10 | splinter21__speaches | 32 | 47 | 2 | False | missing env/secret | pydantic_core._pydantic_core.ValidationError: 1 validation error for WhisperConfig |
| T_B10 | skryptic0__Echelon | 33 | 28 | 2 | False | other | ModuleNotFoundError: No module named 'core' |
| T_B10 | VikParuchuri__surya-old | 33 | 25 | 2 | False | other | RuntimeError: Error in '/app/app/main.py', line 13: torch.cuda.is_available() ... |
| T_B10 | TeeZeeSak__Medi-Care_AI | 34 | 2 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | prarit1996__readtomyshoe | 35 | 23 | 2 | False | other | ModuleNotFoundError: No module named 'rtms' |
| T_B10 | lastmile-ai__openai-agents-mcp | 40 | 9 | 2 | False | other | ModuleNotFoundError: No module named 'openai_agents_mcp' |
| T_B10 | jtzr__ai4edu_new | 42 | 29 | 2 | False | other | ModuleNotFoundError: No module named 'fastapi' |
| T_B10 | yihong1120__Construction-Hazard-Detection | 42 | 95 | 1 | False | other | install budget exceeded |

Note: "attempt" is the recorded attempt outcome in the per-repo result JSON (`analysis/out/unseen/results/*/*.json`, key `attempt` / `failure_category` / `failure_detail`). Success/failure summary counts by cell are in `analysis/out/unseen/truth_report.md:11-38`.

## 9) Parser-vs-gold kappa using only rows labeled by humans without the parser

Source construction: `analysis/evaluate_s1s4_327.py:11-29,304-336` and `analysis/out/peer_review_327.json` (command-observed construction). I recomputed from the saved inputs (`review_results/merged/per_repo_labels.json`, `review_results/peer_review_kit_zain_new/S1S4_280.xlsx`, `analysis/out/ai_review_scan.csv`, `analysis/out/sample.json`, saved parser reports v0.4/v0.5) using the same construction logic (command-observed).

Rows total 327. Gold rule: agreement kept; disagreement -> reviewer scan (`docs/peer_review_results.md:67-76`, `evaluate_s1s4_327.py:304-314`).

### Exclusions (for "rows labeled by humans without the parser")

Excluded 100 rows total (categories):
- 36: added rows where Yahya is v0.4 parser verdict and Zain cell is scan (`added_row_yahya_is_v04_parser`, `zain_imputed_scan`).
- 11: added rows (Yahya parser) with disagreement adjudicated by scan (`added_row_yahya_is_v04_parser`, `gold_adjudicated_by_scan`, `zain_imputed_scan`).
- 28: kit rows where Zain was imputed by scan.
- 7: kit rows where both Zain and Yahya were imputed by scan.
- 7: kit rows where Zain imputed and gold adjudicated by scan.
- 6: kit rows where Yahya was imputed by scan.
- 5: kit rows where both humans labeled but disagreed and gold was adjudicated by scan.

Rationale: "without the parser" excludes the 47 added rows because Yahya's added-row label is the v0.4 parser verdict (`evaluate_s1s4_327.py:16-18,234-239`; `docs/peer_review_results.md:15,118-120`). "Labeled by humans" excludes imputed cells (42 Zain + 13 Yahya undefined cells replaced by reviewer scan; `docs/peer_review_results.md:19-22`).

### Recomputed parser-vs-gold (saved v0.5 parser labels vs gold)

| Row set | n | agreement | Cohen kappa | kappa 95% bootstrap CI | Gwet AC1 | AC1 95% bootstrap CI |
|---|---:|---:|---:|---:|---:|---:|
| All 327 (includes added/parser-sourced Yahya rows and scan-imputed cells) | 327 | 91.13% | 0.8064 | [0.7473, 0.8641] | 0.8954 | [0.8549, 0.9316] |
| Both-human kit rows only (no added rows, no imputed Zain/Yahya cells; disagreements adjudicated by scan remain) | 232 | 90.09% | 0.7788 | [0.7078, 0.8528] | 0.8837 | [0.8305, 0.9287] |
| Both-human kit rows with human agreement only (also excludes 5 scan-adjudicated disagreements) | 227 | 89.87% | 0.7663 | [0.6957, 0.8387] | 0.8818 | [0.8325, 0.9247] |

The strictest "human-labeled without parser" set is n=227 (excludes 47 added parser-sourced rows, 48 imputed-cell rows, 5 scan-adjudicated disagreements; overlap accounted in category list above).

## Evidence gaps / NOT FOUND

- Hostname/CPU model/RAM/OS for `study_c1_4/results_5arm_final.md`: NOT FOUND.
- Library/tool versions for `study_c1_4/results_5arm_final.md`: NOT FOUND.
- Real-app run on lab PC: NOT FOUND (real-app Tier-2 evidence is Vultr/cloud).
- Any extractor code change caused by D2: NOT FOUND (frozen v2.1 run recorded instead).
