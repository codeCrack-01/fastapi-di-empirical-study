Dependency Injection in FastAPI
Zain Ahmed Khan, Yahya Ahmed, Hassan Tayyab, Abdul Ali Bangash. Lahore University of Management
Sciences


Abstract
FastAPI's built-in dependency injection (DI) is ubiquitous, yet developers keep debating whether it
should be preferred where latency matters. We characterise how DI is used in open-source FastAPI code
and test when DI choices affect request latency. We mined and filtered 2,179 repositories (from 5,000
dependency-graph candidates) with a validated AST classifier, benchmarked four strategies and four
constructs on a controlled application, and ran a 2x2 factorial (getter execution mode x resolution style)
on one real endpoint. FastAPI-native DI is the dominant detected approach (62.8% of repositories; the built-in Depends() construct appears in 62.9%, a slightly different definition),
34.8% show no detected DI, and manual and third-party DI are rare. Real dependency graphs are shallow
(median maximum depth 2). In the controlled application, direct resolution and a build-once container
were fastest and indistinguishable from each other, while Depends trailed them with synchronous
providers and was close to them with asynchronous ones. On the real endpoint, a synchronous getter
resolved through Depends saturated at 3,200 req/s (median p95 about 350 ms), whereas an async
getter, or an inline call, stayed near 1.4 ms (10 replicates per arm, no overlap). Conclusion. The execution
mode of a dependency, not the DI pattern, is the main latency lever we found; Depends is a safe default
when providers are asynchronous or load is moderate. Absolute latencies varied across sessions, so we
report within-session contrasts only.

1. Introduction
FastAPI makes dependency injection an everyday feature: a route declares what it needs with Depends()
and the framework resolves it per request. The framework is widely used [21, 22] and is a common
choice for serving machine-learning and AI applications (see limitations). Alongside the built-in mechanism,
developers wire dependencies by hand or adopt external containers. Online discussions about which
approach is best often appeal to performance, yet the empirical DI studies we could find cover only Java
[2 to 6], and we are not aware of a systematic measurement of what FastAPI developers do or what each
choice costs under load. (see limitations)

Three audiences need this evidence. Practitioners choosing a DI approach need to know whether the
choice can hurt latency, and when. Maintainers of FastAPI and of DI containers need to know how their
constructs are used. Researchers need a reproducible corpus of real FastAPI applications. Tools that
generate FastAPI code, including coding assistants, plausibly reproduce whatever patterns dominate
public code and discussion, which raises the value of an accurate picture of those patterns. We do not
measure assistant behaviour here and leave it as future work.

We ask the following research questions.

    •​ RQ1. Which DI strategies and built-in constructs are used, and how often, across open-source
       FastAPI repositories?
    •​ RQ2. What dependency graphs do real FastAPI projects form, and how common are synchronous
       and asynchronous dependencies?
    •​ RQ3. How do DI strategies and constructs compare in tail latency in a controlled application,
       across loads and execution modes?
    •​ RQ4. Do the controlled effects appear in a real application, and what explains them?

In brief, native DI dominates, graphs are shallow, and the latency differences we can attribute to a cause
trace to whether a dependency runs synchronously, not to which DI pattern is used.

Contributions:

    1.​ A census of 2,179 FastAPI repositories with strategy, construct and dependency-graph
        characterisation.
    2.​ An AST classifier validated against human labels, with per-class accuracy and its limits reported.
    3.​ A controlled benchmark of five strategies and four constructs with work-equivalence and
        response-parity checks.
    4.​ A factorial case study on a real endpoint that separates the getter's execution mode from the
        resolution style, together with a documented account of how load-model and session effects
        changed absolute results, which is a methodological caution for similar benchmarks.

2. Background and Related Work

2.1 Definitions
Fowler [1] distinguishes dependency injection, where a separate assembler supplies the dependency
(constructor, setter or interface injection), from Service Locator, where the class asks a locator for it. He
treats direct instantiation inside the class as the naive baseline that both remove, and concludes that the
choice between the two matters less than separating configuration from use. We adopt that taxonomy
and note that FastAPI's Depends() is a further shape, framework-resolved parameter injection, outside
his three forms.

    •​ S1, no detected DI: direct instantiation, module-level globals, or anything the detector does not
       recognise.
    •​ S2, FastAPI built-in DI: Depends() or Security().
    •​ S3, manual dependency management: hand-written injection with an external wiring site, or a
       locator or registry. (see limitations)
    •​ S4, third-party container: one of 29 external DI libraries.
    •​ C1 Depends(); C2 Security(); C3 Annotated[T, Depends()]; C4 generator (yield) dependency.
    •​ Load fidelity: achieved over offered request rate. Knee: the highest rung of the ladder {20, 40,
       ..., 2560, 5120} req/s with p95 at most three times the p95 at 10 req/s, errors at most 1% and
       fidelity at least 0.98.

2.2 Related work
We position the study against four bodies of work.
Empirical work on DI. The empirical DI studies we found target Java. Yang et al. [2] studied how DI is
used in Java projects. Razina and Janzen [3] compared 20 pairs of open-source projects with and without
DI and found no clear correlation with coupling and cohesion, only a trend toward lower coupling at
higher DI use. Sun and Kim [5] report that DI improves maintainability under a DI-aware coupling metric
but not under plain coupling between objects. Laigner et al. [4] catalogue Java DI anti-patterns and
measure their occurrence in open-source and industrial projects, and Hundsdorfer et al. [6] propose
DI-aware regression test selection. None of these characterises DI in a Python web framework or
measures its runtime cost, which is what we do.

Mining software repositories. Mining studies warn that GitHub samples contain many personal, toy and
inactive repositories [7, 8]. We therefore sample through GitHub's dependency graph [13] and report
results by project size, and we return to the same warning in Section 6.

Web-framework performance benchmarks. Benchmarks often change application logic between arms.
We hold logic, queries and responses constant and verify parity, and we follow guidance on statistically
rigorous performance evaluation by using replicates, randomised interleaving and explicit validity rules
[9, 14].

What the FastAPI community already knows. FastAPI's documentation describes how def and async def
functions are executed [12]. Community material shows awareness that synchronous dependencies are
dispatched to a thread pool: an issue-tracker discussion [17], a blog post on the thread-pool overhead of
synchronous dependencies [20], and third-party packages that let developers opt out of the thread hop
[18, 19]. We did not find a controlled measurement of the effect, of its interaction with DI strategy, or of
how common it is in real code (see limitations). Those are our contributions; the mechanism itself
should not be presented as new.

3. Method

3.1 Corpus
We started from the 5,000 repositories that GitHub's dependency graph [13] lists as depending on
FastAPI and applied four rules in sequence: not a fork or archived (800 excluded), clone or metadata
failure (224), no production file importing FastAPI (516), and fewer than two production files importing
FastAPI (1,281). This left 2,179 repositories (384,206 Python files). (see limitations) The corpus is not a
random sample of FastAPI projects and over-represents small and tutorial-like ones [7, 8], so we report
results by project-size quartile.

3.2 Classification and validation
An AST classifier assigns the first applicable label in the order S4, S2, S3, S1, and detects C1 to C4
independently. Two raters labelled 232 repositories independently (97.84% agreement, Cohen's kappa
[10] 0.9475, Gwet's AC1 [11] 0.9750); because they used almost only S1 and S2, kappa is inflated for rare
classes. Against the 327-repository reference set the parser reached 91.13% agreement (kappa 0.8064,
AC1 0.8954).
Class                         Precision                                    Recall

S1                            0.915                                        0.701

S2                            1.000                                        0.996

S3                            0.368                                        0.737

S4                            1.000                                        1.000

The reference set contains 230 S2, 77 S1, 19 S3 and one S4 repository, so validation says little about S3
and S4. The confusion matrix below shows 29 parser errors: 23 gold-S1 repositories labelled S3, five
gold-S3 repositories labelled S1, and one gold-S2 repository labelled S3. Only 14 of the 38 repositories
the parser labelled S3 are truly S3, so S3 precision is 0.368 and S3 prevalence in the corpus is provisional
and probably overstated; S1 recall of 0.701 means nearly a third of true no-DI repositories were labelled
S3. The two raters disagreed on five of the 232 repositories both labelled.

Reference \ Parser                        S1          S2           S3           S4            Total

S1                                        54          0            23           0             77

S2                                        0           229          1            0             230

S3                                        5           0            14           0             19

S4                                        0           0            0            1             1

Total                                     59          229          38           1             327

(see limitations)

3.3 Controlled benchmark (ReviewGate)
ReviewGate is a feedback service with twelve endpoints over SQLite. We compared five strategies (S1
direct; S2 Depends; S3 middleware-managed; S4 with a dependency-injector container built once at
startup; S4 with Dishka) at 600 to 900 req/s, and four constructs in a separate run at 700 to 1,200 req/s,
each in a synchronous and an asynchronous model. Each arm used one pooled connection per request,
returned byte-identical responses and ran in a fresh process. The strategy run produced 480 study cells
with no failures and fidelity between 0.9847 and 1.0026. (see limitations)

3.4 Real-endpoint factorial and replacement grid
On the ciiceronee endpoint /simulations/active, both arms use the same dependency-injector container.
We crossed the getter's execution mode (sync def or async def) with resolution style (called inline or via
Depends) at 3,200 req/s, with 10 replicates per arm in interleaved random order and a fresh process per
run, once with the server unpinned and once with the server pinned to cores 0, 2 and 4 and the load
generator on core 6. A separate four-repository replacement grid (S1 to S4 patched into real
applications) is exploratory. (see limitations)

We selected four applications from the mined corpus. Eligibility required at least 50 stars, an MIT or
Apache license, a passing pytest suite and a representative route suitable for benchmarking, and
selection aimed to vary dependency-chain depth, application size and route cost. Each application
originally used S2 and was patched to S1 (direct service retrieval), S3 (middleware-managed providers)
and, where the route crosses the container, S4 (a dependency-injector container built once at startup).
Variants passed the application's test suite and returned identical response bodies before measurement.

Application      Benchmarked          S2 knee (req/s)      Getters on the    Notes
(GitHub          route                                     benchmarked
owner)                                                     path

ciiceronee       GET                  2,560                sync def          S4 uses the same
                 /simulations/activ                                          dependency-injector
                 e                                                           container; site of the 2x2
                                                                             case study

vstorm-co        GET /sessions        1,280                sync def        service lookup and token
                                                           (ServiceAuth to validation
                                                           ServiceDep)

johnsonhk88      [TODO route]         160                  async def         low-rate application

azure-samples GET /api/health         2,560                none              route never resolves a
                                                                             dependency; no S4 arm

(see limitations) The knee is each application's own S2 knee, so S2 is at or
beyond capacity at 1.25 and 1.5 times the knee by construction.

3.5 Load model and validity rules
Load is open-loop constant arrival rate (k6 [14]). Latency is reported only with fidelity, and cells with
fidelity below 0.98 or any errors are excluded from comparative claims and labelled as saturation.
Interpretation rules were fixed before the final pinned replication: comparisons are valid only below
saturation, arms are interleaved within one session, and a claim is dropped if its contrast does not
replicate. We use exact permutation tests, 95% confidence intervals and a 10% practical margin, with
replicate-level variability reported as recommended for statistically rigorous benchmarking [9]. (see limitations)
4. Results

4.1 RQ1: Strategies and constructs
Strategy                                                   Repositories                       Share

S2 FastAPI DI                                              1,369                              62.8%

S1 no DI detected                                          758                                34.8%

S3 manual (provisional, precision 0.368)                                    45                                 2.1%

S4 third-party container                                   7                                  0.3%

DI use rises with project size. S1 falls from 62.7% in the smallest quartile of importing files to 9.3% in the
largest, while S2 rises from 33.6% to 75.5%. S3 also rises (3.7% to 14.6%), but S3 labels are provisional
(Section 3.2). The number of importing files correlates with the count of core constructs (Pearson r =
0.584, Spearman rho = 0.616) but only weakly with having any core construct (r = 0.224).

Quartile (importing files)       Repositories    S1         S2        S3         S4      Any core
                                                                                         construct

Q1 (2 to 3)                      544             62.7%      33.6%     3.7%       0.0%    34.7%

Q2 (3 to 6)                      544             43.4%      49.6%     6.8%       0.2%    53.9%

Q3 (6 to 13)                     544             24.1%      69.7%     5.7%       0.6%    74.6%

Q4 (13 to 493)                   547             9.3%       75.5%     14.6%      0.6%    88.9%

Constructs (C1 to C4). The constructs overlap, so their shares are not parts of one distribution.
Depends() (C1) is the most widespread, in 1,372 repositories (62.9%) with 98,270 sites. Yield
dependencies (C4) come next by repositories (762, 35.0%) but have only 1,006 sites. Annotated[T,
Depends()] (C3) appears in 384 repositories (17.6%) with 12,496 sites, and Security() (C2) in 104 (4.8%)
with 620 sites. (see limitations)

Construct                            Repositories       Share of corpus       Sites     Mean sites per
                                                                                        using repository

C1 Depends()                         1,372              62.9%                 98,270    71.6

C2 Security()                        104                4.8%                  620       6.0

C3 Annotated[T, Depends()]           384                17.6%                 12,496    32.5

C4 yield (generator)                 762                35.0%                 1,006     1.3

Three patterns stand out. First, C1 is a prerequisite, not a peer: no repository uses C3 or C4 without also
using C1, so the Annotated form that FastAPI's documentation recommends never appears alone, and
only 28% of C1 repositories (384 of 1,372) have adopted it. The data cannot say whether this reflects
migration in progress, habit or the examples developers copy. Second, C4 is common but thin: a typical
repository with yield dependencies has about one site, which fits the dominance of a single
database-session provider among the largest hubs (get_db and get_session, Section 4.2). Third, C2 is rare
and concentrated: only three repositories use Security() without any other construct, and the 104
repositories that use it average six sites each, so Security() is almost always layered on Depends().

Combining the four detectors gives seven groups.

Group            Constructs present                                      Repositories         Share

c0_none          none of C1 to C4                                        804                  36.9%

c1_pure          C1 only                                                 422                  19.4%

c2_pure          C2 only                                                 3                    0.1%

dy               C1 and C4                                               506                  23.2%

ad               C3 and C1                                               136                  6.2%

ady              C3, C1 and C4                                           207                  9.5%

other            other mixes, including Security()                       101                  4.6%

Pure C3 and pure C4 repositories do not exist. Every group that contains a core construct classifies as S2
in at least 99% of cases, S3 appears almost entirely in c0_none, and S4 stays at or below 1% in every
group.

4.2 RQ2: Graphs and execution mode
Non-empty dependency graphs appear in 1,338 repositories (61.4%), with 62,200 function nodes and
88,198 edges. The median maximum depth is 2 and the maximum is 7; 58 repositories (4.3% of
graph-bearing repositories) reach depth 5 to 7. A total of 708 nodes have at least ten dependents, and a
few hubs dominate; the largest are listed below (counts are dependent edges, not repositories). (see limitations)

Hub                                                              Dependents

get_db                                                           24,014

get_current_user                                                 11,432

get_session                                                      5,014

require_admin                                                    3,030

require_permission                                               1,764

get_db_session                                                   1,390

require_role                                                     1,349

require_user                                                     960
For execution mode, a preliminary same-file count finds 7,630 synchronous and 3,005 asynchronous
Depends or Security targets (about 72% sync). This covers only about 12% of the roughly 89,300 targets,
because the rest are imported, and it is biased toward small projects, so we treat it as a lower-bound
illustration, not a prevalence estimate. (see limitations)

4.3 RQ3: Controlled benchmark
Median p99 latency in milliseconds for the strategy run, by offered rate in req/s:

Strategy                                     Model         600         700           800       900

S1 direct                                    sync          4.6         5.6           7.8       9.3

S2 Depends                                   sync          7.8         10.6          16.8      24.4

S3 middleware                                sync          9.2         13.0          16.1      29.1

S4 container, built once                     sync          4.4         5.3           7.5       8.7

S4 Dishka                                    sync          20.6        23.6          28.0      30.6

S1 direct                                    async         5.3         6.8           8.8       11.9

S2 Depends                                   async         5.9         8.0           10.3      12.7

S3 middleware                                async         8.5         13.2          17.0      29.1

S4 container, built once                     async         4.8         5.9           8.6       10.9

S4 Dishka                                    async         20.3        27.9          35.1      40.8

All 480 study cells met the fidelity threshold (0.9847 to 1.0026, median 0.9999), and drift references at
200 req/s stayed at 1 to 2 ms across the seven-hour run. Against S1, S2 is worse by 70% at 600 req/s and
162% at 900 req/s in the sync model, but by only 11% and 7% in the async model. (see limitations)

S1 and the build-once container were fastest; the test was inconclusive, so we do not claim equivalence. Depends
trailed them in the synchronous model but was close in the asynchronous one, a pattern consistent with
the sync-provider effect in Section 4.4 (see limitations). Middleware-managed DI and Dishka were consistently slower in both
models; we regard these as properties of our implementations, not of the patterns.

Among constructs, C1 and C3 did not differ. C2 showed lower synchronous p99 than C1 and C3 (12.22
versus 21.14 ms at 900 req/s; 59 versus 686 ms at 1,200 req/s), but the C2 arm kept request work in the
handler while C1 and C3 moved it into a synchronous provider. The gap therefore reflects where work
ran, not the construct, and we draw no conclusion about Security(); the comparison confounds construct with work placement. We read it as a second, unplanned
instance of the sync-provider effect.

Median p99 latency in milliseconds for the construct run, by offered rate in req/s. At 1,100 req/s
asynchronous C2 and C3 first fell below fidelity 0.98, and at 1,200 req/s so did C1 and C4, so the 1,200
column is a saturation measurement. Exact permutation tests gave p = 0.048 for sync C2 against C1 and
against C3, each with complete separation between repetitions, and p = 1.00 for C1 against C3 at 700 to
900 req/s.

Construct                        Model               700          900               1,200

C1 Depends()                     sync                13.19        21.14             685.78

C1 Depends()                     async               9.64         36.17             2,003.98

C2 Security()                    sync                7.67         12.22             59.28

C2 Security()                    async               9.81         26.83             1,759.23

C3 Annotated                     sync                13.05        21.97             345.55

C3 Annotated                     async               9.95         25.33             2,282.95

C4 yield                         async               10.94        39.19             1,941.21

C4 was measured in the async model only. (see limitations)

4.4 RQ4: Real endpoint
Median p95 latency in milliseconds at 3,200 req/s (range in parentheses), 10 replicates per arm:

Arm                  Getter              Unpinned                          Pinned

S2 Depends           sync def            352.1 (340.1 to 366.2)            349.2 (328 to 369)

S1 inline            sync def            1.4 (1.0 to 2.0)                  1.4 (1.0 to 2.2)

S2 Depends           async def           1.7 (1.1 to 2.4)                  1.4 (1.1 to 2.8)

S1 inline            async def           1.8 (1.0 to 3.1)                  1.4 (1.0 to 2.0)

Only the synchronous getter resolved through Depends degraded; making the getter async removed the
effect even with Depends, and the contrast survived core pinning. This is consistent with FastAPI
dispatching synchronous dependencies to a threadpool (default 40 threads) that becomes the bottleneck
at high rate. We have not separated pool exhaustion from per-call handoff overhead. [TODO, if run:
thread-limiter dose-response and an async wrapper that offloads the sync getter via a thread.]

Absolute numbers were not stable across sessions on the same instance type. Under a different load
script (600 maximum VUs, 10 s warmup) both the sync Depends arm and the inline sync arm saturated
near 260 ms p95 in one session, an ABAB session later served the same rate at 2 to 6 ms, and an earlier
replacement-grid figure (27 ms versus 4 ms) did not reproduce. The cause was not isolated (host state,
load script and server state were not separated). We therefore report only within-session contrasts and
treat the replacement grid as exploratory.
Replacement grid (exploratory). The table reports the four-application replacement benchmark (454
cells, no failed cells or window errors, fidelity 0.619 to 1.000, where values below 0.98 are saturation measurements). Values are median p99 latency in
milliseconds from a single earlier session that later sessions did not reproduce, and ‡ marks cells with
fidelity below 0.98, which are saturation measurements.

Application (S2 knee, req/s)        Rate, req/s (x knee)       S1       S2      S3      S4

ciiceronee (2,560)                  3,200 (1.25x)              4        27      69      31

ciiceronee (2,560)                  3,840 (1.5x)               9        239‡    324‡    240‡

vstorm-co (1,280)                   1,600 (1.25x)              3        3       7       4

vstorm-co (1,280)                   1,920 (1.5x)               4        34‡     11      93‡

johnsonhk88 (160)                   120 (0.75x)                75       67      154     69

johnsonhk88 (160)                   240 (1.5x)                 188      194     222     175

azure-samples (2,560)               3,200 (1.25x)              4        3       123     not measured

azure-samples (2,560)               3,840 (1.5x)               6        7       190‡    not measured

Three cautions apply. The 1.25x and 1.5x rows lie at or beyond S2's own capacity, so S1-versus-S2 gaps
there mix DI cost with capacity differences; the below-capacity rows (0.75x and 1.0x) are not yet
reported here [TODO]. The azure-samples route /api/health never resolves a dependency, so its S3
figures (123 and 190 ms) measure per-request middleware cost, not DI. And johnsonhk88 runs at 120 to
240 req/s, far too low to stress a thread pool, so it cannot discriminate between sync and async getters.
Only ciiceronee has a controlled test of the sync-getter explanation, the 2x2 above; vstorm-co shows its
S1-S2 gap only at 1.5x its knee.

5. Discussion
Practitioners. The DI pattern was not the latency lever we could demonstrate: Depends is a reasonable
default, and neither direct resolution nor a build-once container gave a measurable advantage in our
data below capacity. Execution mode did matter. Synchronous providers are dispatched to a threadpool
[12, 17], so on hot paths with cheap, non-blocking work an async def provider avoids that hop. Blocking
providers should not simply be made async, because blocking calls inside async def stall the event loop;
we did not measure that case. Dishka and middleware-managed DI were slower in our implementations,
so load-test them before adopting them on hot paths.

Maintainers. Security() appears in only 4.8% of repositories, and our data cannot explain why; any
documentation change should follow a developer study. The documentation [12] and community
material [17 to 20] already cover threadpool dispatch of sync dependencies, so the contribution here is
magnitude and a pointer to how common the condition may be.

Researchers. Prevalence does not show performance superiority, and benchmark results do not explain
adoption. Our load-model and session effects also show that latency without fidelity and generator
validation can mislead, and that within-session interleaved contrasts are safer than cross-session
absolutes.
6. Threats to Validity
Internal. Arm implementations may differ beyond the DI mechanism despite parity checks, and the C2
case shows work placement can confound comparisons; the full audit is pending. Absolute latencies
varied across sessions. The factorial covers one endpoint with a cheap in-memory getter. The mechanism
is consistent with the data but not isolated. The Tier-1 run rests on working-tree changes without a
commit SHA and has a configuration-hash discrepancy. (see limitations)

Construct. The classifier relies on syntactic rules; S1 is a residual bucket, so prevalence figures are lower
bounds on DI. S3 is provisional (precision 0.368) and the gold set holds one S4 repository. The 29-library
S4 list may miss containers.

External. Public GitHub repositories only; tutorial and small-project skew; four real applications with one
endpoint each, and the exploratory grid used few repetitions.

Conclusion. Several constructs are rare, equivalence tests are pending, and small differences should not
be read as practically meaningful.

7. Conclusion
FastAPI-native DI dominates open-source FastAPI code, dependency graphs are shallow, and the
performance differences we can attribute to a cause trace to whether dependencies run synchronously,
not to the choice of DI pattern. The practical takeaway is that developers should not assume DI pattern determines latency; execution mode does. Future work should isolate the threadpool mechanism, measure how
often real sync dependencies are pure, study maintainability and testability, and probe the DI choices
that coding assistants make against this corpus.

References
Entries marked were added from memory or from a search snippet and must be verified (authors,
venue, pages, URL) before submission.

    1.​ M. Fowler, Inversion of Control Containers and the Dependency Injection pattern, 23 January
        2004. https://martinfowler.com/articles/injection.html
    2.​ H. Y. Yang, E. Tempero and H. Melton, An empirical study into use of dependency injection in
        Java, Proc. 19th Australian Conference on Software Engineering (ASWEC), 2008.
    3.​ E. Razina and D. Janzen, Effects of dependency injection on maintainability, Proc. IASTED
        International Conference on Software Engineering and Applications, 2007.
        https://digitalcommons.calpoly.edu/csse_fac/34
    4.​ R. Laigner, D. Mendonça, A. Garcia and M. Kalinowski, Cataloging dependency injection
        anti-patterns in software systems, arXiv:2109.04256. https://arxiv.org/abs/2109.04256
    5.​ P. Sun and D.-K. Kim, Analyzing impact of dependency injection on software maintainability,
        arXiv:2205.06381, 2022. https://arxiv.org/abs/2205.06381
    6.​ S. Hundsdorfer, D. Elsner and A. Pretschner, DIRTS: Dependency injection aware regression test
        selection, Proc. IEEE Conference on Software Testing, Verification and Validation (ICST), 2023, pp.
        422-432. https://doi.org/10.1109/ICST57152.2023.00046
    7.​ E. Kalliamvakou, G. Gousios, K. Blincoe, L. Singer, D. M. German and D. Damian, The promises
        and perils of mining GitHub, Proc. Mining Software Repositories (MSR), 2014.
8.​ N. Munaiah, S. Kroh, C. Cabrey and M. Nagappan, Curating GitHub for engineered software
    projects, Empirical Software Engineering 22(6), 2017.
9.​ A. Georges, D. Buytaert and L. Eeckhout, Statistically rigorous Java performance evaluation,
    Proc. OOPSLA, 2007.
10.​J. Cohen, A coefficient of agreement for nominal scales, Educational and Psychological
    Measurement 20(1):37-46, 1960.
11.​K. L. Gwet, Computing inter-rater reliability and its variance in the presence of high agreement,
    British Journal of Mathematical and Statistical Psychology 61(1):29-48, 2008.
12.​FastAPI documentation, Dependencies and Concurrency and async / await.
    https://fastapi.tiangolo.com
13.​GitHub Docs, About the dependency graph. https://docs.github.com
14.​Grafana k6 documentation, open-model (arrival-rate) executors. https://grafana.com/docs/k6/
15.​dependency-injector documentation. https://python-dependency-injector.ets-labs.org
16.​Dishka documentation. https://dishka.readthedocs.io
17.​FastAPI issue tracker, sync dependency on async router, how does this work? (#11991).
    https://github.com/tiangolo/fastapi/pull/11991
18.​kludex/fastapi-dependency (GitHub repository and PyPI package).
    https://github.com/kludex/fastapi-dependency
19.​fastapi-cache-di (PyPI package). https://pypi.org/project/fastapi-cache-di/
20.​FastAPI performance: the hidden thread pool overhead you might be missing, DEV Community.
    https://dev.to/bkhalifeh/fastapi-performance-the-hidden-thread-pool-overhead-you-might-be-m
    issing-2ok6
21.​Stack Overflow Developer Survey 2025 (FastAPI adoption); carried over from the earlier draft's
    reference list.
22.​JetBrains, State of Python 2025 (FastAPI usage); carried over from the earlier draft's reference
    list.
