--- PAGE 1 --- Introduction:

Web applications rely on dependencies such as database connections and authentication services for supplying major application functionality. An important aspect of application design is managing how dependencies are created and supplied, as these influence how easily components are tested and maintained. Dependency Injection (DI) addresses this by supplying the component with the dependencies it requires eliminating the need for constructing dependencies internally. DI can be implemented through several ways, each organizing dependency resolution and resource management in a different way.

FastAPI provides a built-in dependency system through constructs such as Depends() and Security(), aiding in resource setup and cleanup. Developers can also implement DI through external libraries integrated within the constructs or build their own version of DI. The range of possible DI constructs leads to the question of how dependencies should be managed, as these not only lead to differences in application structure, but may affect runtime performance during request handling.

Understanding the choices of which DI to employ requires examination of both their adoption and their behaviour under load. Repository analysis establishes the patterns found in real world applications, while performance testing reveals runtime performances. Nevertheless, it is necessary to keep in mind that a commonly adopted strategy may not provide the lowest latency, while an application that performs well in a controlled environment may not yield the same result in an existing real-world codebase. This is the main motivation for this study where we perform empirical analysis connecting DI practices in FastAPI repositories with performance evaluations across controlled and real-world applications.

This study investigates the following research questions:

● RQ1: How prevalent are different dependency-injection strategies and built-in dependency constructs in the sampled FastAPI repositories? ● RQ2: How do the evaluated strategies and constructs compare in request latency and CPU usage across different request loads and synchronous and asynchronous configurations? ● RQ3: How do performance differences observed in a controlled application compare with those observed in existing FastAPI applications?

--- PAGE 2 --- 1-Methodology:

1.1-Repository mining:

The primary corpus that we have derived from 5000 open-source GitHub repositories by checking the declaration of FastAPI in the repository’s dependency graph. Initially, topic-based search for FastAPI was used, which returned 1000 repositories, but it was discovered via a manual survey by the authors that these results consisted predominantly of toy/template projects. Compared with the dependency-graph approach, only two of the 1000 repositories overlapped.

1.2 ,  Filtering repositories:

The filtering criteria for a repo to be eligible for parsing are as defined in the table below:

Eligibility Rule Criteria Explaination

E1 FastAPI imported in > 1 Python Several one-file projects were less than 5 lines file(s) and didn’t use FastAPI properly to study

E2 Repository is not forked or Inactive or deprecated codebases aren’t within archived scope of this research

E3 Created within 60 months A standard timespan of 5 years was selected duration

We chose repositories explicitly importing FastAPI, as only declaring it as a dependency does not guarantee actual usage. The reason we extended this to exclude single-file repositories is that a manual survey by the authors on a 20% sample showed that most of these consisted of ~5-line Python code, which wasn’t helpful in studying DI usage in FastAPI in real-world projects. This criterion could exclude legitimate single-file real use-cases of FastAPI, and we discuss this limitation further in our threats to validity section. Forked and archived we have excluded repositories to capture unique and active projects only. A 5-year time period was chosen as standard by the authors for the study so that the context stays relevant and old, deprecated practices could be mitigated. Note that 224 repositories failed during cloning. By the end of the filtering process, 2,179 repositories remained and formed the main dataset of our study.

1.3 ,  Classification:

The we have labeled repositories through an AST parser. The four categories S1 (No dependency injection), S2 (FastAPI’s built-in DI), S3 (Manually built dependency injection), S4 (dependency injection through external libraries) were defined through the

--- PAGE 3 --- authors’ review of a sample of repositories and subsequent consensus. The parser itself categorized the remaining repositories with the first label whose criteria was met, checked in the order: S4→S2→S3→S1. If a project included multiple patterns, the label with the highest priority was kept. The authors compiled a list of 29 external Dependency Injection libraries, and this was used by the parser to classify S4. For S2, the parser checked for calls to FastAPI’s built in dependency injection. For S3, we used Martin Howler’s check for identifying manual DI through Constructor injection, Setter or attribute injection, and registry lookup. Any remaining repositories were classified as having no detected dependency injection mechanism (S1). We acknowledge that this definition of S1 can lead to misclassifications and we discuss this further in our threats to validity. Within FastAPI, there exist multiple approaches to DI. Following the same sample-review process used to define S1-S4, the authors defined four construct types: C1-Depends( ), C2-Security( ), C3-Annotated[ T, Depends( ) ], and C4 - Generator pattern: yield. These patterns are not mutually exclusive and a repository can use several at once. C1 and C3 are listed in the FastAPI documentation, with C3 being the recommended construct (C1 includes those not using Annotated). C2 supports declaring OAuth2 scope requirements for security dependencies. C4 supports resource setup and cleanup. The parser identified them through their different syntactic signals within the code.

1.4 ,  Manual review evaluation:

To check the accuracy of the AST parser, two of the authors independently labelled 280 repositories manually and then calculated their agreement using Cohen’s kappa. The third author resolved disagreements between the first two authors to get the final labels.

1.5- Model app testing (ReviewGate):

To test and compare the performance of each pattern, the authors developed a controlled sample app that simulated a user-feedback service. The app itself contained minimal application logic connecting to a SQLite database accessed through twelve distinct paths/endpoints, each measuring performance on a different functionality of DI, through different tiers of authentication. The main motivation behind the app was to create an environment where the effect of external factors (application-specific functionality could favor a pattern) was minimized. The performance was evaluated on two metrics: request latency and CPU usage, both tested by incrementally increasing the number of requests per second from 200 to 1200. The app was evaluated on two sets of experiments, each executed separately inside the same sandbox (16GB RAM, 150GB SSD, and eight dedicated vCPUs) and carrying out the same task. We evaluated performance by testing four implementations centered on C1-C4. We then tested S1-S4 using S1 as baseline, C1 and C4 for S2, all three patterns for S3 and

--- PAGE 4 --- Dependency Injector and Dishka for S4. We chose these patterns for S2 and S4 as these were the two most frequently detected FastAPI’s built-in DI and external DI libraries, respectively.

1.6- Real World Testing: To evaluate whether the differences in performance observed in the sample app map to real world FastAPI apps, we tested our results on four repositories from amongst the mined candidates. Repositories were eligible if they had atleast 50 stars, an MIT or Apache license, a passing pytest suite, and a representative route suitable for benchmarking. Selection was aimed at varying dependency-chain dept, app size and route computation cost. Each app originally used S2 and was later tested on the other three patterns, S1 using direct service retrieval, S3 using middleware-managed providers and S4 using Dependency Injector. The correctness of the test suite was confirmed by checking behavioral equivalence through successful responses and identical response bodies before measurement; each variant passed the app’s test suite. Each measurement was run on a fresh server process, with the same hardware and package environment. The main test for each pattern was to access one endpoint benchmarked for each application with request rates of 0.75, 1.0, 1.25, and 1.5 times the S2 baseline’s capacity threshold . Since the results were interpreted through in-application comparisons, applying directly to the measured route, therefore, the generalizability of the results to other routes and apps is limited.

2-Results:

2.1 ,  Distribution of dependency-injection approaches

The AST classification identified FastAPI-native dependency injection (S2) as the dominant category, accounting for 1,369 repositories (62.8%). No detected dependency injection (S1) was the second-largest category, with 758 repositories (34.8%). Manual dependency injection (S3) was identified in 45 repositories (2.1%), while external dependency-injection libraries (S4) were detected in seven repositories (0.3%).

These results indicate that FastAPI's built-in dependency mechanism is substantially more prevalent than the other classified approaches in the sampled corpus. Approximately one-third of repositories were classified as having no detected DI mechanism, while explicit manual DI and external DI libraries were comparatively uncommon.

2.2 ,  Distribution of FastAPI dependency constructs

--- PAGE 5 --- Across the 2,179 repositories, ordinary Depends usage (C1) was the most prevalent construct, appearing in 1,371 repositories (62.9%), with 98,243 detected occurrences. The yield pattern (C4) was identified in 759 repositories (34.8%), with 1,003 occurrences. The Annotated[..., Depends(...)] construct (C3) appeared in 384 repositories (17.6%), accounting for 12,478 occurrences. Security-related constructs (C2) were the least widespread, appearing in 104 repositories (4.8%), with 620 occurrences.

These findings show that ordinary Depends declarations dominate both repository coverage and detected occurrence counts. Although Annotated[..., Depends(...)] was present in substantially fewer repositories, its 12,478 occurrences indicate considerable use within the projects that employ it. In contrast, yield dependencies were relatively widespread, but their occurrence count was much lower, suggesting that detected use was often limited in number within individual repositories.

2.3 ,  Manual Review and AST Parser Validation

To evaluate the consistency of manual classification, we measured inter-rater reliability between two authors on the 327 repositories for which both independently assigned labels. Across the four dependency-injection categories (S1, S4), the reviewers achieved 97.84% raw agreement (Cohen’s κ = 0.9475; Gwet’s AC1 = 0.9750). The reviewers disagreed on five repositories, which was a small portion.

Against the current 327-repository reference set, AST parser achieved 91.13% raw agreement, with Cohen’s κ of 0.8064 and Gwet’s AC1 of 0.8954. The confusion matrix showed that most classification errors occurred between S1 (no detected dependency injection) and S3 (manual dependency injection). Of the 77 repositories assigned S1 in the reference set, the parser classified 54 as S1 and 23 as S3. Of the 19 reference-labelled S3 repositories, the parser classified 14 as S3 and five as S1. In comparison, the parser classified 229 of the 230 reference-labelled S2 repositories correctly. The validation sample contained only one S4 repository, which the parser classified correctly; this single observation is insufficient to establish generalizable performance for S4, which is a limitation.

2.4 FastApi DI Construct Evaluation

In the asynchronous model, C1 (Depends), C2 (Security), and C3 (Annotated[..., Depends(...)]) showed broadly similar p99 latency at

--- PAGE 6 --- 700, 1,000 requests/s. C4 (generator-based yield) followed a similar pattern. At 1,000 requests/s, median p99 latency was 36.17 ms for C1, 26.83 ms for C2, 25.33 ms for C3, and 39.19 ms for C4.

The synchronous results differed. C2 had lower median p99 latency than both C1 and C3 at every tested load from 700 to 1,100 requests/s. At 900 requests/s, median p99 latency was 12.22 ms for C2, compared with 21.14 ms for C1 and 21.97 ms for C3. Exact permutation tests found complete separation between repetitions for C1 versus C2 and C2 versus C3 at these loads ((p = 0.048) for both comparisons). C1 and C3 did not differ significantly ((p = 1.00) at 700, 900 requests/s).

At higher loads, latency increased substantially. In the synchronous model, C1 and C3 showed pronounced p99 increases at 1,100, 1,200 requests/s, while C2 remained below 100 ms at 1,200 requests/s. In the asynchronous model, all four constructs reached median p99 latencies of approximately 1.7, 2.3 seconds at 1,200 requests/s. The minimum load-fidelity threshold of 0.98 was first breached at 1,100 requests/s for asynchronous C2 and C3, and at 1,200 requests/s for C1 and C4.

Overall, C1 and C3 exhibited similar latency, while C2 showed lower latency than both in the synchronous configuration. The asynchronous configurations showed no comparably clear separation below saturation. Results at the highest loads coincided with reduced load fidelity and should therefore be interpreted as saturation behavior rather than direct measures of construct overhead.

2.5 S1, S4 Strategy Benchmark

The corrected benchmark completed all 480 study cells, with no failed cells and no window errors. Load fidelity remained high across all cells (median 0.9999; range 0.9847, 1.0026), and every cell met the 0.98 fidelity threshold.

In the synchronous configuration, S4 with dependency-injector had the lowest median p99 latency at each tested load, closely followed by S1 (direct resolution). At 900 requests/s, median p99 was 8.66 ms for S4 with dependency-injector, 9.34 ms for S1, 24.40 ms for S2 (Depends), 29.13 ms for S3 (middleware), and 30.62 ms for S4 (Dishka).

The asynchronous results showed the same ordering at 900 requests/s: S4 with dependency-injector recorded 10.89 ms, S1 recorded 11.88 ms, S2 recorded 12.66 ms, S3 recorded 29.10 ms, and S4 with Dishka recorded 40.80 ms. Across the tested range of 600, 900 requests/s, S3 and S4 with Dishka had higher p99 latency than

--- PAGE 7 --- the other three strategies in both configurations. S2 latency increased more sharply with load in the synchronous configuration than in the asynchronous configuration.

2.6 Real-World Repository Replacement Benchmark

The benchmark covered four repositories and 454 cells, with no failed cells or window errors. Each repository's original implementation used FastAPI Depends (S2). The benchmark compared it with direct resolution (S1), middleware-managed resolution (S3), and a build-once dependency-injector container (S4), where applicable. All measured variants passed the response-parity check.

In ciiceronee, median p99 latency at 3,200 requests/s was 4 ms for S1, 27 ms for S2, 69 ms for S3, and 31 ms for S4. At 3,840 requests/s, the corresponding values were 9, 239, 324, and 240 ms.

In vstorm-co, median p99 latency at 1,600 requests/s was 3 ms for S1, 3 ms for S2, 7 ms for S3, and 4 ms for S4. At 1,920 requests/s, the values were 4, 34, 11, and 93 ms, respectively.

In johnsonhk88, median p99 latency at 120 requests/s was 75 ms for S1, 67 ms for S2, 154 ms for S3, and 69 ms for S4. At 240 requests/s, the corresponding values were 188, 194, 222, and 175 ms.

In azure-samples, S4 was not evaluated. At 3,200 requests/s, median p99 latency was 4 ms for S1, 3 ms for S2, and 123 ms for S3. At 3,840 requests/s, the values were 6, 7, and 190 ms, respectively.

Across the 454 cells, load fidelity ranged from 0.619 to 1.000. Reduced fidelity occurred in some high-load cells, including S2, S3, and S4 in ciiceronee at 3,840 requests/s, S2 and S4 in vstorm-co at 1,920 requests/s, and S3 in azure-samples at 3,840 requests/s. All johnsonhk88 cells had reported fidelity between 0.99 and 1.00.

3. Discussion:

3.1 DI Adoption and Construct Usage

The corpus classification indicates that FastAPI-native dependency injection is the predominant detected DI strategy in the sampled repositories, while no detected DI is the second-largest category. Manual DI and external DI libraries account for substantially smaller portions of the corpus. This distribution suggests that, within the studied sample, developers generally rely on FastAPI’s built-in dependency mechanism

--- PAGE 8 --- when using DI rather than introducing a separate container or implementing a manual injection mechanism.

The distinction between no detected DI and manual DI is important when interpreting this distribution. S1 represents repositories in which the parser did not identify a supported DI pattern; it does not establish that these applications have no dependency-management abstractions whatsoever. Likewise, the small S3 category should be interpreted in light of the parser’s ability to recognize application-specific provider patterns. The observed prevalence therefore describes the categories detected by the study’s operational definitions, rather than a definitive inventory of every way dependencies are managed in Python applications.

The construct-level findings add detail to this picture. Depends() appears across a substantial portion of the corpus, while Security() is less widespread. The use of Annotated[..., Depends()] and generator-based dependencies also shows that FastAPI dependency management involves more than a single call syntax. These constructs overlap and are not mutually exclusive categories: their repository percentages should not be interpreted as parts of a single distribution. Together, they characterize the range of built-in mechanisms encountered in the sampled applications, but do not by themselves establish why developers choose particular constructs.

3.2 Performance Across DI Strategies and Constructs

The ReviewGate experiment shows that performance differences depend on the implementation strategy, execution mode, and offered load. The results do not support treating dependency injection as a single, uniform source of runtime overhead. Instead, the measured cost varies across the tested implementations, with some strategies remaining close to direct resolution and others exhibiting higher tail latency.

In the S1, S4 comparison, the dependency-injector implementation produced lower p99 latency than the other tested DI implementations in the controlled application, remaining close to the direct-resolution baseline across the measured rates. The middleware-managed S3 implementation and the Dishka-based S4 implementation exhibited higher p99 latency over the tested range. FastAPI’s built-in DI also showed increasing latency as offered load rose, particularly in the synchronous configuration. These findings are specific to the implementations and workload evaluated; they do not establish a universal performance ordering for the underlying DI approaches or libraries.

The C1, C4 experiment similarly indicates that differences between built-in dependency constructs are not constant across execution modes and load levels. Some comparisons showed differences in median p99 latency at particular rates, while latency

--- PAGE 9 --- increased sharply as the system approached its load-fidelity limits. Such results must be interpreted alongside achieved load and fidelity: a latency value measured under degraded load fidelity does not provide a straightforward comparison with a value obtained while the system sustains the offered rate. The high-load observations therefore characterize behavior near saturation, rather than isolating the intrinsic overhead of an individual construct.

Taken together, the controlled experiments suggest that the runtime consequences of DI depend on how dependency resolution is integrated into request handling, not merely on whether a framework or container is present. However, the experiments do not isolate every implementation-level operation, and their measurements should not be read as proof that one strategy will outperform another across different applications, dependency graphs, or workloads.

3.3 Controlled Versus Real-World Evaluation

The real-world replacement experiments extend the evaluation beyond a single controlled application, but they also demonstrate why performance comparisons need application-level context. The relative latency of the four tested strategies varied across repositories and offered-load levels. In some cases, latency differences were small at lower rates but became more pronounced at higher rates; in others, the measured values remained comparatively close. This variation does not support assuming that the ranking observed in ReviewGate will transfer unchanged to an existing application.

The real-world results also illustrate the importance of load fidelity when interpreting tail latency. At higher offered rates, some variants did not sustain the requested load as reliably as others. A lower or similar latency value under these conditions cannot be interpreted independently of the achieved rate, dropped iterations, and error measurements. Consequently, the real-world evaluation should be read as a comparison of the tested replacements under the study’s workload protocol, rather than as a universal ranking of DI strategies.

The evaluation has additional limits. Only four repositories were examined, with one representative endpoint selected per application. The applications were selected according to the study’s eligibility and benchmarking criteria, not through a random sample of all FastAPI projects. Moreover, an S4 replacement was not measured for one repository because its selected endpoint did not cross the external container’s resolution boundary. These constraints limit the breadth of cross-application conclusions. The real-world experiments provide evidence about the behavior of specific replacements in several existing codebases, but do not establish that the same effects will occur across the broader FastAPI ecosystem.

--- PAGE 10 --- 3.4 Implications

For practitioners, the results suggest that DI strategy should not be selected on performance assumptions alone. The corpus findings show that FastAPI-native DI is the dominant detected approach in the sample, while the controlled and real-world experiments show that measured performance depends on the particular implementation and workload. Developers evaluating a change should therefore consider application structure and maintainability alongside latency, and benchmark the relevant request paths under a workload that reflects their own operating conditions.

For researchers, this study demonstrates the value of separating corpus-level characterization from controlled and real-world performance evaluation. Repository mining describes the detected adoption patterns; the controlled application enables comparisons under a common workload; and the real-world replacements examine how those comparisons behave in selected existing applications. These forms of evidence answer different questions and should not be treated as interchangeable. In particular, prevalence does not demonstrate performance superiority, and a benchmark result does not explain why a strategy is adopted.

The comparatively low prevalence of FastAPI's Security() construct, relative to Depends() and Annotated[..., Depends()], raises a question about developer awareness and understanding of the framework's security-related dependency mechanisms. The repository data alone cannot determine whether this pattern reflects limited familiarity, uncertainty about the distinction between these constructs, or application-specific design choices. Nevertheless, the finding suggests an opportunity for documentation maintainers to make the intended use cases and practical differences between Security() and Depends() more explicit, supported by concise examples demonstrating when each is appropriate. Future research involving developer surveys or interviews could investigate the reasons behind this adoption pattern.

The findings also point to the importance of making classification boundaries explicit in empirical studies of Python DI. Distinguishing built-in framework mechanisms, manual dependency management, external containers, and no detected DI makes the comparison more interpretable, but the results remain dependent on the operational definitions and detection rules used. Future work could broaden the repository sample, strengthen validation of manual-DI detection, and evaluate more endpoints and applications to determine how consistently the observed performance differences generalize.

--- PAGE 11 --- 4. Threats to Validity

4.1 Internal Validity

The observed performance differences may be affected by implementation choices within each DI variant. Although the benchmark variants were designed to preserve application behavior, changes to dependency resolution, resource lifetimes, caching, and authentication may introduce differences beyond the DI mechanism itself. Response-parity checks and consistent resource allocation reduce this risk but cannot guarantee behavioral equivalence across all execution paths.

Performance measurements are also susceptible to environmental variation, including operating-system scheduling, cache state, connection reuse, and background activity. The controlled benchmark used a common execution environment and consistent resource allocations to reduce these sources of variation. The real-world benchmarks used fresh processes for individual grid cells and randomized execution order to reduce potential bias from process age and run ordering. These controls cannot eliminate all measurement variability.

Although this study evaluates the runtime performance of DI strategies, it does not establish their relative maintainability or testability. Future work should investigate these quality attributes using validated static-analysis measures and, where feasible, complementary developer-oriented or testing-based evaluations. Such an investigation should account for repository characteristics and classification uncertainty when comparing DI strategies.

4.2 Construct Validity

The AST parser identifies DI patterns through predefined syntactic rules and heuristics. Consequently, it may produce false positives or false negatives when repositories use patterns that are not covered by these rules. In particular, S1 represents repositories in which no supported DI pattern was detected; it does not establish that dependency injection is entirely absent. Similarly, S3 relies on heuristics for identifying application-side dependency wiring, and alternative implementations may remain undetected and be classified as S1.

The S4 classification is limited by the predefined list of 29 external DI libraries. Relevant libraries outside this list may not be detected, resulting in missed S4 classifications. Independent manual review provides evidence of classification consistency, but reviewer agreement alone does not establish that the taxonomy captures every relevant implementation or that the parser correctly classifies the entire corpus.

--- PAGE 12 --- 4.3 Reliability of Corpus Classification

The parser's performance is evaluated against manually constructed reference labels, whose reliability depends on the annotation process and the completeness of the reviewed sample. Disagreements between reviewers and uncertain or imputed labels can affect the estimated agreement between parser output and reference classifications. Accordingly, parser-validation results should be interpreted in light of the size and composition of the validation sample, the reliability of its reference labels, and the final status of any provisional annotations.

The validation sample also contained very few S4 repositories. Consequently, the observed agreement for S4 provides limited evidence about the parser's ability to identify external DI libraries across the broader corpus. More generally, validation performance on a subset of repositories does not guarantee equivalent performance on repositories with different structures or DI implementations.

4.4 External Validity of Corpus Findings

The corpus was constructed using repository eligibility criteria and GitHub-based discovery. As a result, the included repositories may not represent all FastAPI applications, particularly projects that are small, private, inactive, difficult to discover through the selected approach, or excluded by the eligibility criteria. The findings therefore characterize the sampled corpus rather than the entire population of FastAPI applications.

The study also excludes legitimate single-file applications. A sample review was conducted to assess their prevalence within the filtered single-file dataset, but this does not establish their prevalence across the wider FastAPI ecosystem. Findings about DI prevalence and construct usage may therefore differ for application populations that include excluded project types.

4.5 External Validity of Performance Findings

The controlled benchmark application uses limited application logic and cannot represent the full range of workloads, dependencies, and resource constraints found in production systems. The real-world experiments complement this benchmark by evaluating modified DI implementations in four repositories. However, repository selection was partly influenced by benchmarking feasibility and eligibility criteria, including popularity and licensing requirements. The selected applications may therefore not represent the broader range of FastAPI systems.

--- PAGE 13 --- The real-world experiments benchmarked only one endpoint per application, which may not represent the application's other routes or its overall workload. In addition, S4 was not evaluated in azure-samples because the tested health endpoint did not cross the DI container boundary. Thus, the real-world experiments do not provide a complete comparison of all four strategies across all four repositories.

Finally, the performance measurements reflect the selected hardware, execution configurations, offered loads, and application workloads. Results may differ under other deployment environments, database systems, network conditions, or traffic patterns. The findings should therefore be interpreted as comparisons under the evaluated conditions rather than universal estimates of DI overhead. 5. Future Work:

Firstly, to test the generalizability of our results, work can be done to group repositories by application domain to analyze differences in DI adoption. Secondly, a more subjective study can also be done to understand developer reasoning behind preferring one DI pattern over another. Lastly, understanding how dependency chain-graph and other factors affect the performance of DI with increasing application complexity is another ground for future work. 6. Conclusion

This study characterized dependency injection practices across 2,179 FastAPI repositories and evaluated the runtime performance of different DI strategies through controlled and real-world benchmarks. FastAPI-native DI was the predominant detected approach, while manual DI and external DI libraries were comparatively uncommon. The low prevalence of Security() relative to other observed constructs also motivates further investigation into developer awareness and the clarity of security-related documentation. Performance results varied across implementations, execution modes, and applications, without establishing a universally superior strategy. These findings highlight the importance of evaluating DI choices under representative workloads rather than assuming their runtime costs. Future work should investigate maintainability, testability, and developer decision-making to provide a more comprehensive understanding of the trade-offs among DI strategies.

