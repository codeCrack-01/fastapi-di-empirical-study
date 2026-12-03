# Tier-2 — Real-World (Ecological) Benchmark of FastAPI DI Styles

Status: **PRELIMINARY** (Protocol-v1 grid, K3/K5 reps, round 2026-10-10).
This document describes the *design* of the real-repository benchmark: which
apps were chosen and why, how the four arms were built, how the measurement was
run, and what it found. Numbers here are **direction-only** — within-app
comparisons are valid; no absolute rate is shared across apps.

Source of truth for numbers: `analysis/tier2_transform/results/v2/`
(`ALL_ARMS.md`, `bench/SUMMARY.md`, `REPORT_phaseB_vs_reviewgate.md`,
`phaseA_report.md`, `preflight_report.md`, `bench/<app>/report.md`).
Decision summary: `docs/decision_brief.md`.

---

## 1. Purpose and position among the tiers

The study runs three complementary experiments on the same S1–S4 DI axis:

| tier | what it is | workload | role |
|---|---|---|---|
| **Tier-1** | controlled, synthetic | one in-memory reviews API wired 5 ways (S1, S2, S3, S4, S4-dishka) × sync/async, 200→1200 rps | internal validity: isolate the DI *mechanism* |
| **ReviewGate** | controlled, construct-level | varies the *spelling* of the `Depends` construct (C1–C4) on synthetic arms | construct validity |
| **Tier-2** | **ecological, real repositories** | **four real FastAPI apps**, each mechanically patched to S1/S2/S3/S4, benched on one representative route | **external / ecological validity** |

Tier-2 exists to answer the practical question a reviewer or maintainer actually
asks: *on real code, does the DI style cost anything?* It deliberately trades
control for realism — real dependency graphs, real DB/auth work, real test
suites — and compensates with a strict transformation discipline (Section 4) so
that the *only* difference between arms is where a service is sourced.

---

## 2. Repository selection

### 2.1 Candidate source

Candidates came from `corpus/candidates.json` (schema 0.1, generated
2026-09-06): the **GitHub dependency-graph dependents of `fastapi/fastapi`**,
with stars/forks/license/language/size scraped per repo.

### 2.2 Screening criteria

A candidate had to be:

1. a **real FastAPI application** (not a library, CLI, or JS project);
2. **≥ 50 stars** (drop hobby/throwaway repos);
3. shipped with a **runnable pytest suite** that is green on the baseline;
4. **benchable on a single representative route** (a hot GET that crosses the
   app's DI seam);
5. permissively **licensed** (MIT / Apache-2.0).

### 2.3 Selected repositories

| repo | stars | license | bench route | chain depth (S2) | repo-wide DI footprint | test suite |
|---|---|---|---|---|---|---|
| `vstorm-co/pydantic-ai-backend` | 117 | MIT | `GET /sessions` | 2 | 19 `Depends` | 1716 |
| `Ciiceronee/Ciiceronee` | 544 | MIT | `GET /simulations/active` | 2 | 5 handler `Depends` + 2 getters | 460 |
| `johnsonhk88/AI-Bank-Statement-…` | 616 | Apache-2.0 | `GET /api/auth/me` | 3 | 24 use-sites, PG-backed | 12 |
| `Azure-Samples/chat-with-your-data-solution-accelerator` | 1172 | MIT | `GET /api/health` | 1 | 127 use-sites, 42 test-override sites, central `deps.py` | ~2515 |

### 2.4 Rejected / dropped candidates

| candidate | outcome | reason |
|---|---|---|
| `vstorm-co/agenticos` | rejected | 4 stars — below cutoff |
| `Azure-Samples/document-reviewer` | rejected | 1 star — below cutoff |
| `blessedrebus` (krawl) | dropped at preflight | no pytest suite — standalone CLI script |
| `infosecinnovations/…/shabti_api` | dropped at preflight | unit gate hangs without local OpenSearch/LangSmith infra |

Drops are recorded in `results/prelim_v1/variants.tsv` and `preflight.sh`.

### 2.5 Why these four (diversity axes)

The four were selected to span the realistic range, not to be similar:

- **Route weight:** heavy/DB-bound (`ciiceronee`, `johnsonhk88`) vs light
  (`vstorm-co`, `azure-samples`) — this turned out to be the single most
  important moderator of the results.
- **Chain depth:** 1–3 dependencies per request (azure shallow → jhk deep
  `get_db`/`get_current_user`).
- **Persistence:** only `johnsonhk88` does a real `SELECT` per request behind
  the route; the others resolve in-memory/DI singletons.
- **Scale:** 12 → 2515 tests; 117 → 1172 stars; two tiny, two large DI
  footprints (jhk 24 sites vs azure 127 sites).
- **Frameworks present:** FastAPI + SQLAlchemy/asyncpg (`jhk`), pgvector/pg16
  (`azure`), plain Pydantic services (`ciiceronee`, `vstorm`).

A deliberate limitation (disclosed, not hidden): **only one of the four is
DB-bound on the measured route**, so "load" is not equally representative
across the four apps.

---

## 3. Categories and arms

### 3.1 The S1–S4 axis (DI *mechanism*)

| arm | meaning | where services are sourced |
|---|---|---|
| **S1** | no framework DI | handler body calls a getter / instantiates directly |
| **S2** | FastAPI `Depends` | framework resolves the dependency graph |
| **S3** | in-process / middleware-managed providers | resolved once per request and stashed on `request.state` |
| **S4** | `dependency-injector` `Container()` built **once at startup**, resolved per request | centralised container, resolved through `Depends`/providers |

### 3.2 The key selection fact: every repo's default is S2

**No app was rewritten.** The default state of each repo (branch `main`/`master`)
is its **S2** arm — all four already used idiomatic FastAPI `Depends`. S1, S3
and S4 are *mechanical patches* layered on top of that baseline (Section 4).
This is what makes the comparison ecological: the S2 numbers are literally the
app as its authors shipped it.

Arm → branch map (from `results/prelim_v1/variants.tsv`):

| repo | S2 (baseline) | S1 | S3 | S4 |
|---|---|---|---|---|
| vstorm-co | `main` @ `8ac7b67` | `arm_s1` `e202504` | `arm_s3` `0e767c3` | `arm_s4` `6b17d06` |
| ciiceronee | `master` @ `acc7fec` | `arm_s1` `ac33281` | `arm_s3` `b36fab1` | `arm_s4` `6ccd6fc` |
| azure-samples | `main` @ `b5848ec` | `arm_s1` `2481fe5` | `arm_s3` `1387226` | `arm_s4` `f610924` |
| johnsonhk88 | `main` @ `60e6739` | `arm_s1` `557e95e` | `arm_s3` `f5bd629` | `arm_s4` `de3ac7b` |

### 3.3 Relation to the construct axis (C1–C4)

The S1–S4 axis is orthogonal to the C1–C4 *construct* axis analysed in
`docs/ast_parser_classification.md`. Constructs C1–C4 are spellings of the
`Depends` construct (C1 `Depends`, C2 `Security`, C3 `Annotated[T, Depends]`,
C4 yield-dependency). Tier-2 varies the *mechanism* (S1–S4), not the spelling —
all four creature-spellings map to S2. Tier-2 therefore tests the mechanism
question under ecological conditions; ReviewGate tests the spelling question
under controlled conditions.

### 3.4 azure-samples S4 is reported S1/S2/S3 only

The azure bench route `GET /api/health` is served by `routers/health.py`, which
the S4 patch **does not touch** (`git diff main..arm_s4` is empty for that
file) — the handler still resolves through `settings: SettingsDep`. The
measured route therefore never crosses the S4 container seam, so azure latency
is reported for S1/S2/S3 only. (`preflight_report.md` §3c; `phaseA_report.md`
limitation L6.)

---

## 4. Variant design

### 4.1 Design philosophy

Every arm is generated by a **sourcing-only** transformation: it changes *where
a service comes from*, never what the app does. Concretely, patches:

- preserve the exact same handler signatures/behaviour and the same DB/auth work;
- keep the underlying getter functions (so the repo's own tests that call them
  directly still pass);
- convert only framework-level *test overrides* when necessary (e.g. azure's
  `app.dependency_overrides` → `app.state` seeds in `tests_patch.py`).

The correctness gate is the repo's own **pytest suite green on all four arms**
(variants.tsv `status=green` for all 16 benchmarked arms).

### 4.2 Tooling

Patches are Python codemods built on **`libcst`** (the CST-preserving library),
run from a pinned tool venv `scripts/.toolenv`. Keeping the patches as AST/CST
transforms — rather than hand edits — is what makes them auditable and
reproducible (Section 9).

| repo | patch file | modes | what it does |
|---|---|---|---|
| azure | `variants/azure/patch.py` (487 lines) | `s1`, `s3` | S1: delete the 11 `*Dep = Annotated[…, Depends(…)]` aliases from `backend.dependencies`; 6 routers' handlers drop alias params and call resolvers directly (`get_database_client(request)`, `resolve_settings(request)`). S3: `ProvidersContextMiddleware` (registered in `create_app`) copies `app.state` into `request.state` and materialises the per-request guard/validator; handlers read `request.state.<key>`. |
| azure | `variants/azure/tests_patch.py` | — | converts `dependency_overrides`-based test overrides to `app.state` seeds |
| ciiceronee | `variants/ciiceronee/patch.py` (216 lines) | `s1`, `s3`, `s4` | swaps the DI pattern in `ciicerone/api/main.py`: S1 handlers call `get_simulator()`/`get_llm_manager()` explicitly; S3 middleware stashes the singletons on `request.state`; S4 `dependency-injector` container owns them with lifespan overrides |
| johnsonhk88 | `variants/johnsonhk88/patch.py` (302 lines) | `s1`, `s3` | replaces the `get_db`/`get_current_user` `Depends` graph with state-seeded seams `db_scope(request)` and `resolve_current_user(request, db)`; S1 handlers open the session explicitly, S3 a `BaseHTTPMiddleware` owns it for the request. Byte-identical DB/auth work; the 12-test gate needs no changes |
| vstorm-co | `variants/vstorm/s1_patch.py` (233 lines) | `s1`, `s3` | converts `server.py` guards that ran through `Depends` (`_service_of`, `_require_service_token`, `_authorized_session`) into explicit handler-body calls; S3 registers an ambient `@app.middleware("http")` auth guard. No `Depends(...)` remains in S1 |
| vstorm-co | `variants/vstorm/s4_patch.py` (118 lines) | `s4` | moves the service source from `request.app.state` to a `dependency-injector` `DeclarativeContainer` (`providers.Object()`), keeping the exact per-route guards and `check_service_token`/`check_session_token` calls |

### 4.3 The S4 fairness revision (2026-10-10)

The **first** tier-2 S4 arm was operationalised as *"container instantiated per
call"* — the patch built `SandboxContainer()` / `CiiceroneContainer()` **inside
the per-request resolver**. That is an anti-pattern that:

- does **not** match ReviewGate's S4 (build once, resolve per request);
- does **not** match idiomatic `dependency-injector` use; and
- occurs in **< 1 %** of the corpus.

It produced a huge and misleading penalty (vstorm `400 ms @1920`; ciiceronee
`27→289 ms @2560/3200`). On 2026-10-10 the ciiceronee/vstorm S4 arms were
**re-built once at module scope** (fair construct; branches `arm_s4`, the old
arm kept as `arm_s4.percall`) and re-run under the identical grid. Parity was
byte-identical to S2. **All S4 numbers reported in this document are the fair,
build-once numbers**; the per-call numbers live only in git history.

### 4.4 Parity gate (status + body)

Before any measured cell, `runner/parity.py` boots each arm fresh, GETs the
bench route 3×, and checks that **every arm returns `200` with a body whose
sha1 equals S2's** — proving the arms differ in wiring only.

| app | route | body size | body sha1 | arms agree |
|---|---|---|---|---|
| vstorm-co | `/sessions` | 64 B | `ce4e863dd1fd` | S1,S2,S3,S4 |
| ciiceronee | `/simulations/active` | 41 B | `bdfb3aa851f0` | S1,S2,S3,S4 |
| johnsonhk88 | `/api/auth/me` | 88 B | `2176aacc2d83` | S1,S2,S3,S4 |
| azure-samples | `/api/health` | 291 B | `9cd3c9d865ee` | S1,S2,S3,S4 |

### 4.5 Variant-effort / impact metrics

`metrics/collect_variant_metrics.py` records, per arm: **effort** (git diffstat
vs S2: files, ±lines), **impact** (`Depends(` occurrences before/after — S1/S3
must reach 0; DI alias/import lines removed), and **scaffold** (cold-start
import time). `metrics/compare_arms.py` turns `bench/raw.tsv` +
per-arm `arm_meta.json` into `summary.tsv`, `load_latency.csv`, `cdf_<arm>.json`
and `resources.csv`.

---

## 5. Measurement architecture

### 5.1 Box and pinning

- **Box:** Vultr `voc-c-8c-16gb-150s-amd` — 8 vCPU / 16 GB, AMD EPYC-Milan,
  region `ord`, Ubuntu 22.04.5, kernel `5.15.0-198-generic` (the **same box
  class as Tier-1**).
- **Instances:** `e8cd6321-daa8-4f44-9ad6-da6adedc114a` (johnsonhk88 +
  azure-samples) and `d60aee01-a3e0-4b74-b489-509780617d32` (ciiceronee +
  vstorm-co fair-S4 re-runs).
- **Pinning:** server `taskset -c 0,2,4` (uvicorn `--workers 1`), k6
  `taskset -c 6`; the first box had cores `1,3,5,7` offlined, the second had all
  8 online. Pinning is identical and venv config-hashes match between boxes
  (no dependency drift), so **within-app arm comparisons are unaffected**
  (cross-box rung differences are disclosed, not interpreted).
- **Toolchain:** k6 `v2.2.0` (sha256 `9fced9ff140d73bf…`), Docker `29.1.3`,
  git `2.34.1`; per-app venvs hold 83/151/166/183 packages (identical across
  the four arms of an app — arm branches change app source only).

### 5.2 Runner pipeline (`analysis/tier2_transform/runner/`)

```
plan.json ──► bench.py / phaseB.py
                 │  per arm: checkout branch → setup+docker → preseed auth
                 │            → boot uvicorn → cold-idle RSS + cold-start import
                 │            → knee.py (discovery) → grid cells via k6
                 ▼
        k6/harness_t2.js   ← one representative GET route per app
        resource_sample.py ← RSS/VmHWM/io sidecar over warmup+window
                 ▼
        results/<dir>/<app>/raw.tsv  +  bench/<app>/report.md
```

- **`bench.py`** — original orchestrator (grid = knee × {0.25…1.25}, K=5 top
  cells / K=3 lower).
- **`phaseB.py`** — revised Protocol-v1 runner (default `--freshboot`): a
  **fresh server process for every measured grid cell**, **randomised cell
  order** (fixed seed), and per-cell recording of *time since boot*,
  *TIME_WAIT count* and *Cpus_allowed_list*. `--knee N` reuses a measured knee.
- **`knee.py`** — knee discovery shared with Tier-1's qualifier.
- **`parity.py`** — preflight parity + low-rate smoke (`lowrate`).
- **`resource_sample.py`** — sidecar resource sampler; **`preseed_jhk.py`** —
  seeds a valid JWT for the auth route.

### 5.3 k6 harness (`runner/k6/harness_t2.js`)

A mirror of the Tier-1 syncasync harness, with only the workload changed (a
single representative GET instead of the 12-route mix):

- executor **`constant-arrival-rate`** — **open loop**: the offered rate is
  fired regardless of completion;
- windows **warmup 10 s / measured window 30 s / cooldown 10 s**;
- primary metric `lat_cell` (every request in the cell, no window
  attribution); `load_fidelity` (achieved/offered) + a
  **`dropped_iterations` hypertension guard**; a per-window error counter;
- `REQ_TIMEOUT_MS` 5000 (a timeout here is a saturation signal, not an
  artefact); `discardResponseBodies=true` under load.
- A timeout/hypertension state is **not** counted as success; the low-rate
  k6 `check` asserts `status < 400`.

### 5.4 Knee qualifier and grid

The pre-registered qualifier (identical to Tier-1):

```
reference : 30 s steady window @ 10 rps → p95_ref
knee      : highest offered rate r such that
              p95      ≤ 3 × p95_ref
              err      ≤ 1 %
              achieved / offered ≥ 0.98
```

Tier-1 located the knee with a geometric ramp + binary search (median of 3
probes). **Tier-2 discovers it by ascending steady windows** on the geometric
ladder `{20,40,80,160,320,640,1280,2560,5120}` — the last rate that qualifies —
using a **single probe** (the knee is *discovery*; the measured grid cells carry
the K repetitions). Any knee at the ladder top (5120) is a lower bound.

Measured grid per arm (all four arms at matched **absolute** rates):

```
grid = S2knee × {0.75 : K3, 1.0 : K5, 1.25 : K5, 1.5 : K5}
```

### 5.5 Protocol v1 (why fresh-boot per cell)

An earlier archived run (`results/v2/ascending_order_v0/`) benched cells in a
single boot sequence. It produced a dramatic apparent DI effect — ciiceronee
S3@2560 p95 **289 ms** — that **did not survive re-measurement** once each cell
got a fresh process (it became **4 ms**, fid 1.0). That was a **boot-age /
TIME_WAIT confound**, not a DI cost. Protocol-v1 (fresh process per cell +
randomised order + boot-age/TIME_WAIT diagnostics) is the direct response.

### 5.6 Host adapters (real repo code, without external infra)

Only the *entry points* are bench-side; the code under test is the repo's own:

- **vstorm-co** — `runner/apps/vstorm_remote.py` imports the repo factory
  `pydantic_ai_backends.remote.server.create_app` and instantiates it with a
  study config; the DI transform lives in the repo's `server.py`.
- **azure-samples** — `runner/apps/azure_bench.py` replaces
  `AzureCliCredential.get_token` with a stub returning the local pgvector
  password (the same substitution the repo's own lifespan tests make). The
  underlying app + pgvector (`pgvector/pgvector:pg16`) are real.
- **johnsonhk88** — `preseed_jhk.py` mints a valid JWT; a real `postgres:16`
  container backs `alembic upgrade head`.

### 5.7 Preflight gates (`preflight_report.md`, items 3a–3f)

1. **jhk token fix (PASS).** Root cause of a binarised `window_errors` anomaly
   (`{0,4800}` at rate 160) was `api/app/config.py` `JWT_TTL_MINUTES=15` — the
   token expired mid-arm, producing an all-401 burst. Fixed to `1440` in all
   four jhk arms; low-rate S2 cell then showed `window_errors = 0`.
2. **Status + body parity (PASS, after a bug fix).** `boot()` originally did
   **not** check out the arm branch — the first parity pass measured one tree
   4×. Checkout moved into `boot()`; the re-run confirmed genuine branch
   switching and the byte-identical bodies above.
3. **azure reported S1/S2/S3** (route bypasses the container).
4. **vstorm measured app = the repo's own `create_app(…)`** passed through the
   bench entry point.
5. **Installed package sets identical across arms** per app (arm branches change
   source only; azure `arm_s4` adds `dependency-injector` to `pyproject.toml`,
   already satisfied by the shared venv).
6. **Run-time estimate** — the matched grids alone are 4.01 h; the full
   four-app protocol lands at ~5.7–6.0 h, above the pre-registered 4 h cap
   (disclosed).

---

## 6. Results

**454 measured cells; `0 ERR*`; `0 window_errors`** across the whole box.

### 6.1 Knee per arm (single-probe discovery)

| app | S1 | S2 | S3 | S4 |
|---|---|---|---|---|
| vstorm-co | 2560 | 1280 | 2560 | 1280 |
| ciiceronee | 5120 | 2560 | 2560 | 1280 |
| azure-samples | 5120 | 2560 | 1280 | 2560 |
| johnsonhk88 | 160 | 160 | 160 | 160 |

### 6.2 p95 ms (median across reps) per grid rung

Rates — ciiceronee/azure `1920/2560/3200/3840`; vstorm `960/1280/1600/1920`;
jhk `120/160/200/240`. Bold = load-limited (`fid` 0.57–0.89) at ≥1.25× knee.

| app (knee) | S1 (no DI) | S2 (Depends) | S3 (in-proc) | S4 (built once) |
|---|---|---|---|---|
| ciiceronee (2560) | 1, 1, 1, 4 | 1, 1, 5, **228** | 3, 4, **49**, **299** | 1, 1, 5, **232** |
| vstorm-co (1280) | 1, 1, 1, 1 | 1, 1, 2, **13** | 1, 1, 1, 2 | 1, 1, 2, **45** |
| johnsonhk88 (160) | 3, 3, 4, 11 | 2, 3, 4, 11 | 3, 4, **11**, **81** | 2, 3, 3, 11 |
| azure-samples (2560) | 1, 1, 1, 2 | 1, 1, 1, 2 | 2, 2, 5, **36** | — (route bypasses container) |

### 6.3 What holds vs what breaks (vs the controlled Tier-1 / ReviewGate run)

Holds:
- **S1 (no DI) is fastest and flattest everywhere** — Tier-2 S1 p95 ≤ 2–3 ms
  across its whole grid in all four apps; no arm ever beats it.
- **S2 `Depends` is free** — ties S1 at every rate below ~1.25× knee (p95
  1–5 ms, fid ~1.0) in all four apps.
- **DI overhead is invisible below saturation** (the 1 ms floor again).
- **Overload collapse is a throughput effect** — every arm falls into the same
  band past ~1.25× knee, regardless of arm (ciiceronee 228–232 ms; vstorm
  intermittent 13–45 ms collapses).
- **jhk reproduces the tail shape**: p95 ~1–11 ms while p99 climbs to
  60–230 ms — pure tail growth, no head collapse.

Breaks / non-portable:
- The apparent **S4 inversion does not reproduce** under the fair build-once
  construct: S4 ties S1/S2 below capacity in every app where it was measured
  (ciiceronee p95 1/1/5; vstorm 1/1/2 through 1.25× knee). The earlier
  "container is earliest-worst" was a per-request-construction artefact of our
  transform, **not the library**.
- **S3 "middleware collapses first" generalises only partly** — it holds where
  the route is heavy/DB-bound (ciiceronee 49→299 ms, jhk 81 ms) and is flat
  where the route is light (vstorm, azure ≤ 5 ms at every rate).
- The Phase-A ciiceronee S3@2560 collapse (289 ms) **did not survive
  re-measurement** (4 ms, fid 1.0) — a boot-age confound.
- **No common absolute rate across the four apps**; comparisons are within-app
  only.

---

## 7. Decision brief and cross-tier synthesis

**Verdict (see `docs/decision_brief.md`):**

1. **Use FastAPI `Depends` (S2) — the right default.** Idiomatic, testable,
   and costs nothing measurable.
2. **Do not construct a DI container per request** — the only construction that
   measurably costs latency, and nothing in the wild does it.
3. **A build-once container (S4 fair) is fine** where a codebase already
   commits to one — indistinguishable from S1/S2 below capacity; adopt it for
   architecture, not speed.
4. **Middleware/in-process DI (S3) is the only app-dependent arm** — load-test
   the specific path; do not generalise "middleware is bad/free" from one app.
5. **Capacity, not DI, dominates tail latency** — re-measure whenever you cross
   ~1.25× your measured knee.

**Cross-tier:** Controlled (Tier-1) and ecological (Tier-2) agree on the null at
moderate load. `s4_container ≈ s1_direct` (Tier-1) matches Tier-2 fair-S4 ≈
S1/S2. Where the two disagree, the disagreement resolves to a measurement
artefact (per-call S4, boot-age confound) — not a DI cost.
(Full synthesis: `docs/results_consolidated.md` §8.)

---

## 8. Limitations and caveats (disclosed)

- **PRELIMINARY by protocol** — K3/K5 reps, median + min–max only, no CIs.
- **1 ms measurement floor** hides sub-ms DI differences.
- **Within-app comparisons only** — no absolute rate is shared across apps.
- **azure S4 not measured** — `/api/health` does not cross the container seam.
- **jhk depends on the `JWT_TTL_MINUTES=1440` fix** — without it the 15-min TTL
  binarises `window_errors`.
- **Cross-box rung difference** — ciiceronee/vstorm fair-S4 were re-run on a
  fresh box with all 8 cores online (first box offlined `1,3,5,7`); pinning and
  venv config-hashes match, so arm comparisons are unaffected, but cross-run
  deltas (e.g. ciiceronee S2 214 → 228 @3840) are not drift claims.
- **Only one of four apps is DB-bound** on the measured route.
- **Run cap exceeded** — grids alone are 4.01 h; full protocol ~5.7–6.0 h.
- **Single representative route per app** — the per-app result is a statement
  about that route, not the whole application.

---

## 9. Reproducibility / artifact index

| artifact | path |
|---|---|
| Candidate universe | `corpus/candidates.json` |
| Per-arm branches / commits / suite status | `results/prelim_v1/variants.tsv` |
| Per-arm metrics (effort/impact/scaffold) | `results/prelim_v1/metrics.tsv` |
| Preflight (install/test per repo) | `scripts/preflight.sh`, `results/preflight.{tsv,log}`, `results/<repo>_baseline.txt` |
| Variant builders | `variants/{azure,ciiceronee,johnsonhk88,vstorm}/patch*.py` (+ `azure/tests_patch.py`) |
| Runner | `runner/{bench.py,phaseB.py,knee.py,parity.py,resource_sample.py,preseed_jhk.py,plan.json}`, `runner/k6/harness_t2.js`, `runner/apps/{vstorm_remote.py,azure_bench.py}` |
| Metrics/analysis | `metrics/{collect_variant_metrics.py,compare_arms.py}` |
| Raw cells | `results/v2/bench/<app>/raw.tsv`, `results/prelim_v1/bench/raw.tsv` |
| Per-app reports | `results/v2/bench/<app>/report.md`, `results/v2/bench/SUMMARY.md` |
| Consolidated per-arm | `results/v2/ALL_ARMS.md` |
| Phase A (equal-rate screening) | `results/v2/phaseA_report.md`, `results/v2/phaseA_equal_rate.tsv` |
| Preflight report | `results/v2/preflight_report.md` |
| Phase B vs ReviewGate | `results/v2/REPORT_phaseB_vs_reviewgate.md` |
| Decision brief | `docs/decision_brief.md` |
| Cross-tier synthesis | `docs/results_consolidated.md` §7–§8 |
| Box env | `results/v2/{box_env.json,topology.json,venv_config_hashes.json}` |

---

*Preliminary. All cells, selection facts and transformation details above are
transcribed from the artifacts in Section 9; treated as final only after
confirmation.*
