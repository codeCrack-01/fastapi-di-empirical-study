Declared and Resolved: Dependency Injection in FastAPI Applications
 Zain Ahmed Khan · Yahya Ahmed · Abdul Ali Bangash · Hassan Tayyab 

Abstract
Web frameworks, such as FastAPI, which are libraries that turn incoming network requests into calls to functions written by application developers, have become the standard way to build web-based services, such as public APIs, internal microservices, and the server side of these applications. A framework has to supply each of those functions with whatever it needs in order to run, such as the identity of the user who sent the request, the service's configuration, or a connection to a database. Many frameworks do this through dependency injection, a design pattern in which a function declares what it needs and something outside the function supplies it, instead of the function creating it for itself. FastAPI places that declaration in the function's own parameter list, so that a reader can see what a function needs without looking anywhere else. Static analysis tools, which are programs that inspect source code without running it, rely on that visibility: several published rules decide whether a function verifies the caller's identity by matching the text of such a declaration, and report a high-severity warning when they find none. The tool and the reviewer are both reading a declaration, and neither is reading what the framework runs. We have studied how developers write these declarations in 2,179 open-source FastAPI projects, and we have compared what reading the source recovers against the dependencies the framework itself assembles while the application runs, in 24 applications selected under a protocol we fixed before installing any of them. Developers have almost entirely adopted the framework's own mechanism, with 62.9% (1,371 out of 2,179) of projects using it and 0.3% (7 out of 2,179) using a separate dependency injection library. A smaller share writes declarations that do not name the function that will run: 9.2% (200 out of 2,179) of projects produce at least one provider by calling a function, and 7.8% (169 out of 2,179) read at least one provider from an object placed on the application while it starts. Our benchmark records 1,411 route-provider pairs across 24 applications, which is to our knowledge the first ground-truth dependency dataset for a Python web framework. Reading the source recovers 66.48% (938 out of 1,411) of them exactly, and 72.43% by provider name. Of the 473 dependencies still unresolved, 89.4% supply a check on the caller's identity or permissions, and 81.1% still do when the single largest application is excluded. None requires executing the program: all 298 produced by a factory call take arguments fixed in the source. What we measure is therefore the distance between what static analysis can do and what available tools attempt. Tools that judge these projects by reading declarations are therefore least reliable where their findings carry the most weight.
1 Introduction
Web frameworks, such as FastAPI, Django and Spring, which are libraries that turn incoming network requests into calls to functions written by application developers, have become the standard way to build web services, such as public APIs, internal microservices, and the server side of mobile applications. A request here is a message that arrives over the network, names an address, and expects an answer. The framework's first job is to decide which function answers it.
Before that function can run, the framework has to supply it with whatever it needs. A function that changes an account setting needs to know which user sent the request, and whether that user is allowed to make the change. A function that lists a customer's orders needs a connection to a database. None of this is written inside the function.
A common solution is dependency injection, a design pattern in which a function declares what it needs and something outside the function supplies it, instead of the function creating it for itself. The pattern comes from object-oriented languages, where a class usually receives its dependencies through its constructor and a separate component, often called a container, decides what to pass in. Fowler's 2004 account of the pattern states its central principle, that the configuration of a service should stay separate from its use.
FastAPI applies the pattern without a container and without classes. A function declares each dependency in its own parameter list and marks it with the function that will supply it. FastAPI calls that supplying function a provider.
@app.get("/orders")
def list_orders(user = Depends(get_current_user)):
    ...
The address /orders together with the function that answers it is called an endpoint. Reading these two lines appears to answer a question that matters: this endpoint runs get_current_user before it does anything else, so whoever calls /orders has had their identity checked first. A developer reviewing a colleague's change can see that in one line, without searching the rest of the project.
That visibility is the mechanism's main appeal, and programs have come to depend on it too. Static analysis tools, which are programs that inspect source code without running it, use the presence or absence of such a declaration to decide whether an endpoint is protected. The omission they look for has a name. The Common Weakness Enumeration, a public catalogue of software weakness types, lists a sensitive operation that can be reached without an identity check as CWE-306.
The declaration is not the whole chain. A provider can itself declare dependencies, which FastAPI follows when the application starts. A provider can also be produced rather than named. Writing Depends(require_role("admin")) calls require_role while the application starts, and the provider FastAPI ends up running is whatever that call returns. The chain the framework assembles exists only in the running process, and nothing in the source records it.
Who relies on the reading. Several such tools ship today. A rule in the zift scanner matches Depends(...) used as a parameter default and treats it as an authentication gate, flagging its own confidence as medium because the same construct also serves non-authentication purposes. A rule named fastapi-missing-authentication reports a high-severity finding under CWE-306 when an endpoint performs sensitive operations without such a declaration. The route-detect project, built on Semgrep, searches web application routes for authentication and authorization bugs and cites the same weakness class. OWASP's FastAPI security cheat sheet directs developers to this mechanism to enforce access control consistently. Human reviewers do the same thing by eye.
What goes wrong. Because protection is declared per route, an endpoint is guarded only if it, its router, or the application declares a guard, and a missing declaration produces an open endpoint rather than an error. One security vendor describes the common failure not as an absent dependency but as a dependency that is present while developers assume it does more than it does. FastAPI's own issue tracker records cases of the first kind: dependencies declared on a router that never execute for routes added through a lower-level call, and repeated reports that test substitutions silently fail to apply. Each report is one developer discovering that the declaration and the resolution disagree.
What has not been established is how often the reading is wrong, which code shapes make it wrong, and whether the tools that depend on it are sound. The concern itself is not new. That same 2004 account claims that the pattern makes dependencies easier to see than the alternatives, and warns, in the same article, that resolving dependencies through a framework is hard to understand and leads to problems when debugging. Both claims have stood for twenty years without measurement, in any language.
This study. We have measured both sides of the gap. We ask:
1.  RQ1. Which forms do developers use to declare dependencies in FastAPI applications, and how often do they use forms that a reader cannot resolve from the declaration alone?
2.  RQ2. How much of the dependency graph that FastAPI builds at run time can existing static detectors recover, and what causes them to miss the rest?
RQ1 measures what developers write, across 2,179 open-source repositories. RQ2 measures what the framework builds, on 24 applications that we have installed and started, taking the providers FastAPI itself assembles as the standard to compare against. The two questions need different instruments because neither source of truth can answer the other's question, as Section 4 explains.
Contributions.
1.  A ground-truth dataset of the dependency graphs FastAPI resolves at run time for 24 sampled open-source applications, selected under a protocol fixed before any application was installed.
2.  The first measurement of how much of those graphs existing static detectors recover, and of what the shortfall consists of.
3.  A catalog of the code shapes that cause source reading and run-time resolution to diverge, with the share of lost graph each accounts for.
4.  Prevalence of each declaration form across 2,179 repositories, including the forms that resist static reading.
5.  A replication package containing the protocol, the selected applications, the recorded run-time graphs, and the per-pair comparisons.
2 Background
Section 1 has shown the simplest form of a FastAPI dependency: an endpoint names a provider, and the framework calls it. This section covers the rest of the mechanism, so that a reader can follow the forms counted in Section 5 and the failures reported in Section 6.
A provider can manage a resource. A provider may hand over its value with yield, in which case FastAPI runs the code after the yield once the response has been sent. The provider therefore both opens the resource and closes it, and the endpoint stays unaware of either step.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/orders")
def list_orders(db = Depends(get_db)):
    return db.query(Order).all()
Here the endpoint receives an open database session and never sees it being opened or closed. This is the most common use of the mechanism after supplying a value, as Section 5 reports.
Four ways to write it. Developers declare a dependency as a parameter default, as above; as Security(provider), which additionally carries authentication scheme metadata into the generated OpenAPI schema; or inside a type annotation, as Annotated[User, Depends(get_current_user)]. A provider may also use yield, as get_db does, in which case FastAPI runs the code after the yield once the response has been sent. These forms differ in what they communicate to a reader and to tooling, and the framework resolves all of them to the same thing.
Dependencies apply at three levels. Besides the endpoint's own parameters, a dependency may be declared on the route decorator, on an APIRouter that groups routes, or on the application object, in which case it applies to every route beneath it. A reader judging one endpoint therefore has to look in up to three places, only one of which sits next to the endpoint.
Resolution happens when the application starts. FastAPI inspects each endpoint's signature, follows each provider's own parameters recursively, and stores the resulting chain on the route object. Nothing in the source records that chain.
Substitution for tests. FastAPI exposes app.dependency_overrides, a dictionary keyed by the original provider, which lets a test replace a provider without changing the endpoint. This is the mechanism's main testability claim, and the one developers most often report trouble with.
3 Related Work
Dependency injection as a design pattern. Fowler's 2004 account names the pattern and states its central principle, that the configuration of services should stay separate from their use. It also claims a readability advantage over the alternatives, because a reader can see a component's dependencies in its constructor rather than searching the source for lookup calls, and it warns in the same article that inversion of control is hard to understand and leads to problems when debugging. Whether the pattern suits code built from functions rather than classes remains unsettled among its own authors. Seemann, who wrote a book on dependency injection in .NET in 2011, has since argued that partial application is equivalent to dependency injection without being a functional solution, while stating that he does not reject the pattern as a set of object-oriented patterns. Somerfield has described abandoning framework-based injection for a function-first composition strategy built on partial application. These are design arguments supported by examples rather than measurements. We have measured one framework's realisation of the pattern, in a language where the debate is live, and we report what its readability claim is worth in practice.
Empirical studies of dependency injection in use. Laigner et al. have proposed and evaluated a catalog of twelve Java dependency injection anti-patterns, built a tool to detect them statically, and measured their occurrence in open-source and industrial projects, confirming their relevance with practitioners (Journal of Systems and Software, 184:111125, 2022). That work asks whether developers use the pattern badly, in a language where a container resolves dependencies between classes. We ask a different question in a setting where the container is the web framework itself and the unit of injection is a function: not whether the declarations are good, but whether they can be read at all.
Static analysis measured against what programs do. Samhi et al. have run thirteen static analysis tools and a dynamic analysis over 1,000 Android applications, treating any method the dynamic analysis executed but no static analysis found as an unsoundness (ISSTA 2024). The tools missed 61% of dynamically executed methods on average, and the authors single out applications built around external frameworks as the hardest case, because static analysis cannot readily account for methods a framework invokes implicitly. We ask that question of one framework mechanism in Python, and we take ground truth from the structure the framework itself resolves rather than from traces of executed code, so our measurement does not depend on exercising the application.
Evaluating Python security tools. Closest to our study, Liu et al. selected eight tools from 117 against stated criteria and measured them against 108 manually verified CVEs across 62 open-source Python projects (ICSE 2026). No single tool detected more than 40% of the vulnerabilities, and the eight together reached 66.7%. We follow the same broad evaluation design and differ in the ground truth and in the question. Their ground truth is curated: it holds the vulnerabilities somebody found, reported and verified, so a weakness nobody has reported cannot appear in it. Ours is generated by the program under study and holds every dependency the framework resolves, noticed or not. They ask whether a tool detects a known vulnerability. We ask whether the dependency structure is recoverable at all, which is the layer any such detector stands on.
Call graphs and framework-mediated calls. PyCG constructs call graphs for Python by computing assignment relations between program identifiers, reporting roughly 99.2% precision and 69.9% recall, with a benchmark suite covering decorators, closures and other dynamic features (ICSE 2021). Jasmine extends Soot to model Spring's dependency injection and aspect-oriented programming, on the explicit grounds that Spring's use of dynamic features makes its behaviour hard to reason about statically, and is evaluated on micro-benchmarks and eighteen real Spring applications (ASE 2022). Our work shares Jasmine’s premise rather than its contribution: we measure what the divergence between declaration and resolution costs, instead of proposing a framework-aware analysis, and we supply the ground truth against which such an analysis could be evaluated.
Grey literature on this mechanism. Practitioner sources document the failure mode we measure, including vendor analyses of FastAPI dependency security, OWASP's framework-specific guidance, and reports in FastAPI's own issue tracker of declared dependencies that never execute and of test substitutions that silently fail. Section 1 cites these. They establish that the problem occurs; none of them reports how often, which is the gap this paper fills.
4 Methodology
Both questions draw on one corpus of FastAPI projects. We have read all 2,179 of them without executing any, and we have started 24 to record what FastAPI resolves.
[widget]
Figure 1. The corpus answers RQ1 directly. The 24 applications that answer RQ2 are drawn from that same corpus, under the filters and sampling rule shown on the left.
Corpus. We have collected candidates through GitHub's dependency graph API, which lists repositories declaring a dependency on a given package, and have taken the top 5,000 it returned. We have preferred this to a code search for FastAPI imports, because that search returns a rising proportion of tutorials and single-file exercises the deeper it goes, whereas the dependency graph lists projects that declare FastAPI in a manifest. We have then kept only those that import FastAPI in production code rather than only in tests or examples, that are neither forks nor archived, that have received a push within the last 60 months, and that contain at least two files importing FastAPI. These rules have excluded 2,821 candidates and have left 2,179 repositories. We have recorded the list on 18 September 2026, and every corpus count in this paper comes from that snapshot.
Why we read some projects and ran others. RQ1 asks what developers have written. RQ2 asks what the framework has built. A reader can recover the first from the source text alone, because the declaration form is visible there. A reader cannot recover the second, because FastAPI resolves the chain when the application starts and keeps the result only in memory. The relationship does not reverse either. The framework discards the declaration form once it has resolved a dependency, so Depends(get_current_user) written as a parameter default and the same dependency written inside Annotated produce an identical run-time graph. Run-time observation therefore cannot answer RQ1, and source reading cannot answer RQ2.
Reading the code (RQ1). We have written a parser that reads each repository without executing it and records, for every file, which declaration forms appear and how often. It counts Depends and Security call sites, the Annotated form, providers that use yield, providers that read from application state, and arguments to Depends that are themselves calls or callable classes. The parser resolves names within a single file and does not follow imports. We report its output as counts of repositories and of sites, never as a judgment about a repository as a whole.
Asking the framework (RQ2). FastAPI resolves each route's dependencies at startup and stores the result on the route object. We have walked that structure recursively for every route in a running application, which yields the set of providers the framework will call for that route. This structure belongs to FastAPI rather than to us, so the truth we compare against does not depend on our own reasoning about the code. We include WebSocket endpoints alongside HTTP endpoints, because they declare dependencies in the same way, and the analyzer recognises their decorators too, so neither side is penalised for routes the other never saw. In the event they change nothing: the 24 applications declare 10 WebSocket endpoints between them and none resolves a provider, so every figure we report is identical with and without them.
Choosing the applications. We have fixed this protocol in writing on 7 December 2026, before installing any application, so that no result could influence the selection. We have removed from the corpus the 30 repositories we had used while developing the analyzer, which has left a pool of 2,149. From that pool we have kept the repositories that carry a dependency manifest at the repository root and contain at least one file with a literal Depends( call, which has left 703. This filter means RQ2 says nothing about applications that do not use Depends. We have divided the 703 into three bands by stars, holding 451 repositories with none, 198 with one to nine, and 54 with ten or more. We have shuffled each band with a fixed seed and have attempted installation in that order until eight applications per band have started successfully. Reaching 24 applications has taken 185 attempts, of which 149 have failed on dependency resolution, missing services, or startup errors. All 24 have produced a dependency graph, 13 of them only after we corrected faults in our own startup probe, which Section 8 records.
Comparing the two. We call one route together with one provider that FastAPI calls for it a pair, so an endpoint guarded by two checks contributes two pairs. A pair is recovered when reading the source produces it as well. We count recovery two ways. The exact count requires the same provider name, the same file and the same line, which tells us whether a tool could point a developer at the right code. The name-only count requires the provider name alone, which is enough for a tool that asks whether a check of some kind runs. We also report each count against two totals: every pair the framework reports, and only those pairs on routes that the reading has found at all. The first total says what a reader recovers in practice. The second separates a failure to resolve a provider from a failure to notice the route.
Which endpoint a declaration belongs to. We identify an endpoint by the function that serves it, taken from the route object, rather than by its URL path. Paths depend on how routers are mounted, and a tool that reads a handler correctly but reconstructs its path incorrectly would otherwise count as having missed the endpoint altogether. Two consequences follow. Where a decorator wraps the handler, as a rate limiter does in 103 of our endpoints, we score against the function the developer wrote rather than the wrapper the framework calls, because the wrapper exists only at run time. Where the handler is itself defined inside an installed package rather than in the application, as it is for 112 endpoints, we exclude the endpoint, because no tool reading the application's source can see it.
What counts as one provider. We identify a provider by the application, file and line of its definition, which gives 68 distinct definitions across the benchmark. Where a provider is a class or an object rather than a function, one definition can be instantiated more than once with different arguments, so we separate instances wherever their construction changes what they do; the 68 definitions yield 71 entries once instances are split. A single definition can also produce several providers at run time, as a factory does. These counts therefore measure distinct code rather than distinct behaviour, and we say which of the two we mean wherever it matters.
Correcting the analyzer. We have corrected the analyzer once after its first run over the benchmark, under a rule set down before the change: we correct only defects demonstrable on synthetic input, independently of which benchmark cases failed, and make no change motivated by the results. The single correction joins the prefixes that APIRouter(prefix=...) and include_router(..., prefix=...) contribute to an endpoint’s path, and the diff adds code without modifying any existing line. All figures in this paper come from the corrected version.
Checking the counts by hand. Two authors have independently inspected a sample of repositories and have recorded whether each declaration form appears, so that we can report an error rate for the parser's counts rather than asking readers to trust them. [PENDING: sample size and agreement, once the check is complete.]
5 RQ1: How Developers Declare Dependencies
Developers have overwhelmingly adopted the framework's own mechanism: 62.9% (1,371 out of 2,179) of repositories call Depends, while 0.3% (7 out of 2,179) use a third-party container. Table 1 lists every form we have counted. We then describe each form in turn, with an example, and we group them by whether a reader can tell from the declaration which function will run.
Form
Repositories
Share
Sites
Named provider in a parameter default
1,371
62.9%
98,243
Provider produced by a function call
200
9.2%
7,490
Provider that releases a resource
759
34.8%
1,003
Named provider in a type annotation
384
17.6%
12,478
Provider that reads application state
169
7.8%
489
Provider declared through the security helper
104
4.8%
620
Callable object as the provider
4
0.2%
7
Third-party container
7
0.3%
n/a
Table 1. Declaration forms across 2,179 repositories. Shares are of all repositories. A repository may use several forms, so the shares do not sum to 100%.
Three of these counts are lower bounds rather than counts, because they require resolving a provider’s definition rather than reading the declaration. Identifying a provider that releases a resource means finding its definition and looking for a yield. Identifying one that reads application state means inspecting its body. Identifying a callable object means resolving a name to a class. Our parser resolves names within a single file only, so it undercounts all three by an amount we cannot establish. The other rows are counted from syntax alone and are unaffected. Section 6 measures how often resolution of exactly this kind fails.
5.1 Forms a reader can follow
In these forms the declaration names the function that will run, so a reader who finds the name also finds the behaviour.
Named provider in a parameter default. The endpoint lists the dependency as a parameter whose default value marks it, and the mark holds the provider's name. Section 1 shows this form.
It is the form the FastAPI documentation teaches first and the one the security rules match, and at 62.9% (1,371 out of 2,179) it is also the most common.
Named provider in a type annotation. The same declaration moves inside the parameter's type, which lets developers name the dependency once and reuse it.
CurrentUser = Annotated[User, Depends(get_current_user)]

@app.get("/orders")
def list_orders(user: CurrentUser):
    ...
We find this form in 17.6% (384 out of 2,179) of repositories. It changes where the declaration sits, not what the framework resolves, which matters for tools that search only parameter defaults.
Provider that releases a resource. The provider hands over its value with yield, and FastAPI runs the code after the yield once the response has been sent (i.e., the provider both opens and closes the resource).
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
At 34.8% (759 out of 2,179) this is the second most common form, which tells us that developers use the mechanism to manage resource lifetimes and not only to pass values.
Provider declared through the security helper. FastAPI offers a second marker that additionally records the authentication scheme in the generated API schema. We find it in 4.8% (104 out of 2,179) of repositories, so most authentication dependencies in our corpus are declared through the ordinary marker and carry no scheme metadata.
5.2 Forms a reader cannot follow
In these forms the declaration does not name the function that will run. A reader who finds the name still has to work out, or execute, what it resolves to.
Callable object as the provider. The declaration names an object rather than a function, and the behaviour sits in the method the framework calls on that object.
limiter = RateLimit(per_minute=60)

@app.get("/search")
def search(_ = Depends(limiter)):
    ...
Reading the endpoint tells us a dependency named limiter runs. It does not tell us what limiter is, how it was configured, or which class method the framework will call. This form is rare, appearing in 0.2% (4 out of 2,179) of repositories across 7 sites. It matters out of proportion to its frequency only because Section 6 shows that recovery fails completely wherever it appears.
Provider that reads application state. The provider returns an object that startup code has placed on the application, so what it supplies depends on code that runs elsewhere.
def get_client(request: Request):
    return request.app.state.http_client
At 7.8% (169 out of 2,179) this form is uncommon, but where it appears the provider's name reveals nothing about what it supplies.
Provider produced by a call. The declaration calls a function at startup and uses whatever that call returns, so the provider has no name in the source at all. The name written is the factory's.
def require_role(role):
    def _check(user = Depends(verify_jwt)):
        ...
    return _check

@app.get("/admin")
def admin_panel(_ = Depends(require_role("admin"))):
    ...
Reading this endpoint, a reviewer sees require_role("admin") and concludes that an administrator check guards the route. The function FastAPI actually calls is _check, and _check has a dependency of its own, verify_jwt, which appears nowhere near the endpoint. We find this form in 9.2% (200 out of 2,179) of repositories, across 7,490 sites, so roughly one project in eleven contains at least one dependency whose provider does not exist until the application starts. Section 6 shows it causes the largest share of recovery failures.
Third-party container. Python has several mature dependency injection containers, among them Dishka, dependency-injector and injector. Seven repositories in our corpus use one, which is 0.3% (7 out of 2,179). Whatever the merits of those libraries, developers writing FastAPI applications have almost always used what the framework ships.
5.3 Projects combine forms
47.8% (1,042 out of 2,179) of repositories use two or more of the forms in Table 1. Combination is not in itself a sign of confusion, because the forms serve different purposes: a resource-releasing provider closes a connection, the security helper records a scheme, and a type annotation allows reuse. It does mean that a tool covering one form covers only part of a typical project. [PENDING: counts for each pairing, so that we can report which combinations are common.]
Across the three groups of 1,491, 567 and 121 repositories formed by star count, use of Depends varies little, at 60.9%, 67.6% and 66.1%. We report these shares without a causal reading, because stars also track project size and age. [PENDING: per-form shares by star group, and the same breakdown controlled for repository size.]
Summary of RQ1. FastAPI's own mechanism has displaced third-party containers almost entirely, with 1,371 repositories using it and 7 using a container. However, 9.2% (200 out of 2,179) of repositories produce at least one provider by calling a function, and 7.8% (169 out of 2,179) read one from an object placed on the application while it starts, so in those projects the declaration does not name the function that runs. Implication: A tool or a reviewer who treats the text at the declaration site as the dependency is relying on an assumption that fails in a measurable share of FastAPI projects. Section 6 measures what that costs against the graph the framework actually builds.
6 RQ2: Recovering the Dependency Graph from Source
Our benchmark covers 24 applications, in which FastAPI resolves 1,411 route-provider pairs across 1,961 endpoints served by 1,891 distinct handler functions. Those pairs resolve to 68 distinct provider definitions. Most endpoints declare nothing at all: 1,091 of the 1,891 handlers have no provider, so the 1,411 pairs concentrate on the remaining 800. Table 2 gives the per-application totals. The sections that follow report how much of that a reader recovers, what is lost, and why.
[PENDING: the figures below come from the analyzer we wrote. The same comparison for the existing detectors named in Section 1 is the headline result and is not yet complete.]
6.1 How much the source recovers
Reading the source recovers 938 of the 1,411 pairs exactly, which is 66.48%, and 1,022 by provider name alone, which is 72.43%. The remaining 473 pairs are not recovered exactly; 389 are still unresolved by name. The reading also produces 299 pairs the framework never runs: 297 on matched routes and 2 on analyzer-only routes. Precision over matched routes is 75.95% under exact matching (938 of 1,235) and 82.75% under name-only matching (1,022 of 1,235); including the analyzer-only pairs, it is 75.83% exact (938 of 1,237) and 82.62% name-only (1,022 of 1,237).
Name-only matching asks whether the right provider was named without requiring the right location. It recovers 84 pairs that exact matching does not, which are providers found under the right name in the wrong file or at the wrong line.
Failures are not evenly spread. Eleven of the 24 applications have no unresolved dependencies at all, and the 473 failures fall in the other thirteen. One application holds 209 of them and a second holds 127. We therefore report every share in this section both across all applications and with the largest contributor excluded.
Application
Pairs
On matched endpoints
Exact
Name-only
Secure-Sleuths
306
306
97
97
careeros-local
275
275
274
274
excerpta
171
171
147
147
mypaios
145
145
138
138
SquidC5
134
134
7
7
watchTower
120
120
120
120
Lakehouse_Plumber
68
68
68
68
tprint
56
56
5
56
montaj
29
29
29
29
kelan
20
20
20
20
factory-droid-openai
16
16
0
8
BuildersGate
13
13
0
0
halotrace
12
12
2
12
hermes-feishu-a2a
12
12
0
12
dharma_swarm
10
10
10
10
agenticdb-registry
7
7
7
7
Ciiceronee
5
5
5
5
APEX-AI-ENGINE
3
3
3
3
azure-ai-agent-poc
2
2
2
2
linkedin-insights-microservice
2
2
2
2
telegram-bot-summary
2
2
1
2
ai-crime-analytics-platform
1
1
1
1
kompagnon-algo
1
1
0
1
TAlib-altcoins-api
1
1
0
1
1,411
1,411
938
1,022
Table 2. Recovery per application. Eleven applications have no unresolved dependencies; the remaining thirteen contain all 473 unresolved pairs.
Our first analyzer failed to match 456 endpoints, carrying 677 of the 1,411 pairs. We diagnosed every one of them, and all 456 share a single cause. The analyzer recorded the path written on the route decorator without the prefixes that APIRouter(prefix=...) and include_router(..., prefix=...) contribute above it, so the path it produced did not match the path the framework serves. No endpoint failed for any other reason: none was attributed to the wrong application object, none was missed entirely, and no decorator wrapper changed the outcome.
6.2 What the unresolved dependencies supply
The 473 unresolved pairs are not spread evenly across the kinds of thing developers inject. Table 3 groups them by what the missing provider supplies.
What the provider supplies
Pairs
Share
Excluding largest application
Authentication or authorization check
423
89.4%
214 (81.1%)
Other
24
5.1%
24
Request parsing or validation
14
3.0%
14
Database session or connection
9
1.9%
9
Configuration or settings
3
0.6%
3
External service client
0
0%
0
Total
473
100%
264
Table 3. What the lost providers supply. Licence and quota gates count as authorization. The 24 in the other category are two rate-limiting providers in a single application.
89.4% (423 out of 473) of these losses supply a check on the caller's identity or permissions, and the pattern is not an artefact of one repository: excluding the largest contributor it is 81.1% (214 out of 264). The two applications holding most of the failures reach them by different routes, one through role checks and the other through scope checks, which is why removing either leaves the share intact. This is the result that matters for the tools in Section 1. They report a high-severity finding when an endpoint appears to lack such a check, and they decide that by reading the declarations this analysis shows to be least reliable.
The 473 pairs trace to 22 distinct provider definitions, because a provider used on many endpoints is lost once per endpoint. One application accounts for 209 of the pairs and a second for 127. Pair counts therefore measure how much of a graph is lost rather than how many distinct code shapes cause the loss, and we report both units throughout.
6.3 Why they are unresolved
Five mechanisms account for all but eight unresolved pairs, and one of them dominates.
Cause
Pairs
Share
Excluding largest application
A factory returns the provider
298
63.0%
151 (57.2%)
The provider lives in an installed package
72
15.2%
10
A project-internal provider is recorded as external
60
12.7%
60
The provider is defined inside the application-building function
20
4.2%
20
The provider is a callable object
15
3.2%
15
No cause established
8
1.7%
8
Total
473
100%
264
Table 4. Causes of the 473 unresolved pairs.
A factory returns the provider (298 pairs). This is the form Section 5.2 sets out. Reading resolves the factory and inspects its parameters, then stops, because the dependencies live inside the returned function rather than on the factory itself. It accounts for 63.0% of unresolved dependencies, and 57.2% (151 out of 264) with the largest application excluded, across seven factory definitions and 225 call sites. Every one of those calls takes statically determined arguments: 293 of the 298 pairs come from calls with literal arguments, such as require_role("admin"), require_scope(“metrics:read”, "admin") and rate_limit(30, 3600), and the other five from calls with no arguments at all. None draws on configuration, the environment, or program state. The provider does not exist until the application starts, but what it will be is fixed before then, and an analyzer that propagated constants into the factory and tracked the returned closure would recover all of them.
The provider lives in an installed package (72 pairs). FastAPI's own HTTPBearer and similar helpers are defined outside the application. Whether a source reader should resolve into installed dependencies is a design question rather than a defect, so we report these separately and exclude them from claims about application code.
A project-internal provider is recorded as external (60 pairs). The provider is defined in the application, in another module, and the reading leaves it unresolved. This is a limitation of our implementation rather than of source reading in general, and we say so rather than counting it as evidence about what static analysis can achieve.
The provider is defined inside the application-building function (20 pairs), or is a callable object (15). A provider in a local scope is reachable in principle. A callable object hides its behaviour in a method the declaration does not name.
Eight pairs have no established cause, across two provider definitions. In one, two files in the same repository define a provider of the same name at the same line number and the analyzer records the wrong one. The other seven we have not explained.
Taken together, none of the 473 unresolved pairs requires executing the program. Two causes, covering 80 pairs, are faults in our own instrument. The installed-package cases are a scope decision about whether a reader should resolve into third-party code. The factory and callable-object cases need interprocedural analysis through higher-order functions, which is demanding but entirely static. What this paper measures is therefore the distance between what static analysis can do and what available tools attempt, rather than a limit of static analysis itself.
6.4 How the declaration forms relate to the failures
Section 5 classifies how a dependency is written. Section 6.3 classifies where its provider is defined or produced. Those are different properties, and Table 5 shows how far one predicts the other.
Declaration form from Section 5
Repositories using it
Pairs it loses
Share of losses
Provider produced by a function call
200 (9.2%)
298
63.0%
Callable object as the provider
4 (0.2%)
15
3.2%
Provider that reads application state
169 (7.8%)
0
0%
Every other form in Table 1
—
0
0%
No declaration-level signature
—
160
33.8%
Table 5. Two declaration forms account for two thirds of what is lost. The remaining third has no signature in the declaration at all.
Two forms carry two thirds of the loss, and both are visible in the source. The form that produces a provider by calling a function appears in roughly one project in eleven and accounts for 63.0% of unresolved dependencies, and 57.2% with the largest application excluded. The callable object appears in four repositories and accounts for 3.2%. A reader or a tool can see both at the declaration site, which means a tool could at least decline to vouch for them.
The rest cannot be seen at the declaration site at all. Providers defined inside an installed package (72 pairs), in another module of the same project (60), inside the function that builds the application (20), and eight with no established cause together account for 160 pairs. None of these is a way of writing a declaration. Two endpoints with identical text fall on opposite sides of this line depending on where their provider happens to live. Counting what developers write therefore cannot predict a third of what reading them loses, because that third is not in the writing.
One form turns out not to be a problem. Two of the 24 applications declare a provider that reads an object placed on the application while it starts. One has all seven such pairs recovered exactly; the other has all fourteen recovered exactly. The form does not defeat resolution in this sample, despite appearing in 169 repositories.
The same declaration can mean two different things. One application in our benchmark constructs FastAPI's HTTPBearer twice: once with its default behaviour, and once with auto_error=False. The first rejects a request that arrives without credentials. The second returns nothing and lets the request proceed. Both are declared identically at the endpoint, as a dependency on an object, and the difference lives in a constructor argument written somewhere else in the project. Nothing at the declaration site separates the endpoint that is guarded from the one that is not.
Summary of RQ2. Reading the source recovers 66.48% (938 out of 1,411) of the dependencies FastAPI runs and 72.43% by provider name, and 75.95% of what it reports is correct. Of the 473 it cannot resolve, 89.4% supply a check on the caller's identity or permissions, and 81.1% still do once the largest application is excluded. Not one requires executing the program. Implication: The information a security tool needs is present in the source. Recovering it takes constant propagation through the closures that factories return, and the dependencies that stay hidden are overwhelmingly the ones deciding who may call an endpoint.
7 Implications
Tool builders. Two changes would recover most of what reading still misses, and neither needs a technique that does not already exist. Follow a factory call into the function it returns. All 298 such unresolved pairs in our benchmark are built from arguments fixed in the source, so constant propagation with closure tracking is sufficient and none requires executing the program. Resolve providers defined in another module of the project or inside the application-building function, which accounts for a further 80. Until a tool does the first of these, a declaration whose argument is a call should be reported as unresolved rather than treated as a satisfied check, because a tool that reports an endpoint as guarded on the strength of Depends(require_role("admin")) is reporting the factory's name and not the check that runs. [VERIFY: whether the tools we evaluate join router prefixes correctly. Our own analyzer did not, and if they share that defect it would cost them more than either change above would gain.]
Developers. A reviewer cannot confirm from an endpoint's signature alone that a guard runs, and the forms that hide the provider are common rather than exotic. Where a dependency is produced by a call or supplied by an object, naming the resolved provider in a comment or asserting it in a test costs little and removes the ambiguity. FastAPI's own substitution mechanism makes the second option practical.
Framework maintainers. FastAPI resolves the full chain at startup and stores it on each route, so the information a reader lacks already exists in the running process. Exposing it, for instance through a command that prints the resolved dependencies per route, would let tools and reviewers check a declaration against what the framework will do, without any static resolution at all.
Researchers. Studies that mine FastAPI code for dependency structure should report which declaration forms their instrument resolves, because Section 6 shows the unresolved share is large and is not randomly distributed across the kinds of dependency.
What this paper does not claim. We have measured what reading recovers, not what dependency injection costs. We have separately measured the run-time overhead of these approaches under controlled load, and we report that in a companion study rather than here.
8 Threats to Validity
The corpus covers open-source GitHub repositories only. We have no access to private or in-house FastAPI applications, which may differ in size, team practice and security posture. Our eligibility rules also exclude applications contained in a single file, so the corpus skews towards projects large enough to split across modules. Collecting through the dependency graph API carries a further limit: it lists only repositories where GitHub has detected the dependency from a manifest it can parse, so a project that installs FastAPI in a way GitHub does not index does not appear, whatever its size or quality.
Our analyzer needed one correction after its first run over the benchmark. Its first version did not join the prefixes that routers contribute to an endpoint’s path, which left 677 of the 1,411 pairs unreachable across six applications. We corrected it under a rule fixed before the change, as Section 4 records, and every figure here comes from the corrected version. We report this because a recall figure for a static analyzer is only as sound as its route resolution, and ours was not sound until we tested it against the framework’s own paths.
The parser counts text and does not resolve names across files. It records which declaration forms appear and how often. It does not determine what each name refers to beyond the file it appears in, so we report its output as counts rather than as a description of any repository's overall approach. Section 6 shows that cross-file resolution fails often, which is a direct reason not to report resolved figures from this instrument.
The counts in Table 1 are not yet validated by hand. We report an agreement figure for a sample in Section 4, and until that check is complete the counts rest on the parser alone.
One recorded field conflates several detectors. An earlier version of this study reported a count of 956 repositories from a field we believed counted providers declared as classes or as objects aliased from another module. Counting those two forms directly gives 4 repositories and 7 sites, and the aliased-object branch of the rule never fires anywhere in our corpus. Tracing the field to the statements that increment it shows that it sums the output of six separate detectors: constructor injection supplies 71.9% of its sites and the service-locator pattern a further 26.1%, although our own classification excludes service locators from dependency injection. The field therefore cannot stand as a count of any single thing, and we report none of it. Every form in Table 1 is counted directly from the recorded declaration sites. We also have no detector for dependencies constructed inside an endpoint body, so this paper says nothing about how often that occurs.
Stars are a weak proxy. We group repositories by stars because the measure is available for every repository, but stars correlate with age, visibility and size. The gradient we report in Section 5 may reflect project size rather than popularity.
Twenty-four applications is a small sample, and the pairs within it are unevenly spread. The benchmark holds 1,411 route-provider pairs across 24 applications. The largest contributor, Secure-Sleuths, holds 306 of them, which is 21.7%, and the three largest together hold 53%. We therefore report per-application results as the primary presentation. A reader should treat the pooled rates as describing this sample rather than FastAPI applications in general.
The missed pairs arise from few distinct providers. The 473 unresolved dependencies trace back to 22 distinct provider definitions, because one provider used across many routes contributes one miss per route. Counting pairs therefore measures how much of a graph is lost, not how many distinct code shapes cause the loss, and we report both units. Two applications contribute 336 of the 473 between them.
The sample is of installable applications, not of FastAPI applications. Reaching 24 applications has taken 185 attempts, with 149 failures. Applications that install and start cleanly may systematically differ from those that do not, for instance by pinning dependencies more carefully or by requiring fewer external services.
The pool required a literal Depends( call. Our results therefore say nothing about applications that supply dependencies without the framework's mechanism at all.
Thirteen applications needed corrections to our startup probe. In eleven, the probe selected the wrong application object and recorded only the framework's default documentation routes. In one, it installed only base dependencies while the web stack sat in an optional extra. In one, it supplied a configuration value the application rejects. All three are faults in our instrument rather than properties of the applications, and all 24 now contribute a complete graph. We report the corrections because a partially recorded graph would penalise the tools under evaluation for routes our own probe failed to see.
One benchmark application is a trimmed release. Fourteen route modules that Secure-Sleuths imports have no source file in its public repository, so its recorded graph covers what the open release ships rather than the product's full surface.
Three applications contain routers that never load. One defines a router and never includes it, one has a router commented out with no module behind it, and one gates a router behind a configuration flag that defaults to off. These are properties of the applications rather than of our probe, and the endpoints concerned are absent from both sides of the comparison.
The cause labels are ours. We have assigned each missed pair to a cause and each missing provider to the kind of thing it supplies, by reading the code. Another team might group them differently. We publish the per-pair assignments so that readers can check them, and we report the mechanism behind each label rather than the label alone.
Providers from installed packages are a scope decision, not a finding. Some missed providers are defined inside third-party packages rather than in the application. Whether a source reader should be expected to resolve into installed dependencies is a design question, and we report those pairs separately rather than folding them into the headline rate.
The saved analysis outputs are not under version control. The per-repository reports behind Section 5 come from the schema 0.5 extractor, which now sits on the main branch under a tag named in the replication package. Regenerating all 2,179 reports from a clean checkout of that tag reproduces every recorded field except the analysis timestamp, which the extractor stamps with the date of the run, and reproduces every corpus label with no difference.
9 Conclusion
FastAPI's dependency mechanism has displaced the alternatives almost completely: 1,371 of 2,179 repositories use it, and 7 use a third-party container. Its appeal is that an endpoint's needs are visible in its signature, and a growing body of security tooling reads those signatures to decide whether an endpoint is guarded. We have measured that reading against the graph the framework itself resolves, and it recovers 66.48% (938 out of 1,411) of the dependencies that run. Of the 473 dependencies it cannot resolve, 89.4% supply a check on the caller's identity or permissions, and 81.1% still do once the largest application is set aside. Not one requires executing the program: every provider a factory builds is built from arguments fixed in the source. What the code declares and what the framework runs are not the same thing, and the difference falls hardest on the checks that decide who may call an endpoint.
Open Items
Not part of the submission. Working record for the authors.
Data still needed
Item
Blocks
Status
Depends arguments that are calls rather than names, repositories and sites
Section 5, the bridge to Section 6
requested
Callable-class arguments, separately from aliased objects
Section 5
requested
Distinct provider functions behind the 302 missed pairs
Section 6 breadth claim, Section 8
requested
One real example of an aliased object used as a provider
Section 5 wording
requested
Startup probe corrected for the 11 applications
Section 6 extended set
in progress
Existing detectors scored against the run-time graph
Section 6 headline
not started
Hand check of the Table 1 counts
Section 4, Section 8
not started
Exclusive combination counts
Section 5
not started
Band breakdown controlled for repository size, with intervals
Section 5
not started
Verified this session
• Fowler's 2004 article states the principle of separating service configuration from service use, claims that dependency injection makes dependencies easier to see than a service locator does, and warns in the same article that inversion of control is hard to understand and leads to problems when debugging. The article does not claim a testability advantage; it argues the opposite.
• The article Dependency Composition on martinfowler.com is by Daniel Somerfield, 23 May 2023. Do not attribute it to Fowler.
• Mark Seemann wrote Dependency Injection in .NET in 2011 and later argued that partial application is equivalent to dependency injection but is not a functional solution. He states explicitly that he does not reject dependency injection as a set of object-oriented patterns. Do not write that he abandoned it.
Citations verified on 17 December. No markers remain in related work; only the grey-literature links still need a final availability check before Overleaf.
• Samhi, Just, Bissyandé, Ernst and Klein. Call Graph Soundness in Android Static Analysis. ISSTA 2024, Vienna, pp. 945-957. Thirteen tools and a dynamic analysis over 1,000 apps; 61% of dynamically executed methods missed on average; applications built around external frameworks named as the hardest case.
• Laigner, Mendonça, Garcia and Kalinowski. Cataloging dependency injection anti-patterns in software systems. Journal of Systems and Software, 184:111125, 2022. Twelve Java anti-patterns, detected by their DIAnalyzer tool.
• Salis, Sotiropoulos, Louridas, Spinellis and Mitropoulos. PyCG: Practical Call Graph Generation in Python. ICSE 2021, Madrid. Roughly 99.2% precision and 69.9% recall; decorators and closures are covered in its micro-benchmark suite; unsoundness attributed mainly to starred assignments. Note for the tool comparison: the repository was archived in November 2023.
• Chen, Tu, Zhang, Wen and Wang. Jasmine: A Static Analysis Framework for Spring Core Technologies. ASE 2022, Rochester. Extends Soot to model Spring dependency injection and aspect-oriented programming; evaluated on micro-benchmarks and eighteen real Spring applications.
• Liu, Wang, Liu and Li. An Empirical Study on Static Application Security Testing (SAST) Tools for Python. ICSE 2026, ACM SIGSOFT Distinguished Paper Award. Eight tools selected from 117; 108 manually verified CVEs across 62 projects; no single tool above 40%, the eight together 66.7%.
• Grey literature in Sections 1 and 3: recheck every link for availability and wording before submission.
Removed from this paper
• The run-time cost study, including the controlled load tests and the hypotheses registered with them. It becomes a companion paper, referenced in one paragraph of Section 7.
• The single per-repository strategy label. Section 5 reports forms and counts instead.
• The cumulative ablation over declaration places. One sentence replaces it, stating that following providers through other providers accounts for most of what the analyzer recovers.
• Any claim that projects mix the framework's mechanism with hand-wiring. The detector behind it sums six kinds of evidence, including one our own classification excludes from dependency injection, as Section 8 records.
Superseded numbers. Earlier drafts carry 758 repositories with no mechanism detected, 1,372 repositories using Depends, and a count of 5,009 candidates. The current figures are 518, 1,371 and 5,000. The reports directory named for version 0.4 is internally labelled 0.2.1, so any number traced to it needs rechecking against its real source.
Answered on 14 December. The provider-produced-by-a-call form appears in 200 repositories across 7,490 sites, with 124, 64 and 12 repositories across the three star groups. The 302 missed pairs trace to 14 distinct provider definitions, 8 of them outside the dominant application. The callable-object form appears in 4 repositories across 7 sites. The aliased-object branch of the detector never fires anywhere in the corpus, so it is dead code.
Answered on 17 December. manual_di_site_total is the number of production manual_di_sites records from two passes combined, excluding ambient-state providers and test files. Its 14,687 sites break down as constructor injection 10,559 across 811 repositories, service locator 3,826 across 441, setter 253, interface 44, callable class 4, attribute 1, and aliased object 0. Service locators are 26.1% of it and verdict.py excludes them from dependency injection, so the raw figure was never reportable. The constructor-injection prevalence, 811 repositories or 37.2% of the corpus, is a real result but rests on a Fowler-form heuristic whose precision nobody has checked, and it concerns a mechanism RQ2 does not follow up. It stays out of this paper and is recorded here for a later one.
Corrected on 15 December. A full reinstall and re-probe of all 24 applications has raised the benchmark from 565 route-provider pairs across 13 applications to 1,411 across 24, over 1,951 endpoints. Three distinct harness faults were responsible: the probe selecting the wrong application object (11 applications), installing base dependencies only where the web stack sat in an optional extra (1), and injecting a configuration value the application rejects (1). An audit of all 24 confirms that FastAPI sits in an optional extra in only one of them and that only one rejects an injected value, so neither fault is widespread. Every recovery figure, cause count and provider count in Section 6 predates this correction.
Revised on 16 December, after three diagnostic passes. All 677 unreached pairs have one cause: our analyzer does not join router prefixes. Prefix joining would have matched all 456 affected endpoints, so the earlier 28.07% headline was depressed by our own defect and has been withdrawn; rates are now scoped to the 734 pairs the analyzer reaches. All 171 factory-produced providers take statically determined arguments, so the ladder's top rung, requiring execution, is empty and the paper's claim has changed from "static analysis cannot recover this" to "static analysis can, and available tools do not." Concentration is severe: excluding Secure-Sleuths, the authorization share of resolution failures falls from 85.5% to 62.0% and the factory share from 50.6% to 18.6%. Fourteen of the 24 applications have no resolution failures at all.
Analyzer v2.2, 16 December. The prefix-joining correction is in the analyzer itself rather than a post-hoc patch, committed at 2661aa7, with a purely additive diff that modifies no existing line. It reproduces the post-hoc figures exactly. Recovery across all 1,411 pairs is 66.48% exact and 72.43% name-only, with 75.95% precision. All 473 unresolved pairs have been classified fresh rather than carried over: 89.4% supply an authorization check and 63.0% come from a factory, and both hold with the largest application excluded, at 81.1% and 57.2%. The provider labelling sheet needs no new rows.
Now outstanding. The 71-provider authorization labelling with Yahya, which would replace the agent’s supply classification with validated ground truth. The thirty-repository hand check behind Table 1. Liu et al. to be read in full rather than from its abstract, since Section 3 now positions against it. And one inconsistency in the agent’s own report to resolve: it states that nine applications have unresolved pairs in one place and thirteen in another; thirteen is the figure that reconciles with 473.
Regeneration verified on 17 December. The schema 0.5 extractor is restored to main at 9d30f0d and tagged corpus-extractor-v0.5. A clean checkout regenerates all 2,179 reports with exactly one differing field, analysis_date, which extract.py stamps from the current date; every other field matches and there are no label differences. The funnel reproduces in full: 5,000 candidates, 2,821 excluded (E4 1,281, E2 800, E1 516, clone failures 224), 2,179 accepted, and labels S1 518, S2 1,368, S3 286, S4 7. Nothing has been pushed to the remote yet.
The 43.6% combination figure did not reproduce. Counting repositories that carry two or more Table 1 forms gives 1,042, which is 47.8%, not 951. The old figure predates the call-form row that 200 repositories carry, which is why it was low rather than high. Section 5.3 now reports 47.8% and the marker is gone.
One counting rule is still inconsistent in Table 1. The call-form row counts across all files, giving 200 repositories and 7,490 sites. Production-only counting gives 197 and 7,402, which would move that row’s share from 9.2% to 9.0% and the combination figure from 1,042 to 1,041. The corpus filter is about production code, and manual_di_site_total aggregates production reports only, so production-only is probably the rule the rest of the table follows. This needs confirming for every row, and then one rule applied throughout.
Recomputed on 15 December. The frozen analyzer has run against the corrected benchmark. Recovery is 28.07% (396 of 1,411) exactly and 34.02% by name only. The loss splits into 677 pairs on endpoints the analyzer never matched and 338 resolution failures on endpoints it did. Authorization accounts for 85.5% of the resolution failures, down from 94.7% on the old subset but still dominant. The analyzer recognises WebSocket decorators, and the 10 WebSocket endpoints in the benchmark resolve no providers, so that scope decision changes nothing. Two applications use application-state providers and the form is recovered where routes match, which closes that open question.
Next, in order. Screen and run the existing detectors against the run-time graph. Label the 71 providers with Yahya. Complete the thirty-repository hand check behind Table 1. Put the schema 0.5 extractor on main under a tag and confirm it regenerates every reported count.
