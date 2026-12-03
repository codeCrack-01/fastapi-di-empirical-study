# ReviewGate Architecture — Full Detail

**Scope:** architecture of the ReviewGate variant/validation experiment — its
principles, taxonomy, group scheme, component layers, the ReviewGate-R app, the
measurement harness, and the validation gates.
**Excludes:** results, distributions, and per-group counts.
**Status:** analytical component complete; benchmark harness built and gated;
measurement not yet executed.

---

## 1. What ReviewGate is

ReviewGate is a **variant/validation experiment framework** kept separate from
the main Tier-1 mechanism benchmark. Where Tier-1 varies the *resolution
mechanism* (S1–S4) on real repositories, ReviewGate varies the **spelling of a
dependency** while holding the mechanism fixed: everything is resolved by
FastAPI's own resolver, and only the construct used at the handler boundary
changes.

It has two architecturally distinct but linked halves:

| Half | Scope | Nature |
|---|---|---|
| **A. Analytical** | corpus-level construct co-occurrence → ecological groups → strategy crosswalk | offline, deterministic, no execution |
| **B. Benchmark (`ReviewGate-R`)** | generated app, arms = construct spellings, measured under admission control | online, measured |

Both are co-located under `analysis/syncasync/variants_c1c4/` and share the
construct vocabulary and the classifier.

---

## 2. Design principles

1. **Separation of concerns.** ReviewGate runs independently of Tier-1; its
   artifacts live under `analysis/syncasync/variants_c1c4/` and never overwrite
   Tier-1 outputs.
2. **Ecological validity.** Groups are formed by *observed co-occurrence* of
   constructs in the corpus, not by forcing artificial pure splits.
3. **Admission-control parity.** Benchmark arms use the same admission discipline
   as the Tier-1 dialect they mirror (shared threadpool limiter for sync arms);
   no arm gets a private rate limiter.
4. **Reproducibility.** All group assignments and verdicts derive
   deterministically from the corpus reports and the verdict engine; the run
   order is a seeded, recorded shuffle.
5. **Transparency of precedence.** The strategy precedence rule is explicit and
   configurable, so its effect on classification is inspectable.
6. **Construct isolation.** In the benchmark, each arm carries exactly one
   construct and forbids the others, so a difference is attributable to the
   spelling under test.

---

## 3. Taxonomy

### 3.1 Constructs (C1–C4)
Counted by the extractor over production code:

| Code | Construct | Extractor field |
|---|---|---|
| C1 | `Depends(...)` | `depends_total` |
| C2 | `Security(...)` | `security_total` |
| C3 | `Annotated[T, Depends(...)]` | `annotated_depends_total` |
| C4 | generator / `yield` dependency | `yield_dep_total` (liveness-gated) |

### 3.2 Strategies (S1–S4)
One label per repository, produced by the verdict engine:

| Label | Mechanism | Definition |
|---|---|---|
| S1 | none detected | no core construct, no manual evidence, no container (residual) |
| S2 | FastAPI resolver | any core construct C1–C3 present |
| S3 | application-side manual | manual wiring forms; no core construct, no container |
| S4 | third-party container | IoC container wired into the request path |

### 3.3 Precedence
Adopted order: **`S4 > S2 > S3 > S1`** — framework resolution beats manual
wiring; manual-only is residual relative to "no mechanism found". The order is a
first-class, documented parameter of the classifier (not hard-coded policy), and
ReviewGate retains the ability to re-derive under alternative orderings for
sensitivity inspection.

### 3.4 The linkage
C1–C4 describe *what constructs appear*; S1–S4 describe *which mechanism
dominates* once a precedence is applied. ReviewGate's analytical half maps the
former onto the latter; the benchmark holds S fixed to isolate C.

---

## 4. Ecological group scheme (design, not counts)

The repository space is partitioned by the exact flag set `{d, s, a, y}` over
the four constructs into seven disjoint groups:

| Group | Composition | Design role |
|---|---|---|
| `c0_none` | no C1–C4 | control (no framework DI); the only place S1/S3 can occur |
| `c1_pure` | C1 only | C1 baseline |
| `c2_pure` | C2 only | exploratory / underpowered |
| `dy` | C1 + C4 | realistic C4 context |
| `ad` | C3 + C1 | realistic C3 context |
| `ady` | C3 + C1 + C4 | mixed C3+C4 context |
| `other` | remaining mixes (incl. Security) | catch-all |

Pure C3 and pure C4 do not occur; C3 always co-occurs with C1 and C4 almost
always with C1. That fact is the architectural reason for an ecological
partition instead of forced-pure arms.

> **Partition distinction.** Two assignment rules exist and are not
> interchangeable: a *simple presence/dominance* rule (annotated > yield >
> security > depends over aggregate counts) and the *ecological co-occurrence*
> rule (exact flag set) used as the operative grouping for the design.

---

## 5. Component layers

ReviewGate is organized as five layers with explicit inputs/outputs.

### 5.1 Data layer
- **Corpus reports** (`corpus/reports_v0.4/*.json`, v0.5 in progress): per-repo
  aggregates plus file-level evidence — `manual_di_sites`,
  `ambient_state_providers`, `container_wiring_sites`, `route_handlers`, and
  provenance fields.
- **Manifest** (`corpus/manifest.json`): the accepted repository set.
- **Verdict engine** (`extractor/verdict.py`): implements the precedence rule,
  container grading, and manual-DI detection; exposes `classify` /
  `classify_report`.

### 5.2 Group-assignment layer
- **Input:** aggregate construct counts per repo.
- **Logic:** compute the exact co-occurrence flag pattern and assign to one of
  the seven groups.
- **Outputs:** per-group repo lists (`*_repos.txt`) and assignment CSVs.

### 5.3 Strategy-mapping layer
- **S1–S4 derivation:** apply the classifier under the adopted precedence to
  each repo, then aggregate per group.
- **Crosswalk artifact:** group → S1–S4 distribution (`reviewgate_s4_s2_s1_s3_full.json`).
- **Sensitivity:** the same mapping can be re-run under alternative precedence
  orders for comparison.

### 5.4 Experiment-execution layer (benchmark variants)
- **Harness:** a cell-at-a-time runner modelled on the Tier-1 discipline
  (`run_c1c4.py`).
- **Admission control:** the shared threadpool limiter for sync arms; no
  arm-specific semaphore.
- **Rate ladder:** a shared offered-load ladder across all arms.
- **Work-equivalence contract:** every arm performs identical per-request work
  and returns identical bytes.
- **Metrics:** primary tail-latency metric per protocol; interleaved drift
  references as diagnostics.
- **Isolation:** separate output paths from Tier-1.

### 5.5 Analysis / reporting layer
- Crosswalks (C1–C4 groups ↔ S1–S4 distributions), arm-to-arm effect comparisons,
  and consolidated tables/summaries as presentation artifacts.

---

## 6. ReviewGate-R benchmark app architecture

`ReviewGate-R` is a single, read-only review application rendered once per arm ×
model. Its architecture fixes everything except the dependency spelling.

### 6.1 Shared substrate (identical in every arm)
- **Route table:** `routes_read.ROUTES_READ` — a fixed set of read routes with
  declared auth levels (public / user / admin), plus write paths that must
  reject with 405 and unknown paths with 404.
- **Service layer:** `core_read.py` — a connection pool (`POOL` leases), a
  per-request lease context manager, and the SQL/payload builders used by every
  route.
- **App factory:** one ASGI app, docs disabled, one worker.

### 6.2 The single axis of variation
Only the handler's dependency boundary differs between arms. `gen_apps.py`
renders an arm template into `apps_c1c4/<pattern>/<model>/app.py`:

| arm | handler boundary |
|---|---|
| `zero_di` | no construct; handler enters the lease directly (Tier-1 `s1_direct` verbatim) |
| `c1_depends` | `Depends(provider)` with a plain `def` / `async def` provider |
| `c2_security` | adds `Security(HTTPBearer(auto_error=False))`; the auth *decision* still comes from the shared `current_user`/`require_role` logic, so work and responses are unchanged |
| `c3_annotated` | `Annotated[T, Depends(provider)]` |
| `c4_yield` | async generator provider yielding a lease (Tier-1 `s2_depends/async` verbatim) |

Each arm carries exactly one construct and forbids the others.

### 6.3 Models and the C4 constraint
Arms are rendered for `sync` and `async` where meaningful. **C4 is async-only**
by design: a sync generator dependency holds a threadpool token across the
`yield`, which deadlocks the pool once all tokens are held; the only remedy is a
per-arm admission change, which construct isolation forbids. The sync C4 arm is
therefore not generated.

### 6.4 Work-equivalence contract
Per request every arm: leases exactly one pooled connection; runs the same SQL
and materialises the same rows; calls the shared user/role/service functions the
same number of times on the same routes; and returns identical status and body
bytes. Mechanism counters are reported for auditing, not gated.

### 6.5 Per-cell process model
A cell is one fresh, pinned uvicorn process plus one load-generator run, after
which the process is torn down. The app module is generated, not templated at
runtime, so each cell boots a self-contained file.

---

## 7. Execution-harness architecture (`run_c1c4.py`)

- **Plan construction:** rate-major → rep → arm, then a **seeded shuffle**; the
  plan is written to `results_c1c4/main/plan.json` before execution and is
  resumable exactly.
- **Cell definition:** one arm × one rate × one rep = a fresh process + one
  measured window.
- **Ladder and reps:** a shared rate ladder and a fixed K (reps) over all arms.
- **Drift references:** a fixed reference arm/rate is spliced evenly through the
  schedule as a diagnostic, and is excluded from arm analysis.
- **Timing:** fixed warmup / measurement window / cooldown per cell.
- **Host topology:** single-worker, pinned cores (server, load generator, sampler
  on separate cores; sibling hyperthreads offline); one cell at a time.
- **Ordering rationale:** seeded randomisation (rather than Tier-1's
  arm-innermost blocking) keeps the run reproducible while avoiding a fixed
  arm-position bias.

---

## 8. Validation-gate architecture

Before any measurement cell, ReviewGate-R must clear a fixed gate set. Each gate
targets a distinct architectural invariant:

| Gate | Invariant it protects |
|---|---|
| **Conformance** | each arm/model carries exactly its own construct and none of the forbidden ones (generator correctness) |
| **Smoke** | all routes behave per the route table; across all arms responses are byte-identical (status + body), including the unauthenticated probe |
| **Work equivalence** | every arm performs identical per-request work and returns leases correctly (one-lease invariant) |
| **Parity audit** | static structure of each app matches its intended arm profile |

Gates are run locally; the harness additionally re-verifies host topology
(pinning, offline siblings, worker count) and regenerates the plan on the target
box before the run.

---

## 9. Workflow (pipeline)

1. **Corpus readiness** — extract reports carrying the required evidence fields.
2. **Group generation** — compute construct co-occurrence → seven groups
   covering the whole accepted set.
3. **Precedence selection** — declare the adopted order and its rationale.
4. **Crosswalk derivation** — map groups to S1–S4 (analytical ReviewGate).
5. **Arm definition** — translate constructs into the benchmark arm set.
6. **Gate verification** — conformance / smoke / work-equivalence / parity.
7. **Variant execution** — run the ladder under shared admission discipline on an
   isolated host; freeze and resume from `plan.json`.
8. **Validation** — re-check work equivalence, response fidelity, and drift.
9. **Reporting** — synthesize construct-level and strategy-level views with
   limitations.

---

## 10. Component / artifact map

| Component | Path |
|---|---|
| Design + preregistration | `variants_c1c4/PREREGISTRATION_c1c4.md`, `reviewgate_plan.md`, `design.md`, `c1c4_ecological.md`, `c1c4_combined.md` |
| Group lists | `variants_c1c4/*_repos.txt` |
| Assignment CSVs | `variants_c1c4/c1c4_assignments.csv`, `c1c4_assignments_strict.csv` |
| Crosswalk artifact | `variants_c1c4/reviewgate_s4_s2_s1_s3_full.json` |
| Grouping / arm generation | `variants_c1c4/gen_c1c4.py`, `build_c1c4.py`, `build_c1c4_strict.py`, `analyze_c1c4.py` |
| Generated apps | `variants_c1c4/apps_c1c4/<pattern>/<model>/app.py` |
| Gates | `variants_c1c4/conformance_c1c4.py`, `smoke_c1c4.py`, `work_equiv_c1c4.py`, `parity_audit.py` |
| Benchmark harness + plan | `variants_c1c4/run_c1c4.py`, `results_c1c4/main/plan.json` |
| Shared substrate | `../gen_apps.py`, `../routes_read.py`, `../core_read.py`, `../work_equiv.py` |
| Box workflow | `../provision.sh`, `../bootstrap_box.sh`, `../sync_to_box.sh`, `../prepare_box.py` |
| Classifier | `extractor/verdict.py` |
| Corpus reports | `corpus/reports_v0.4/`, `corpus/manifest.json` |

---

## 11. Boundaries and invariants

- ReviewGate **never** mutates Tier-1 machinery or outputs; variant apps,
  harness, and results are isolated under `variants_c1c4/`.
- The benchmark varies **only** the construct spelling; route table, service
  layer, work, and responses are held byte-identical.
- Admission control is **shared and uniform** across sync arms — no per-arm
  tuning.
- The run plan is **frozen** (seeded, recorded) before measurement and resumed
  exactly if interrupted.

---

*End of architecture.*
