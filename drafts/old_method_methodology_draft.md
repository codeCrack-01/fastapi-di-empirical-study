# Old method draft: repository taxonomy, practitioner concerns, and linked tests

Status: working draft, written locally on 2026-12-04. This draft reconstructs the earlier design, before the current "Depends on What?" scope replaced it. It does not push to Overleaf. It reports no practitioner theme share because no person has coded the pilot threads yet.

**Scope note.** The active scoped paper demotes practitioner reports to motivation and uses three candidate patterns. This draft keeps the old RQ2 claim register because that is the method under reconstruction, and it labels every current-kit number as protocol status rather than a completed result.

## Why this draft exists

We have built the old method from three linked parts. RQ1 has described what FastAPI developers put into route dependencies. RQ2 has collected what practitioners say about those dependencies. RQ3 has tested a small number of those statements with repository analysis and controlled benchmarks. The P1, P2, and P3 runs have belonged to RQ3. They have not formed a fourth taxonomy, and they have not compared S1-S4 or C1-C4 against one another.

The confusion comes from label families that share letters. S1-S4 and C1-C4 name things that appear in repositories. P1, P2, and P3 in the current scoped study name three candidate patterns that we have tested on one host. We have used S and C labels to answer "what do projects do?" We have used P labels to answer "which reported problems hold up when we test them?"

Three groups have needed this evidence. Practitioners choosing a wiring style have needed to know which reported problems have measured support. Maintainers of FastAPI and container libraries have needed to know which constructs appear in real routes. Tool builders, including teams that generate FastAPI code, have needed a tested basis for guidance instead of repeated forum advice.

### Do not mix the P labels

Other documents in this repository reuse the letter P. The old preregistration labels four execution models P1 direct, P2 depends, P3 middleware, and P4 container. An old manifest labels classifier validation P1 and execution-mode analysis P2. This draft keeps the current scoped labels P1, P2, and P3 for chain depth, blocking call, and heavy object. These names do not map onto one another. When we write "P2 lab result" here, we mean the blocking call inside `async def`, not the preregistered `P2 depends` version and not the old manifest's execution-mode analysis.

## Research questions

| Question | Data and method | Output |
|---|---|---|
| RQ1. Which dependency strategies and built-in constructs do projects use, and how often? | AST extraction over 2,179 accepted repositories. We have classified each repository into S1-S4 with precedence S4 > S2 > S3 > S1, and we have counted C1-C4 independently. | A typical setup, prevalence tables, construct co-occurrence, dependency graph depth, and hub structure. |
| RQ2. What problems do practitioners report, and which claims can we test? | Grey literature review of GitHub discussions, GitHub issues, and Stack Overflow threads. Two raters build a codebook, code independently, and resolve disagreements with a third person. | A claim register with themes, evidence levels, source counts, and a testability flag. |
| RQ3. Which claims have held up under our repository data and benchmark tests? | The linking rule has connected RQ2 claims to RQ1 measurements and to the P tests. We have reported each linked claim as supported, not supported, mixed, or not checkable from our data. | Bounded verdicts and a short guideline built only from tested claims. |

The guideline has not formed a separate research question. It has drawn only on claims that have passed the RQ3 verdicts.

## Methodology diagram

```mermaid
flowchart LR
  A[(GitHub dependency graph<br/>5,000 candidates)] --> B[Four eligibility rules<br/>2,179 accepted repositories]
  B --> C[AST extraction v0.4<br/>S1-S4 classification<br/>C1-C4 counts<br/>dependency graphs]
  C -->|2,179 repository records| RQ1([RQ1: typical setup])

  D[(Grey literature frame<br/>GitHub 1,114 + Stack Overflow 1,327<br/>2019-01-01 to 2026-11-30)] --> E[Pilot 60 threads<br/>full 300 IDs frozen<br/>human coding pending]
  E --> RQ2([RQ2: claim register])

  RQ1 -->|construct presence and graph shape| L{Linking rule}
  RQ2 -->|claims with >= 3 independent sources| L
  L -->|pattern detectable and measured| P1[P1: chain depth<br/>65-cell v2 run]
  L -->|pattern detectable and measured| P2[P2: blocking call in async def<br/>90-cell run]
  L -->|pattern detectable and measured| P3[P3: heavy object per request<br/>60-cell full run<br/>parked as inconclusive]
  P1 --> RQ3([RQ3: bounded verdicts])
  P2 --> RQ3
  P3 --> RQ3
  RQ3 --> G[Guideline from tested claims only]
```

The diagram shows the intended flow. The RQ2 box has not produced a claim register yet, so the links from RQ2 to the P tests describe the design, not a completed hand-coding result.

## RQ1: the repository taxonomy

We have used two axes in RQ1. The S axis names the dependency management strategy that the extractor has assigned to a repository. The C axis names the syntax that the extractor has found in that repository. A repository can contain several C constructs while receiving one S label.

| S label | Meaning |
|---|---|
| S1 | No core DI construct, no manual wiring, and no external container. |
| S2 | FastAPI framework DI through `Depends`, `Security`, or `Annotated[..., Depends]`. |
| S3 | Manual or user-defined wiring without framework DI or an external container. |
| S4 | A third-party container signal, graded by the extractor as `wired` or `api`. |

We have applied the precedence S4 > S2 > S3 > S1. Under the final v0.4 classification, S1 has 758 repositories (34.8%), S2 has 1,369 (62.8%), S3 has 45 (2.1%), and S4 has 7 (0.3%). We have treated S3 and S4 as provisional because the reference set has contained few of those cases. All seven S4 repositories carry the weaker `api` grade, which records an imported container and not a container reached from a request path.

A later v0.5 parser broadens S3 with Fowler-style manual forms and gives 518 / 1,368 / 286 / 7. It moves 240 repositories from S1 and 1 from S2 into S3, and it leaves the C1-C4 ecological groups nearly unchanged. We use v0.4 for the old method counts and report the v0.5 shift as a sensitivity check, not as a replacement.

| C label | Construct | Repositories in v0.4 |
|---|---|---:|
| C1 | `Depends(...)` | 1,372 (62.9%) |
| C2 | `Security(...)` | 104 (4.8%) |
| C3 | `Annotated[T, Depends(...)]` | 384 (17.6%) |
| C4 | Generator or yield dependency | 762 (35.0%) |

C1 has acted as a prerequisite for C3 and C4 in the extracted data. We have found no repository with C3 or C4 but no C1. We have therefore reported C3 and C4 in their mixed forms, for example C1+C4 and C1+C3+C4, instead of forcing pure groups that do not appear.

RQ1 has also measured graph shape. Non-empty dependency graphs have appeared in 1,338 repositories (61.4%). The median maximum depth has been 2 and the maximum observed depth has been 7. `get_db` has acted as the largest hub. These figures have supplied the "common enough" check for later tests.

> **Summary of RQ1.** We have found framework-native DI as the dominant detected shape (S2, 62.8%) and `Depends` as the dominant construct (C1, 62.9%), with shallow graphs (median maximum depth 2). **Implication:** Practitioners and tool builders should treat framework-native DI with shallow hub chains as the typical setup, while treating S3 and S4 as rare and weakly validated.

## RQ2: practitioner concerns through the grey literature review

We have designed RQ2 as a grey literature review (GLR), not as a separate performance study. The review has asked what practitioners report, why they report it, what evidence they give, and whether our assets can test the claim.

Two layers sit behind this section. The old GLR protocol is a pilot draft from 21 November 2026. It sets a weekend pilot of 20 to 30 included sources and treats the full review as future work. The current sourcing kit is the operational layer. It keeps the codebook, independent coding, evidence levels, and linking rule, and it replaces the small pilot with a blind 60-thread sample drawn from a 2,441-thread frame. The full sample stays at 300 threads.

The current protocol has frozen a strict frame rule. A GitHub discussion, GitHub issue, or Stack Overflow thread enters the frame when its title or first post contains `Depends`, `Security(`, `dependency_overrides`, or the phrase "dependency injection". The words "dependency" and "dependencies" alone have not qualified a thread. We have accepted lower recall under this rule.

We have built a frame of 2,441 threads: 1,114 from GitHub Questions and Issues, and 1,327 from Stack Overflow. We have frozen 300 IDs with seed 42. The pilot uses the first 60 threads, with 20 in Round 0 and 40 in Round 1. No person has coded a thread yet.

Two raters, both outside the group that prepared the kit, have taken the coding assignment. They will build their codebook from Round 0 and will code Round 1 independently. A third person will adjudicate only disagreements. The protocol counts `UNCLEAR` against precision. It computes theme shares over related threads only and reports the unrelated share as frame precision. A theme covers a related thread when the raters mark it as the primary theme, a secondary theme, or the matching flag. The protocol uses Wilson intervals for every share and labels pilot results as provisional. The pilot cannot decide the 5% rule because a 5% theme rests on about three threads.

The linking rule decides whether a practitioner concern connects to our own measurements. A concern links only when it names a pattern that our AST extraction or benchmark can detect and when we have a corresponding measurement. The protocol reports both matches and mismatches. A concern with no match stays "not checkable from our data", not a finding.

> **Summary of RQ2, protocol status.** We have built a 2,441-thread frame and a blind 60-thread pilot, but no person has coded the pilot. **Implication:** The claim register cannot yet count practitioner concerns or confirm source support for the P tests, so RQ3 cannot use theme shares to decide which tests remain central.

## RQ3: what the P tests have measured

RQ3 converts linked claims into tests. The old GLR protocol asks for claims with at least three independent sources, a feasible test with our assets, enough prevalence to matter, and no settled answer in the FastAPI documentation. The current three P tests occupy that role. The human coded claim register has not yet confirmed their source counts, so we label them as preselected candidate tests rather than GLR-selected claims.

### P1: chain depth and the sync dependency hop

P1 has tested the claim that dependency chains add per-request work, especially when a sync dependency sits behind an async route. The chain-depth runner has measured hop counts at fixed depth. Chain depth excludes the sync leaf, so depth D yields D+1 calls. The chain sweep covers depths 1, 2, 5, and 7, which produce 2, 3, 6, and 8 calls in the sync chain, and it runs async depths 2 and 7 as separate conditions.

The randomized v2 file has 65 rows: 60 design cells and 5 drift references. It reproduces sync depths 1 and 2 at 600 and 900 r/s and async depths 2 and 7 at 900 r/s, with fidelity 1.0 in every cell and no errors. Its median p99 values lie between 0.46 and 0.77 ms, with a maximum of 2.29 ms. The earlier depth sweep reaches median p99 values of 2.9 ms at depth 5 and 3.9 ms at depth 7, both at 900 r/s. These are small absolute tails at these rates. We treat P1 as a clean mechanical check of hop counts, not as a large latency result. We have not rerun the test on the laptop and have not mixed hosts in a comparison.

### P2: blocking call inside `async def`

P2 has tested the claim that a blocking call inside an async route hurts other requests on the same event loop. The benchmark has used three versions that return the same JSON shape. `p2_block` has called `time.sleep(50 ms)` inside `async def`. `p2_thread` has called the same sleep from a sync route, so the work has run in a worker thread. `p2_async` has awaited `asyncio.sleep(50 ms)`.

The canonical run in `scoped_results/p2.tsv` has 90 cells, 10 repetitions per cell, and no errors. At 10 r/s, p99 medians have ranged from 51.3 ms to 52.7 ms across versions. At 20 r/s, `p2_block` has produced a p99 median of 311.6 ms [306.8, 324.8], while `p2_thread` and `p2_async` have stayed near 51.6 ms and 52.2 ms. At 40 r/s, `p2_block` has hit the 10 s k6 timeout with 246 drops and 27.75 achieved r/s. We have reported that cell as overload, not as latency. We have kept the raw medians and ranges and have trimmed no outliers.

This has given RQ3 its clearest supported claim. The same blocking call has produced a different cost depending on where the runtime has executed it.

### P3: heavy object built per request

P3 has tested the claim that building a heavy object inside a per-request dependency costs more than building it once at startup. Both versions have used a sync dependency on an async route, so the thread hop has stayed constant. Only the object lifetime has changed.

The low-rate pilot has used seven cells on a 50 MiB numeric array. p99 has stayed near 9 ms through 80 r/s, reached 12.3 ms at 120 r/s, and reached 55.4 ms at 160 r/s with no drops. The full run in `p3_results/p3_full.tsv` has 60 cells, 10 repetitions per cell, and no errors.

| Version | Rate r/s | p99 median [min, max] ms | Achieved r/s | Max dropped |
|---|---:|---:|---:|---:|
| `p3_per_request` | 80 | 9.1 [9.0, 9.3] | 80.05 | 0 |
| `p3_per_request` | 160 | 38.5 [16.8, 72.4] | 160.05 | 0 |
| `p3_per_request` | 320 | 10,001.0 [10,001.0, 10,001.1] | 190.72 | 2,594 |
| `p3_startup` | 80 | 9.0 [8.8, 9.1] | 80.05 | 0 |
| `p3_startup` | 160 | 52.6 [13.4, 92.5] | 160.05 | 0 |
| `p3_startup` | 320 | 10,001.0 [10,001.0, 10,001.1] | 190.68 | 2,606 |

At 80 r/s the two versions have looked identical. At 160 r/s the medians have differed, but the ranges have overlapped heavily and neither version has dropped work. At 320 r/s both versions have saturated at about 190.7 achieved r/s with roughly 2,600 drops. We have reported the 320 r/s cells as overload. The benchmark has loaded a 50 MiB array and has returned one shape lookup, so it has not isolated construction cost from request handling. We have parked P3 as inconclusive, not negative. We have not mixed this 50 MiB run with the 100 MiB P2 run in a comparison.

> **Summary of RQ3.** We have supported the blocking-call claim through P2 and have treated P1 as a clean chain-depth check. We have left P3 inconclusive because the two versions have overlapped at the only clean comparison rate and have collapsed together under overload. **Implication:** Practitioners should keep blocking calls out of `async def` routes. They should not yet change object lifetime because of our P3 data, and researchers should not present P3 as a cost result without a test that isolates construction.

## What the P runs were for

We have run P1, P2, and P3 to supply the measurement side of the linking rule. Without them, RQ1 would have shown what appears in repositories and RQ2 would have shown what people report, but the paper could not say which reports have held up under our own tests. The P runs have let RQ3 produce bounded verdicts, and those verdicts have fed the guideline.

The P runs have not answered which S or C label is best. Earlier work compared S1-S4 strategies and C1-C4 constructs, but the old benchmark evidence carried confounds, and the current scoped plan has moved that comparison out of the main paper. We have used the P runs for a narrower job: test specific claims about where work runs and how often it runs.

The current sourcing protocol has not finished. The raters have not coded the pilot, and the 5% rule is reserved for the full 300-thread sample. If the full-sample shares for performance and sync/async each fall under 5% of related threads, P1 and P2 move to an appendix labelled exploratory and RQ3 shrinks. If lifecycle covers at least 5%, and we can write it as an AST pattern with a feasible test, it becomes a candidate pitfall. Until then, we have kept the P runs as measured evidence with their provenance and limits, not as a settled final selection.

## Provenance and limits

We have run the extraction, the S1-S4 and C1-C4 detectors, the P2 detector, and the P2 benchmark before the current plan freeze. The sourcing README records the first-run dates. We have not presented these runs as preregistered under the later scoped protocol.

We have used one host for the P2 and P3 benchmark comparisons, and we have recorded model size and hash in each metadata file. We have not mixed the 100 MiB P2 result with the 50 MiB P3 result. We have not trimmed latency outliers. Reported precision comes from human raters only, with `UNCLEAR` counted against precision.

The grey literature protocol has accepted lower recall. Threads that discuss a dependency problem without one of the four frame tokens have stayed outside the frame. Questions undercount silent problems, and some developers now ask assistants instead of forums. FastAPI changes over time, so the review records the version when a thread states one.

## Open items before this draft can become paper text

1. Two named raters need to code the 60-thread pilot, first Round 0 and then Round 1, with third-person adjudication of disagreements.
2. The claim register needs to confirm source counts and evidence levels before any P test gains the label "GLR selected".
3. The full 300-thread decision needs to settle the 5% rule and the main-paper position of P1 and P2.
4. P2 needs the 30-match hand check with handler async-ness and reachability recorded.
5. P3 needs source support before any new lab work. The user has not asked for a rerun, so P3 stays parked.

## Writing checklist

- Active voice throughout; present perfect for completed work; future tense for steps that have not happened.
- Repeated concepts: kept S and C labels in RQ1, P labels in RQ3, and the purpose of the P runs in one closing section.
- Transitions and connecting words: used at section openings and between findings.
- Simple language and defined terms: S, C, P, RQ, and frame precision defined at first use.
- No em dashes or en dashes: none used.
- Motivation and stakeholders: practitioners, maintainers, tool builders, and researchers named.
- Methodology diagram: included with data sources, counts, per-RQ flows, methods, and outputs.
- Summary boxes: included for RQ1, RQ2, and RQ3, with the RQ2 box labelled as status because no coding exists yet.
- Grey literature evidence: protocol and frame counts recorded, no quotes or theme claims invented.
- Related work: not included in this methods-only draft.
