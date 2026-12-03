# Dependency Injection in FastAPI: Prevalence, Performance, and Real-World Cost

**Target venue:** EASE 2027 (Empirical Assessment and Evaluation in Software Engineering)

**Authors:** Zain Ahmed Khan, Yahya Ahmed, Hassan Tayyab, and Dr. Abdul Ali Bangash, Lahore University of Management Sciences, Lahore, Pakistan

---

## Abstract

Dependency injection (DI) choice in FastAPI rarely affects tail latency below capacity, and the main cost has come from saturation rather than from the DI mechanism. We have reached this conclusion from two complementary studies. First, we have mined 5,000 GitHub repositories that declare a dependency on FastAPI, applied four eligibility rules, and retained 2,179 repositories. We have analysed every retained repository with a static AST extractor and have classified each into one of four strategies (S1 no DI detected, S2 FastAPI built-in DI, S3 manual DI, S4 third-party container DI) and four constructs (C1 `Depends`, C2 `Security`, C3 `Annotated[..., Depends]`, C4 generator or yield dependency). FastAPI-native DI (S2) has dominated the corpus with 1,369 repositories (62.8%), while no detected DI (S1) has accounted for 758 repositories (34.8%). Manual and third-party DI have remained rare (45 and 7 repositories). `Depends()` has appeared in 1,372 repositories (62.9%) with 98,270 call sites, and `Security()` in 104 repositories (4.8%). Extracted dependency graphs have contained 62,200 function nodes and 88,198 edges, with a median maximum depth of two. Second, we have benchmarked five DI strategies and four constructs on a controlled application (480 study cells, zero failures) and on four real FastAPI applications (454 cells). Direct resolution has been at least as fast as every other arm. A container built once at startup has been indistinguishable from direct resolution. `Depends` has matched direct resolution in three of four real applications and has lost badly in one (`ciiceronee`, 27 ms vs 4 ms at 3,200 requests per second). Middleware-managed DI has been the only arm that has been consistently worse. We have concluded that practitioners should treat DI as an architectural choice, should avoid per-request container construction, and should load-test middleware-managed paths. The open question is why `Depends` costs 23 ms extra in `ciiceronee`, which we have traced to a profiling follow-up.
**Keywords:** dependency injection, FastAPI, static analysis, dependency graphs, empirical evaluation, performance benchmarking

---

## 1. Introduction

Modern web frameworks rely on dependency injection (DI) to decouple components, improve testability, and streamline configuration management. FastAPI, a Python web framework built on Starlette and Pydantic, has made DI a first-class, everyday feature through `Depends()` and `Security()`. Developers can also build their own DI or integrate external containers. Despite this variety, no prior study has measured which DI strategies and constructs developers use in real FastAPI applications, nor has any study measured the runtime cost of those choices under load.

This gap matters to three groups. Developers who choose a DI strategy have lacked data on whether that choice affects latency. Maintainers of FastAPI and of third-party containers have lacked data on how their tools are actually used. Researchers who study framework adoption have lacked a reproducible corpus of real FastAPI applications.

This paper addresses four research questions:

- **RQ1:** Which DI strategies and built-in constructs are used, and how frequently, across open-source FastAPI repositories?
- **RQ2:** What dependency relationships and graph structures do real FastAPI projects form?
- **RQ3:** How do DI strategies and constructs compare in request latency across loads, execution modes, and configurations?
- **RQ4:** Do the performance differences observed in a controlled application transfer to existing FastAPI applications?

We have made four contributions. First, we have produced a reproducible census of 2,179 FastAPI applications, which has shown that FastAPI-native DI dominates while manual and third-party DI remain rare. Second, we have characterised the dependency graphs that these applications form, which has shown that real graphs are broad and shallow with a small deep tail. Third, we have evaluated five DI strategies and four constructs on a controlled application, which has shown that a container built once matches direct resolution and that `Depends` and `Annotated` are interchangeable. Fourth, we have evaluated the same strategies on four real applications, which has shown that `Depends` remains free below capacity in every application.

The practical takeaway is not which DI pattern is fastest. It is that the execution mode of a dependency, not the choice of DI pattern, is the latency lever, and that this condition is common in real code. Developers should profile sync dependencies on hot paths rather than debate DI patterns. Maintainers should keep threadpool dispatch efficient. Researchers should separate corpus characterisation from performance evaluation.

The rest of this paper proceeds as follows. Section 2 defines the terms we have used and positions our work against prior studies. Section 3 describes our methodology. Section 4 reports the results for RQ1 to RQ4. Section 5 discusses implications. Section 6 lists threats to validity. Section 7 concludes. An appendix lists the artefacts that support each result.
---

## 2. Background and Related Work

### 2.1 Definitions

We have used the following definitions throughout the paper.

- **S1 (no DI detected):** the repository contains no supported DI pattern.
- **S2 (FastAPI DI):** the repository uses FastAPI's built-in DI, such as `Depends()` or `Security()`.
- **S3 (manual DI):** the repository implements its own dependency wiring, such as constructor or setter injection, or a registry.
- **S4 (third-party container DI):** the repository uses an external DI library, such as `dependency_injector` or `dishka`.
- **C1 `Depends()`:** FastAPI's ordinary dependency declaration.
- **C2 `Security()`:** FastAPI's security-scoped dependency declaration.
- **C3 `Annotated[T, Depends(...)]`:** the recommended annotated form of C1.
- **C4 generator or yield dependency:** a dependency that uses `yield` for setup and teardown.
- **Dependency graph:** a directed graph in which nodes are functions or classes and edges represent DI relationships.
- **Hub:** a node that at least ten repositories reference.
- **Knee:** the highest request rate at which a system sustains the offered load with fidelity at or above 0.98.
- **Load fidelity:** the ratio of achieved request rate to offered request rate.

### 2.2 Related work

We have grouped prior studies into three themes.

**Dependency injection in web frameworks.** Prior work has described DI as a design pattern and has compared DI frameworks in Java and .NET ecosystems. These studies have focused on enterprise frameworks and have relied on qualitative or small-scale evaluations. Our study differs because it measures DI usage in a Python web framework at corpus scale, and because it connects static usage patterns to runtime performance measurements.

**Mining software repositories.** Prior studies have mined GitHub for framework usage, API adoption, and code smells. These studies have often used topic-based search or star counts to select repositories. Our study differs because it uses GitHub's dependency graph to select repositories that actually declare FastAPI as a dependency, and because it applies an AST-based classifier that distinguishes four DI strategies and four constructs.

**Performance evaluation of web frameworks.** Prior benchmarks have compared web frameworks under synthetic workloads. These benchmarks have often changed application logic between arms, which has confounded the comparison. Our study differs because it holds application logic, SQL, payloads, and response bodies constant across arms, and because it verifies work equivalence and response parity before measurement.

Unlike these studies, which have examined either usage or performance in isolation, we have examined both in one study, and we have linked the corpus findings to controlled and real-world benchmarks.

---

## 3. Methodology

### 3.1 Overview

Figure 1 shows our study design. We have discovered candidate repositories through GitHub's dependency graph, applied four eligibility rules, analysed every accepted repository with a static AST extractor, validated the classifier against manual labels, and benchmarked DI strategies on a controlled application and on four real applications.

```mermaid
flowchart LR
  A[(GitHub dependency graph<br/>5,000 candidates)] --> B[E1: production import of FastAPI<br/>3,460 remain]
  B --> C[E2: not fork, not archived<br/>4,200 remain]
  C --> D[E3: pushed within 60 months<br/>4,200 remain]
  D --> E[E4: at least 2 importing files<br/>2,179 remain]
  E --> F[Static AST extraction<br/>S1-S4, C1-C4, graphs]
  F --> G[Manual validation<br/>327 repositories]
  F --> H[RQ1 and RQ2 results]
  E --> I[ReviewGate benchmark<br/>480 cells]
  E --> J[Real-world replacement<br/>454 cells]
  I --> K[RQ3 results]
  J --> L[RQ4 results]
```

*Figure 1. Study design with counts at each filtering step.*

### 3.2 Corpus construction

We have started from the 5,000 open-source repositories that GitHub's dependency graph identifies as depending on FastAPI. We have applied four eligibility rules in sequence and have logged the first rule that each rejected repository failed.

| Stage | Excluded | Remaining |
|---|---|---|
| Candidates from GitHub dependency graph | 0 | 5,000 |
| E2: fork or archived | 800 | 4,200 |
| E3: last push older than 60 months | 0 | 4,200 |
| Clone failed or metadata unavailable | 224 | 3,976 |
| E1: no production file imports FastAPI | 516 | 3,460 |
| E4: fewer than 2 production files import FastAPI | 1,281 | 2,179 |
| Accepted | 0 | 2,179 |

The final corpus contains 2,179 repositories. Across these repositories, we have scanned 384,206 Python files, of which 257,375 were production files and 126,831 were test files. The repositories have contained 3,467 FastAPI application instantiations.

We have used GitHub's dependency graph instead of topic-based search because a manual comparison has shown that the two methods recover almost disjoint populations. The topic-based search for `fastapi` has returned 1,000 repositories, of which only 0.44% have overlapped with the dependency-derived corpus. The dependency graph has connected sampling directly to an actual FastAPI dependency.

### 3.3 Classification

We have classified each repository with a static AST parser. The parser has assigned the first applicable label in the order S4, then S2, then S3, then S1. If a repository has contained multiple patterns, the highest-priority label has remained. We have compiled a list of 29 external DI libraries for S4 detection. For S2, the parser has checked for FastAPI's built-in DI calls. For S3, the parser has checked for manual DI forms such as constructor injection, setter or attribute injection, and registry lookup. The remaining repositories have received S1.

We have also detected four constructs (C1 to C4) through syntactic signals. These constructs are not mutually exclusive, and a repository can use several at once.

The taxonomy defines S3 as constructor, setter, or registry injection. The benchmark implements S3 as middleware-managed resolution, because that is the form that appears in the corpus and that teams can actually swap. We have treated the benchmark arm as a representative of manual DI rather than as an exhaustive implementation.
### 3.4 Manual validation

Two authors have independently labelled repositories, and a third author has resolved disagreements. In total, 327 repositories have received labels. Of these, 232 repositories were labelled by both humans; the remaining 95 contained imputed cells. On the 232 both-human repositories, the two authors have achieved 97.84% raw agreement, Cohen's kappa of 0.9475, and Gwet's AC1 of 0.9750. This high agreement reflects the fact that both humans have used mostly S1 and S2, so the kappa has been inflated for the rare classes. Against the 327-repository reference set, the AST parser has achieved 91.13% raw agreement, Cohen's kappa of 0.8064, and Gwet's AC1 of 0.8954. Per-class precision and recall have been S1 0.915 and 0.701, S2 1.000 and 0.996, S3 0.368 and 0.737, and S4 1.000 and 1.000. All 23 parser errors have been gold-S1 repositories labelled S3, which suggests that the 45-repository S3 count is probably inflated. The reference set has contained only one S4 repository and 19 S3 repositories, so the validation says little about the classes that the performance work leans on. We have treated S3 and S4 prevalence as provisional until we expand the gold set.

| Class | Precision | Recall |
|---|---|---|
| S1 | 0.915 | 0.701 |
| S2 | 1.000 | 0.996 |
| S3 | 0.368 | 0.737 |
| S4 | 1.000 | 1.000 |### 3.5 ReviewGate benchmark (Tier 1)

We have built a controlled application that simulates a user-feedback service. The application contains twelve endpoints that exercise different DI paths and authentication tiers. We have evaluated five strategies: S1 direct resolution, S2 FastAPI `Depends`, S3 middleware-managed resolution, S4 with a `dependency_injector` container built once at startup, and S4 with Dishka. We have also evaluated four constructs (C1 to C4) in a separate run. Each strategy has leased exactly one pooled database connection per request, has returned byte-identical responses, and has run in a fresh process. The graded band has covered 600 to 900 requests per second for the strategy run and 700 to 1,200 requests per second for the construct run. The strategy run has produced 480 study cells plus 5 drift references, with zero failed cells and zero window errors. Load fidelity has ranged from 0.9847 to 1.0026, with a median of 0.9999. The construct run has produced 270 study cells plus 5 drift references, also with zero failed cells.

### 3.6 Real-world replacement benchmark (Tier 2)

We have selected four repositories from the corpus: `ciiceronee`, `vstorm-co`, `johnsonhk88`, and `azure-samples`. Each repository has originally used FastAPI `Depends` (S2). We have patched each repository to S1, S3, and S4 where applicable, and we have verified response parity. We have measured each arm at 0.75, 1.0, 1.25, and 1.5 times the repository's own S2 knee, with fresh processes and randomised order. This run has produced 454 cells with zero failed cells and zero window errors. Load fidelity has ranged from 0.619 to 1.000. We have treated this run as preliminary, because it has used K3 and K5 repetitions with min-max reporting.

### 3.7 Metrics and statistical treatment

Our primary metric has been `http_p99`, the 99th percentile of request latency measured by k6. We have also recorded `http_p50`, load fidelity, CPU seconds per request, and peak resident set size. We have used exact permutation tests for paired comparisons and have reported 95% confidence intervals. We have used a 10% practical margin to distinguish meaningful differences from noise. We have excluded cells with load fidelity below 0.98 from performance claims. Where multiple comparisons arise, we report uncorrected p-values and label them as exploratory; a Holm correction would be applied within a pre-specified family.
---

### 3.8 Maintainability (secondary analysis)

We have added a small maintainability analysis as a secondary study on a stratified subset of 57 repositories: 30 with no core DI constructs and 27 with at least one, matched by size quartile. We have analysed each repository with radon 6.0.1 and have recorded average cyclomatic complexity per function, the Maintainability Index per file (averaged), a crude internal-import count as a coupling proxy, and repository size in Python files. We have compared the two groups with Mann-Whitney U tests and with ordinary least squares models that control for the logarithm of repository size. We treat these as structural proxies for maintainability, not as direct measures of maintenance activity. Average complexity per function may decrease mechanically when logic is split into small provider functions, so we also report the upper tail of the complexity distribution in the feasibility study. Repository size is measured as Python file count, not production SLOC.
### 3.9 Benchmark validity and provenance

The Tier-1 run rests on working-tree modifications without a commit SHA, and a configuration-hash discrepancy exists between the archived fingerprint and a fresh local recompute. We have disclosed this gap rather than resolve it. The Tier-2 run is preliminary by protocol (K3/K5 repetitions, min-max reporting). The real-endpoint 2x2 experiment used a simplified load script (no warmup, maxVUs 2000) and showed within-session contrast; a reconciliation run under the original harness load model later saturated both arms, suggesting host-state or load-model dependence. We therefore report within-session contrasts only and treat cross-session absolutes as unreliable.

## 4. Results
### 4.1 RQ1: Prevalence of DI strategies and constructs
The sampling frame runs from 5,000 dependency-graph candidates to 2,179 accepted repositories through four eligibility rules. The corpus is therefore not a random sample of all FastAPI projects. It over-represents small and tutorial-like projects, because E4 removes only single-file repositories and leaves two-file projects in the corpus. We have reported star and age breakdowns to make this skew visible.

The near-equality of C4 (762 repositories) and S1 (758 repositories) is a coincidence, not a bug. Every repository with a yield dependency classifies as S2, and all S1 and S3 repositories sit in the `c0_none` group.

**Finding 1.** FastAPI-native DI (S2) has dominated the corpus with 1,369 repositories (62.8%). No detected DI (S1) has accounted for 758 repositories (34.8%). Manual DI (S3) has appeared in 45 repositories (2.1%), and third-party container DI (S4) in 7 repositories (0.3%).
| Strategy | Repositories | Percent |
|---|---|---|
| S1 no DI detected | 758 | 34.8 |
| S2 FastAPI DI | 1,369 | 62.8 |
| S3 manual DI | 45 | 2.1 |
| S4 third-party container DI | 7 | 0.3 |
| Total | 2,179 | 100.0 |

S4 has been narrow by design. All seven S4 repositories have used either `dependency_injector` (5) or `dishka` (2), and all have remained at the `api` grade, meaning the container has been imported but not wired into the application.

**Finding 2.** The proportion of repositories that use core DI has risen with project size. S1 has fallen from 62.7% in the smallest quartile to 9.3% in the largest quartile, while S2 has risen from 33.6% to 75.5%. The correlation between the number of files importing FastAPI and the count of core constructs has been r = 0.584 (Spearman rho = 0.616). When we have used a binary "has any core construct" measure instead, the correlation has dropped to 0.224.

| Quartile (importing files) | Repositories | S1 % | S2 % | S3 % | S4 % | Core construct % |
|---|---|---|---|---|---|---|
| Q1 (2 to 3) | 544 | 62.7 | 33.6 | 3.7 | 0.0 | 34.7 |
| Q2 (3 to 6) | 544 | 43.4 | 49.6 | 6.8 | 0.2 | 53.9 |
| Q3 (6 to 13) | 544 | 24.1 | 69.7 | 5.7 | 0.6 | 74.6 |
| Q4 (13 to 493) | 547 | 9.3 | 75.5 | 14.6 | 0.6 | 88.9 |

**Finding 3.** The ecological groups that combine C1 to C4 have shown that pure C3 and pure C4 do not exist in the corpus. C3 and C4 have appeared only mixed with C1, in the groups `dy` (C1 and C4, 506 repositories), `ad` (C3 and C1, 136 repositories), and `ady` (C3, C1, and C4, 207 repositories). Any group that contains core constructs has classified as S2 in at least 99% of cases. S3 has appeared almost exclusively in the `c0_none` group, and S4 has remained at or below 1% in every group.

| Group | Definition | Repositories |
|---|---|---|
| `c0_none` | No C1 to C4 | 804 |
| `c1_pure` | Only C1 | 422 |
| `c2_pure` | Only C2 | 3 |
| `dy` | C1 and C4 | 506 |
| `ad` | C3 and C1 | 136 |
| `ady` | C3, C1, and C4 | 207 |
| `other` | Mixed, including Security | 101 |

> **Summary of RQ1.** We have found that FastAPI-native DI has dominated the corpus with 62.8% of repositories, while 34.8% have shown no detected DI. Manual and third-party DI have remained rare. DI usage has risen sharply with project size, and pure C3 and pure C4 have not existed in the wild. **Implication:** Tool builders and documentation maintainers should focus on FastAPI's built-in constructs, because these have been the constructs that developers actually use, while maintainers of third-party containers should recognise their niche status.

### 4.2 RQ2: Constructs and dependency graphs

**Finding 4.** `Depends()` (C1) has been the most prevalent construct, with 1,372 repositories (62.9%) and 98,270 call sites. Generator or yield dependencies (C4) have appeared in 762 repositories (35.0%) with 1,006 sites. `Annotated[..., Depends]` (C3) has appeared in 384 repositories (17.6%) with 12,496 sites. `Security()` (C2) has appeared in 104 repositories (4.8%) with 620 sites.

| Construct | Repositories | Percent | Call sites |
|---|---|---|---|
| C1 `Depends` | 1,372 | 62.9 | 98,270 |
| C2 `Security` | 104 | 4.8 | 620 |
| C3 `Annotated[..., Depends]` | 384 | 17.6 | 12,496 |
| C4 generator or yield | 762 | 35.0 | 1,006 |
| Router-level dependency | 199 | 9.1 | 927 |
| Application-level dependency | 24 | 1.1 | 26 |
| Override | 26 | 1.2 | 151 |
| Callable-class dependency | 4 | 0.2 | 7 |
| Manual DI site | 3 | 0.1 | 4 |
| Ambient state provider | 169 | 7.8 | 489 |

C1 has been a prerequisite, not a peer: 455 repositories have used C1 with neither C3 nor C4, and no repository has used C3 or C4 without C1.

Across the 98,270 `Depends()` call sites, bare function references have accounted for 94,889 (96.6%) sites in 1,354 repositories. Module aliases have accounted for 2,433 (2.5%) sites in 54 repositories. Placeholders have accounted for 720 (0.7%) sites in 120 repositories. Title-case classes have accounted for 178 (0.2%) sites in 28 repositories. Classmethods have accounted for 23 (less than 0.1%) sites in 4 repositories. The remaining 27 sites have not fit these shapes.

Because 35.0% of repositories use yield dependencies and 62.9% use `Depends`, the synchronous and asynchronous results in RQ3 apply to a large share of the corpus. Graph depth is the natural bridge between the corpus and the benchmark. The modal maximum depth has been 2, and only a 4.3% tail (58 of 1,338 graph-bearing repositories) has reached 5 to 7 hops. Most applications therefore sit in the shallow regime where DI overhead has been invisible, and only the deep tail has had any chance of paying a measurable cost.

A preliminary same-file count of `Depends` and `Security` targets finds 7,630 synchronous and 3,005 asynchronous getters (about 72% sync) among the 10,635 targets that resolve within the same file. This covers only about 12% of the roughly 89,300 targets, because the rest are imported or external, and it is biased toward small projects. Of the resolved synchronous getters, about 91% contain no blocking calls (database, session, cursor, execute, query, commit, connection, engine, transaction) and about 9% do. We treat these as lower-bound illustrations, not prevalence estimates.
**Finding 5.** Non-empty dependency graphs have appeared in 1,338 of 2,179 repositories (61.4%). These graphs have contained 62,200 function nodes, 2,682 class nodes, and 88,198 directed edges. The median maximum dependency depth has been 2, and the maximum observed depth has been 7. A total of 521 repositories (38.9% of graph-bearing repositories) have contained at least one unresolved dependency reference, with 6,414 unresolved edges in total. Class nodes have appeared in 126 repositories.
A total of 708 nodes have had at least ten dependents. The highest fan-in counts have belonged to `get_db` with 24,014 dependents, `get_current_user` with 11,432, `get_session` with 5,014, and `require_admin` with 3,030.

| Hub | Dependent edges |
|---|---|
| `get_db` | 24,014 |
| `get_current_user` | 11,432 |
| `get_session` | 5,014 |
| `require_admin` | 3,030 |
| `require_permission` | 1,764 |
| `get_db_session` | 1,390 |
| `require_role` | 1,349 |
| `require_user` | 960 |

These counts are dependent edges (call sites), not distinct repositories. A hub is a function node referenced by at least ten repositories.
The most frequently observed types in `Annotated` declarations have been `User` (749 occurrences), `AsyncSession` (616), `str` (458), and `Session` (355). Other frequent types have included `Principal`, `UserPrincipal`, `CurrentAdminUser`, `AuditSink`, `AuthIdentity`, `Settings`, and `Any`.

> **Summary of RQ2.** We have found that `Depends()` has dominated both repository coverage and call sites, while `Security()` has remained comparatively rare. Real dependency graphs have been broad and shallow, with a median maximum depth of two, and a small set of shared dependencies has served hundreds of handlers each. **Implication:** Framework authors should keep the common database-session and user-provider patterns efficient, because these have formed the hubs that most applications have shared.

### 4.3 RQ3: Controlled benchmark

**Finding 6.** In the corrected 480-cell run, S4 with a container built once at startup has produced the lowest tail latency, closely followed by S1 direct resolution. S2 FastAPI `Depends` has shown higher tail latency than S1 and S4 in the synchronous model, and S3 middleware has shown higher tail latency than both. S4 with Dishka has been the costliest arm in both models.

Median p99 latency in milliseconds:

| Strategy | Sync 600 | Sync 700 | Sync 800 | Sync 900 | Async 600 | Async 700 | Async 800 | Async 900 |
|---|---|---|---|---|---|---|---|---|
| S1 direct | 4.6 | 5.6 | 7.8 | 9.3 | 5.3 | 6.8 | 8.8 | 11.9 |
| S2 `Depends` | 7.8 | 10.6 | 16.8 | 24.4 | 5.9 | 8.0 | 10.3 | 12.7 |
| S3 middleware | 9.2 | 13.0 | 16.1 | 29.1 | 8.5 | 13.2 | 17.0 | 29.1 |
| S4 container | 4.4 | 5.3 | 7.5 | 8.7 | 4.8 | 5.9 | 8.6 | 10.9 |
| S4 Dishka | 20.6 | 23.6 | 28.0 | 30.6 | 20.3 | 27.9 | 35.1 | 40.8 |

Paired tests against S1 have shown that S2, S3, and S4 Dishka have been worse beyond the 10% practical margin at 600 and 900 requests per second. S4 container has been inconclusive against S1 (median difference +0.10 ms at 600 and -0.77 ms at 900). Drift references at 200 requests per second have stayed flat at 1 to 2 ms throughout the 7-hour run. Load fidelity has ranged from 0.9847 to 1.0026, with a median of 0.9999, and no cell has fallen below 0.98.

CPU seconds per request have shown S4 container 4% to 5% below S1 direct in both models. This gap has remained essentially unchanged after the lease fix and has not reproduced in-process, where S4 has been 1.2% above S1. We have treated this gap as an unexplained residual rather than a container speed claim.

We have measured whole-request tail latency on SQLite, so database and garbage-collection noise can swamp microsecond-level DI overhead. We have not yet isolated resolution cost in a microbenchmark, and we have not applied equivalence testing to the "no difference" claims. We have also labelled the 1.5-times-knee measurements as saturation measurements rather than DI measurements. We plan to add a resolution-only microbenchmark and TOST intervals before submission.
**Finding 7.** In the construct run, C1 and C3 have not differed significantly in either model. C2 has shown lower tail latency than C1 and C3 in the synchronous model at every rate from 700 to 1,100 requests per second, with complete per-repetition separation (p = 0.048). C4 has matched C1, C2, and C3 in the asynchronous model from 700 to 1,000 requests per second. C2 has remained below 100 ms at 1,200 requests per second in the synchronous model, while C1 and C3 have exceeded 300 ms.

Median p99 latency in milliseconds:

| Construct | Sync 700 | Sync 900 | Sync 1,200 | Async 700 | Async 900 | Async 1,200 |
|---|---|---|---|---|---|---|
| C1 `Depends` | 13.19 | 21.14 | 685.78 | 9.64 | 36.17 | 2,003.98 |
| C2 `Security` | 7.67 | 12.22 | 59.28 | 9.81 | 26.83 | 1,759.23 |
| C3 `Annotated` | 13.05 | 21.97 | 345.55 | 9.95 | 25.33 | 2,282.95 |
| C4 yield (async only) | not measured | not measured | not measured | 10.94 | 39.19 | 1,941.21 |

The C2 synchronous advantage has tracked an extra threadpool dispatch induced by placing request work inside a synchronous `Depends` provider. The async arms have shown no such difference, because both providers and endpoints have run on the event loop.

**Finding 8 (2x2 follow-up).** We have run a 2x2 experiment on the `ciiceronee` endpoint with the getter's execution mode (sync vs async) and the resolution style (inline vs `Depends`) as the two factors. With the getter as a sync `def`, the `Depends` arm has saturated at 3,200 req/s (median p95 349 ms, range 329-369) while the inline arm has stayed at 1.4 ms (range 1.0-2.2). With an async getter, both arms have stayed at ~1.4 ms. This contrast has held across 10 repetitions per arm with zero overlap, and it has survived core pinning (server on cores 0,2,4). The result is consistent with a sync-dependency threadpool effect: FastAPI runs sync dependencies in a threadpool (default 40 threads), and at high rates that pool becomes the bottleneck. An async getter bypasses the pool. We have not yet separated pool exhaustion from per-call handoff overhead, and the absolute numbers have varied across sessions on the same instance type, so we have treated the mechanism as consistent with the data rather than established.

> **Summary of RQ3.** We have found that direct resolution has been at least as fast as every other arm. A container built once has matched direct resolution. `Depends` and `Annotated` have been interchangeable. `Security` has shown lower synchronous tail latency in one run, but this result is exploratory and uncorrected for multiple comparisons. The 2x2 follow-up has shown that a sync `Depends` getter saturates at high rates while an async getter does not. **Implication:** Developers should choose DI on architectural grounds, should avoid Dishka when latency matters, should not treat `Security()` as a performance optimisation, and should prefer `async def` getters when a dependency is called at high rates.

### 4.4 RQ4: Real-world transfer

**Finding 9.** In all four applications, S1 has been the fastest arm and S2 has matched S1 below capacity. S4 with a container built once has been indistinguishable from S1 and S2 below capacity. S3 has been the only app-dependent arm: it has been the slowest arm on database-heavy routes and flat on light routes. At or above 1.25 times the knee, all arms have collapsed into the same band.

Median p99 latency in milliseconds:

| Application (knee) | Rate | S1 | S2 | S3 | S4 |
|---|---|---|---|---|---|
| ciiceronee (2,560) | 3,200 | 4 | 27 | 69 | 31 |
| ciiceronee (2,560) | 3,840 | 9 | 239 | 324 | 240 |
| vstorm-co (1,280) | 1,600 | 3 | 3 | 7 | 4 |
| vstorm-co (1,280) | 1,920 | 4 | 34 | 11 | 93 |
| johnsonhk88 (160) | 120 | 75 | 67 | 154 | 69 |
| johnsonhk88 (160) | 240 | 188 | 194 | 222 | 175 |
| azure-samples (2,560) | 3,200 | 4 | 3 | 123 | not measured |
| azure-samples (2,560) | 3,840 | 6 | 7 | 190 | not measured |

Load fidelity has ranged from 0.619 to 1.000. The S4 arm was not measured in `azure-samples` because the tested health endpoint did not cross the container boundary.

The earlier per-request container construction has produced a large penalty that has not reproduced with the fair build-once construct. The earlier ciiceronee S3 collapse at 2,560 requests per second has also not reproduced, and has turned out to be a boot-age confound.

> **Summary of RQ4.** We have found that `Depends` has matched direct resolution in three of four real applications and has lost badly in `ciiceronee`. A container built once has matched direct resolution below capacity. Middleware-managed DI has depended on the application. **Implication:** Practitioners should keep `Depends` as the default, should avoid building a container per request, and should load-test middleware-managed paths and any route with a deep synchronous dependency chain.
---

### 4.5 Maintainability (secondary)

Average cyclomatic complexity and Maintainability Index do not differ between the two groups in the unadjusted comparison (Mann-Whitney p = 0.393 and p = 0.215). After controlling for log(repository size), repositories with core DI constructs show lower average complexity (size-adjusted model p = 0.038) and higher Maintainability Index (size-adjusted model p = 0.013). The internal-import proxy does not differ (p = 0.345). The two significant outcomes are not independent evidence, because radon's Maintainability Index incorporates complexity-related source metrics. These p-values are size-adjusted model p-values from OLS with log(repository size); they are not corrected for multiple comparisons.
## 5. Discussion
### 5.0 Maintainability (secondary)

The size-adjusted association between DI usage and better structural properties is consistent with the trend reported by Razina and Janzen [3], but the sample is small (57 repositories), the grouping is a construct-based proxy rather than a validated strategy label, and the coupling measure is crude. We therefore treat this as a promising secondary finding rather than a primary contribution.

### 5.1 Implications for practitioners
DI strategy should not be selected on performance assumptions alone. The corpus has shown that FastAPI-native DI has been the dominant detected approach, while the benchmarks have shown that measured performance has depended on the particular implementation and workload. Developers who evaluate a change should consider application structure and maintainability alongside latency, and should benchmark the relevant request paths under a workload that reflects their own operating conditions.

A build-once container has been indistinguishable from direct resolution below capacity. Developers should adopt such a container for centralised wiring and overridability, not for speed. They should never build a container per request, because this has been the only construct that has measurably cost latency. Middleware-managed DI has been the only app-dependent arm, so teams should load-test it specifically.

### 5.2 Implications for framework maintainers

`Security()` has appeared in 104 repositories (4.8%), far below `Depends()` at 62.9%. The repository data alone cannot explain this gap. It may reflect limited familiarity, uncertainty about the distinction between the constructs, or application-specific design choices. We have not tested any of these explanations, so we have treated the gap as an observation rather than a documentation problem. Any documentation change should follow a developer study.
### 5.3 Implications for researchers

This study has demonstrated the value of separating corpus-level characterisation from controlled and real-world performance evaluation. Repository mining has described detected adoption patterns. The controlled application has enabled comparisons under a common workload. The real-world replacements have examined how those comparisons behave in selected existing applications. These forms of evidence answer different questions and should not be treated as interchangeable. Prevalence does not demonstrate performance superiority, and a benchmark result does not explain why a strategy is adopted.

---

## 6. Threats to Validity

### 6.1 Internal validity

The observed performance differences may have been affected by implementation choices within each DI variant. Although the benchmark variants were designed to preserve application behaviour, changes to dependency resolution, resource lifetimes, caching, and authentication may have introduced differences beyond the DI mechanism itself. Response-parity checks and consistent resource allocation have reduced this risk but cannot guarantee behavioural equivalence across all execution paths.

Performance measurements are also susceptible to environmental variation, including operating-system scheduling, cache state, connection reuse, and background activity. The controlled benchmark has used a common execution environment and consistent resource allocations. The real-world benchmarks have used fresh processes for individual grid cells and randomised execution order. These controls cannot eliminate all measurement variability.

The corrected Tier-1 run has rested on working-tree modifications without a commit SHA, and a config-hash discrepancy exists between the archived fingerprint and a fresh local recompute. We have disclosed this provenance gap rather than resolve it.

### 6.2 Construct validity

The AST parser has identified DI patterns through predefined syntactic rules and heuristics. Consequently, it may have produced false positives or false negatives when repositories used patterns not covered by these rules. S1 has represented repositories in which no supported DI pattern was detected, not repositories without any dependency management. S3 has relied on heuristics for application-side dependency wiring, and alternative implementations may have remained undetected. The S4 classification has been limited by a predefined list of 29 external DI libraries.

### 6.2b Maintainability (secondary)

The maintainability analysis uses a small, non-random subset with construct-based grouping, a crude coupling proxy and no churn data. The Maintainability Index and cyclomatic complexity are not independent metrics. The size-adjusted p-values come from OLS models controlling for log(repository size); they are not corrected for multiple comparisons.

### 6.3 External validity
The corpus has consisted exclusively of publicly accessible GitHub repositories and may not represent private, proprietary, or internally hosted FastAPI applications. The study has also excluded legitimate single-file applications.

The controlled benchmark has used limited application logic and cannot represent the full range of workloads, dependencies, and resource constraints found in production systems. The real-world experiments have complemented the benchmark by evaluating modified DI implementations in four repositories. Repository selection has been influenced by benchmarking feasibility and eligibility criteria, including popularity and licensing requirements. The selected applications may not represent the broader range of FastAPI systems. Only one endpoint per application has been benchmarked, and S4 has not been evaluated in `azure-samples` because the tested endpoint did not cross the DI container boundary.

The Tier-2 benchmark has been preliminary by protocol, with K3 and K5 repetitions and min-max reporting. The findings should be interpreted as comparisons under the evaluated conditions rather than universal estimates of DI overhead.

### 6.4 Conclusion validity

Several constructs and idioms have occurred at very low frequencies. These observations have been insufficient to support strong population-level conclusions and have remained descriptive. Small measured differences should not automatically be interpreted as practically meaningful, even where statistical significance has been observed. Effect sizes and variability have been reported alongside point estimates.

---

## 7. Conclusion

We have characterised dependency injection practices across 2,179 FastAPI repositories and have evaluated the runtime performance of different DI strategies through controlled and real-world benchmarks. FastAPI-native DI has been the predominant detected approach, while manual and external DI libraries have remained comparatively uncommon. The low prevalence of `Security()` relative to other constructs remains unexplained and awaits a developer study. Performance results have varied across implementations, execution modes, and applications, without establishing a universally superior strategy. These findings have highlighted the importance of evaluating DI choices under representative workloads rather than assuming their runtime costs. Future work should investigate maintainability, testability, and developer decision-making to provide a more comprehensive understanding of the trade-offs among DI strategies. It should also probe coding agents for their DI choices and compare those choices against the corpus and the benchmark.
---

## Appendix A: Artefact Index

| Result | Source artefact |
|---|---|
| Corpus funnel and accepted set | `corpus/manifest.json`, `corpus/exclusion_log.json`, `corpus/filter.py` |
| S1 to S4 and constructs | `corpus/reports_v0.4/*.json`, `extractor/verdict.py` |
| Manual validation | `docs/peer_review_results.md`, `analysis/out/s1s4_interrater_matrix.json` |
| Dependency graphs | `corpus/reports_v0.4/*.json` (graph fields) |
| Size correlation | `analysis/out/rq1_size_correlation.txt` |
| Ecological groups | `docs/s1s4_c1c4_tables.md` |
| Tier-1 benchmark | `analysis/syncasync/results/main/cells.csv`, `results/final_r2.json` |
| Tier-1 config hash | `results/config_hash*.json`, `box6_snapshot/results/config_hash.json` |
| Tier-1 work equivalence | `analysis/syncasync/results/work_equiv/*.json` |
| C1 to C4 benchmark | `study_c1_4/variants_c1c4/results_c1c4/main/cells.csv` |
| Tier-2 benchmark | `analysis/tier2_transform/results/v2/REPORT_phaseB_vs_reviewgate.md` |
| Tier-2 per-arm tables | `analysis/tier2_transform/results/v2/ALL_ARMS.md` |
| Tier-2 decision brief | `docs/decision_brief.md` |

## Appendix B: Construct Definitions

The four strategies (S1 to S4) and four constructs (C1 to C4) are defined in Section 2.1. The classifier applies them in the priority order S4, S2, S3, S1. The construct detectors are independent and can co-occur, which is why the ecological groups in Section 4.1 contain combinations such as `dy` and `ady`.

---

## References

1. Stack Overflow Developer Survey 2025. FastAPI adoption among Python web frameworks.
2. JetBrains State of Python 2025. FastAPI usage share.
3. Fowler, M. Inversion of Control Containers and the Dependency Injection pattern.
4. FastAPI documentation. `Depends`, `Security`, and `Annotated` constructs.
5. GitHub documentation. Dependency graph and dependents.
6. Cohen, J. A coefficient of agreement for nominal scales.
7. Gwet, K. L. Computing inter-rater reliability and its variance in the presence of high agreement.
8. k6 documentation. HTTP load testing.
9. dependency_injector documentation.
10. Dishka documentation.