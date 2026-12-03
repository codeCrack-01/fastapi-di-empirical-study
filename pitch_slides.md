---
marp: true
theme: default
paginate: true
header: "Depends on What? — EASE 2027"
footer: "Zain Ahmed Khan · LUMS"
---

# Depends on What?

## An Empirical Study of Dependency Injection in FastAPI

**Zain Ahmed Khan, Yahya Ahmed, Hassan Tayyab, Abdul Ali Bangash**
Lahore University of Management Sciences

*Pitch to: Prof. — EASE 2027 submission*

---

## The question every FastAPI developer asks

> *"Should I use `Depends`, or just call the function?"*

- Blog posts disagree. Microbenchmarks conflict.
- No one has measured **what developers actually do**, or **what it costs**.
- AI coding agents copy whatever is common — so the common pattern propagates whether or not it is right.

**This study answers both halves.**

---

## Three audiences, one study

| Who | What they need |
|---|---|
| **Application developers** | Does the DI choice hurt latency, and when? |
| **Framework maintainers** | Are documented idioms actually adopted? |
| **Reviewers & tool builders** | Which declaration forms and graph shapes occur in real code? |

And AI coding agents, which generate from public code — the dominant pattern becomes the generated pattern.

---

## Research questions

1. **RQ1** — Which DI strategies and constructs are used, and how often?
2. **RQ2** — What dependency graphs do real projects form; how common are sync vs. async dependencies?
3. **RQ3** — How do DI strategies and constructs compare in tail latency in a controlled app?
4. **RQ4** — Do those effects appear in a real application, and what explains them?

**Headline answer:** execution mode of the dependency, not the DI pattern, is the latency lever.

---

## Method: the sample

- Started from **5,000** repositories GitHub lists as depending on FastAPI.
- Filtered to **2,179** production repositories (384,206 Python files).
- Eligibility: ≥ 2 production files importing FastAPI; forks/archived/inactive excluded.

**AST classifier** assigns S1–S4 and detects C1–C4, using only syntax — no execution.

---

## Method: validating the classifier

Reference set of **327 repositories**, purposively stratified by detected class.

- Two independent raters on 232 repos: **97.84% agreement**, κ = 0.9475, AC1 = 0.9750.
- Independent rule-based pass filled blanks and adjudicated disagreements (never counted as a rater).
- Overall: **91.13% agreement**, κ = 0.8064, AC1 = 0.8954.

| Class | Precision | Recall |
|---|---|---|
| S2 FastAPI DI | 1.000 | 0.996 |
| S1 no DI | 0.915 | 0.701 |
| S3 manual | 0.368 | 0.737 |
| S4 container | 1.000 | 1.000 |

S3/S4 counts are treated as **signals**, not prevalence estimates.

---

## Methodology: mixed empirical + experimental

![Methodology diagram](methodology_diagram.png)

Three disjoint streams — repository mining, controlled benchmark, real-endpoint factorial — converge into one joint analysis and conclusion.

---
## RQ1: FastAPI's `Depends` dominates

| Strategy | Repos | Share |
|---|---|---|
| S2 FastAPI DI | 1,368 | **62.8%** |
| S1 no DI detected | 518 | 23.8% |
| S3 manual | 286 | 13.1% |
| S4 third-party container | 7 | 0.3% |

**Constructs** (overlap; not additive): C1 `Depends()` 1,371 repos / 98,243 sites · C4 yield 759 / 1,003 · C3 `Annotated` 384 / 12,478 · C2 `Security()` 104 / 620.

---

## RQ1: adoption tracks project size

Share of repos with **no** FastAPI-native DI:

- Smallest quartile: **65.3%**
- Largest quartile: **11.0%**

`Depends` is a growth pattern: small projects hand-roll or skip DI; large projects converge on it.

No repository uses `Annotated` without also using `Depends()`. Only 28% of `Depends` users adopt the documented `Annotated` form.

---

## RQ2: real dependency graphs are shallow

- **1,338** repositories (61.4%) have a non-empty graph.
- 62,200 function nodes, 2,682 class nodes, **90,863** directed edges.
- Median max depth: **2**. Maximum: 7. Only 58 repos (4.3%) reach depth 5–7.
- Sync targets: 55,582 (61.2%). Async: 35,209.

A few hubs serve many consumers: `get_db` (24,014 edges), `get_current_user` (11,432).

DI in practice is flat and centralized — not the deep hierarchies textbooks describe.

---

## RQ3: controlled benchmark — the sync surprise

Median p99 latency (ms), offered rate 600 → 900 req/s:

| Arm | sync 600→900 | async 600→900 |
|---|---|---|
| S1 direct | 4.6 → 9.3 | 5.3 → 11.9 |
| S2 `Depends` | **7.8 → 24.4** | 5.9 → 12.7 |
| S4 container (build-once) | 4.4 → 8.7 | 4.8 → 10.9 |
| S4 Dishka | 20.6 → 30.6 | 20.3 → 40.8 |

`Depends` is **70–162% slower** than direct in sync mode but only **7–11%** in async mode.

The container built once at startup matches direct resolution.

---

## RQ4: real endpoint — 352 ms vs 1.4 ms

`/simulations/active` at 3,200 req/s, 10 replicates, pinned and unpinned:

| Arm | p95 (ms) |
|---|---|
| `Depends` + **sync** getter | **352** |
| inline call + sync getter | 1.4 |
| `Depends` + **async** getter | 1.7 |
| inline + async getter | 1.4 |

Only the **synchronous** getter resolved through `Depends` degraded. Making the getter async removed the effect — even with `Depends`.

Consistent with FastAPI dispatching sync dependencies to a 40-thread threadpool that becomes the bottleneck.

---

## So what

1. **`Depends` is a safe default** when providers are async or load is moderate.
2. **Execution mode, not DI pattern, is the latency lever.** Sync providers on hot paths cost threadpool hops.
3. **Don't make blocking work async** — it stalls the event loop. (Not measured; stated as caution.)
4. **Measure your route's knee**, don't rely on general rules. Near capacity, DI arms sustained ~20% less throughput.
5. **`Annotated` is documented but rare** — 28% adoption. Maintainers: test explanations with a developer study.

---

## Limitations (stated once)

- Classifier misses imported/dynamic patterns; S3 precision 0.368 — counts are signals.
- Graph extraction is name-based: shared names collapse nodes; aliases/factories missed.
- Controlled benchmark: single app, single endpoint; provenance gap on Tier-1 run; absolute latencies unstable across sessions (report within-session contrasts).
- Corpus is GitHub's dependency graph — not a random sample; over-represents small/tutorial projects.
- Replacement grid is exploratory (few reps; S4 not built for azure-samples).

---

## Contributions

1. **Census** of 2,179 FastAPI repos: strategy, construct, and dependency-graph characterisation.
2. **Validated AST classifier** with per-class accuracy and honest limits.
3. **Controlled benchmark** of 5 strategies × 4 constructs with work-equivalence and parity checks.
4. **Real-endpoint factorial** separating getter execution mode from resolution style, plus a documented account of load-model and session effects.

---

## Thank you

Questions?

*Replication package (URL pending) — raw per-repetition data, classifier, and full rate grids included.*