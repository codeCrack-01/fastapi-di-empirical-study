Declared and Resolved: Dependency Injection in FastAPI Applications
 Zain Ahmed Khan · Yahya Ahmed · Abdul Ali Bangash · Hassan Tayyab 

Abstract
Web frameworks, such as FastAPI, which are libraries that turn incoming network requests into calls to functions written by application developers, have become the standard way to build web-based services, such as public APIs, internal microservices, and the server side of these applications. A framework has to supply each of those functions with whatever it needs in order to run, such as the identity of the user who sent the request, the service's configuration, or a connection to a database. Many frameworks do this through dependency injection, a design pattern in which a function declares what it needs and something outside the function supplies it, instead of the function creating it for itself. FastAPI places that declaration in the function's own parameter list, so that a reader can see what a function needs without looking anywhere else. Static analysis tools, which are programs that inspect source code without running it, rely on that visibility: several published rules decide whether a function verifies the caller's identity by matching the text of such a declaration, and report a high-severity security finding when they find none. Whether the declaration can be trusted for that purpose has not been measured. We have studied how developers write these declarations in 2,179 open-source FastAPI projects, and we have compared what reading the source recovers against the dependencies the framework itself assembles while the application runs, in 13 projects selected under a protocol we fixed before installing any of them. Developers have almost entirely adopted the framework's own mechanism, with 62.9% (1,371 out of 2,179) of projects using it and 0.3% (7 out of 2,179) using a separate dependency injection library. A smaller share write declarations that do not name the function that will run: 9.2% (200 out of 2,179) of projects produce at least one provider by calling a function, and 7.8% (169 out of 2,179) read at least one provider from an object placed on the application while it starts. Our benchmark records 1,411 route-provider pairs across 24 applications, which is to our knowledge the first ground-truth dependency dataset for a Python web framework. Measured against it, reading the source recovers 28.07% (396 out of 1,411) of the dependencies that actually run. Just under half of the loss comes from endpoints the reading never matched at all, and the rest from providers it could not resolve once it had; of those, 85.5% (289 out of 338) supply a check on the caller's identity or permissions, and one pattern, in which a function call produces the provider, accounts for half of them. Tools that judge these projects by reading declarations are therefore least reliable where their findings carry the most weight.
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
RQ1 measures what developers write, across 2,179 open-source repositories. RQ2 measures what the framework builds, on 13 applications that we have installed and started, taking the providers FastAPI itself assembles as the standard to compare against. The two questions need different instruments because neither source of truth can answer the other's question, as Section 4 explains.
Contributions.
1.  A ground-truth dataset of the dependency graphs FastAPI resolves at run time for 13 sampled open-source applications, selected under a protocol fixed before any application was installed.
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
Empirical studies of dependency injection in use. Laigner et al. have catalogued dependency injection anti-patterns in Java projects and have built a tool to detect them, working with class-based injection resolved through a container. [VERIFY: volume and article number.] That work asks whether developers use the pattern badly. We ask a different question: whether the declarations developers write can be read at all, in a framework where the container is the web framework itself and the unit of injection is a function rather than a class.
Soundness of static analysis against run-time behaviour. Measuring a static tool against what a program actually does is an established method. Salis et al. have evaluated call-graph construction for Python and have reported high precision with substantially lower recall, on code without external dependencies. [VERIFY: whether decorators are handled, which bears on applicability to route declarations.] Jasmine models Spring's dependency injection inside a static call graph so that framework-mediated calls become visible to analysis. [VERIFY: venue and framing.] Samhi et al. have compared thirteen static analysers for Android against dynamically executed methods and have found that a large majority of executed methods are missed. [VERIFY: exact title.] We follow that method and narrow it: rather than assessing general call-graph soundness, we isolate one framework mechanism, and we take ground truth from the resolved structure the framework itself builds, so the comparison does not depend on exercising the application through tests or traffic.
Grey literature on this mechanism. Practitioner sources document the failure mode we measure, including vendor analyses of FastAPI dependency security, OWASP's framework-specific guidance, and reports in FastAPI's own issue tracker of declared dependencies that never execute and of test substitutions that silently fail. Section 1 cites these. They establish that the problem occurs; none of them reports how often, which is the gap this paper fills.
4 Methodology
We have answered our two questions with two different instruments. The questions ask about different artifacts, and neither instrument can answer the other's question.
[widget]
Figure 1. The corpus answers RQ1 directly. The 24 applications that answer RQ2 are drawn from that same corpus, under the filters and sampling rule shown on the left.
Corpus. We have collected candidates through GitHub's dependency graph API, which lists repositories declaring a dependency on a given package, and have taken the top 5,000 it returned. We have preferred this to a code search for FastAPI imports, because that search returns a rising proportion of tutorials and single-file exercises the deeper it goes, whereas the dependency graph lists projects that declare FastAPI in a manifest. We have then kept only those that import FastAPI in production code rather than only in tests or examples, that are neither forks nor archived, that have received a push within the last 60 months, and that contain at least two files importing FastAPI. These rules have excluded 2,821 candidates and have left 2,179 repositories. We have recorded the list on 18 September 2026, and every corpus count in this paper comes from that snapshot.
Why two instruments. RQ1 asks what developers have written. RQ2 asks what the framework has built. A reader can recover the first from the source text alone, because the declaration form is visible there. A reader cannot recover the second, because FastAPI resolves the chain when the application starts and keeps the result only in memory. The relationship does not reverse either. The framework discards the declaration form once it has resolved a dependency, so Depends(get_current_user) written as a parameter default and the same dependency written inside Annotated produce an identical run-time graph. Run-time observation therefore cannot answer RQ1, and source reading cannot answer RQ2. We have used each source of truth for the question it can settle.
Reading the code (RQ1). We have written a parser that reads each repository without executing it and records, for every file, which declaration forms appear and how often. It counts Depends and Security call sites, the Annotated form, providers that use yield, providers that read from application state, and arguments to Depends that are themselves calls or callable classes. The parser resolves names within a single file and does not follow imports. We report its output as counts of repositories and of sites, never as a judgment about a repository as a whole.
Asking the framework (RQ2). FastAPI resolves each route's dependencies at startup and stores the result on the route object. We have walked that structure recursively for every route in a running application, which yields the set of providers the framework will call for that route. This structure belongs to FastAPI rather than to us, so the truth we compare against does not depend on our own reasoning about the code. We include WebSocket endpoints alongside HTTP endpoints, because they declare dependencies in the same way, and the analyzer recognises their decorators too, so neither side is penalised for routes the other never saw. In the event they change nothing: the 24 applications declare 10 WebSocket endpoints between them and none resolves a provider, so every figure we report is identical with and without them.
Choosing the applications. We have fixed this protocol in writing on 7 December 2026, before installing any application, so that no result could influence the selection. We have removed from the corpus the 30 repositories we had used while developing the analyzer, which has left a pool of 2,149. From that pool we have kept the repositories that carry a dependency manifest at the repository root and contain at least one file with a literal Depends( call, which has left 703. This filter means RQ2 says nothing about applications that do not use Depends. We have divided the 703 into three bands by stars, holding 451 repositories with none, 198 with one to nine, and 54 with ten or more. We have shuffled each band with a fixed seed and have attempted installation in that order until eight applications per band have started successfully. Reaching 24 applications has taken 185 attempts, of which 149 have failed on dependency resolution, missing services, or startup errors. All 24 have produced a dependency graph, 13 of them only after we corrected faults in our own startup probe, which Section 8 records.
Comparing the two. We call one route together with one provider that FastAPI calls for it a pair, so an endpoint guarded by two checks contributes two pairs. A pair is recovered when reading the source produces it as well. We count recovery two ways. The exact count requires the same provider name, the same file and the same line, which tells us whether a tool could point a developer at the right code. The name-only count requires the provider name alone, which is enough for a tool that asks whether a check of some kind runs. We also report each count against two totals: every pair the framework reports, and only those pairs on routes that the reading has found at all. The first total says what a reader recovers in practice. The second separates a failure to resolve a provider from a failure to notice the route.
Which endpoint a declaration belongs to. We identify an endpoint by the function that serves it, taken from the route object, rather than by its URL path. Paths depend on how routers are mounted, and a tool that reads a handler correctly but reconstructs its path incorrectly would otherwise count as having missed the endpoint altogether. Two consequences follow. Where a decorator wraps the handler, as a rate limiter does in 103 of our endpoints, we score against the function the developer wrote rather than the wrapper the framework calls, because the wrapper exists only at run time. Where the handler is itself defined inside an installed package rather than in the application, as it is for 112 endpoints, we exclude the endpoint, because no tool reading the application's source can see it.
What counts as one provider. We identify a provider by the application, file and line of its definition, which gives 68 distinct definitions across the benchmark. Where a provider is a class or an object rather than a function, one definition can be instantiated more than once with different arguments, so we separate instances wherever their construction changes what they do; the 68 definitions yield 71 entries once instances are split. A single definition can also produce several providers at run time, as a factory does. These counts therefore measure distinct code rather than distinct behaviour, and we say which of the two we mean wherever it matters.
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
43.6% (951 out of 2,179) of repositories use two or more of the forms in Table 1. [VERIFY: we computed this count before correcting Table 1, and it may include the unidentified field discussed in Section 8.] Combination is not in itself a sign of confusion, because the forms serve different purposes: a resource-releasing provider closes a connection, the security helper records a scheme, and a type annotation allows reuse. It does mean that a tool covering one form covers only part of a typical project. [PENDING: counts for each pairing, so that we can report which combinations are common.]
Across the three groups of 1,491, 567 and 121 repositories formed by star count, use of Depends itself varies little, at 60.9%, 67.6% and 66.1%. Use of a class or aliased object rises with stars, at 38.4%, 53.3% and 66.9%. We report this gradient without a causal reading, because stars also track project size and age. [PENDING: the same breakdown controlled for repository size.]
Summary of RQ1. FastAPI's own mechanism has displaced third-party containers almost entirely, with 1,371 repositories using it and 7 using a container. However, 9.2% (200 out of 2,179) of repositories produce at least one provider by calling a function, and 7.8% (169 out of 2,179) read one from an object placed on the application while it starts, so in those projects the declaration does not name the function that runs. Implication: A tool or a reviewer who treats the text at the declaration site as the dependency is relying on an assumption that fails in a measurable share of FastAPI projects. Section 6 measures what that costs against the graph the framework actually builds.
6 RQ2: What Reading the Source Recovers
Our benchmark covers 24 applications, in which FastAPI resolves 1,411 route-provider pairs across 1,961 endpoints served by 1,891 distinct handler functions. Those pairs resolve to 68 distinct provider definitions. Most endpoints declare nothing at all: 1,091 of the 1,891 handlers have no provider, so the 1,411 pairs concentrate on the remaining 800. Table 2 gives the per-application totals. The sections that follow report how much of that a reader recovers, what is lost, and why.
[PENDING: the figures below come from the analyzer we wrote. The same comparison for the existing detectors named in Section 1 is the headline result and is not yet complete.]
6.1 What reading recovers
Of the 1,411 pairs FastAPI resolves, reading the source recovers 396 exactly, which is 28.07% (396 out of 1,411). The rest is lost in two different ways. For 338 pairs the analyzer identified the endpoint but could not resolve the provider. For 677 pairs, 48.0% of the benchmark, it never matched the endpoint at all, so nothing on that endpoint could be recovered. Section 6.2 separates these, because they are different problems with different fixes.
Against the 734 pairs on endpoints the analyzer did match, exact recovery is 53.95%. Name-only matching, which asks whether the right provider was named without requiring the right location, recovers 480 pairs: 34.02% of the benchmark and 65.40% of the matched subset. The 84-pair difference between exact and name-only matching consists of providers found under the right name in the wrong place.
The analyzer also produces pairs the framework never runs. It emits 1,177 in total, of which 396 are correct, so 33.6% of its output is right. Counting only endpoints it matched, 396 of 566 are correct, which is 70.0%. Taken as a whole, it reports roughly two incorrect pairs for every correct one.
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
0
0
0
excerpta
171
171
147
147
mypaios
145
6
6
6
SquidC5
134
0
0
0
watchTower
120
60
60
60
Lakehouse_Plumber
68
0
0
0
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
0
0
0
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
Total
1,411
734
396
480
Table 2. Recovery per application. Eleven applications are recovered completely and four contribute 478 pairs on endpoints the analyzer never matched, so in those four its provider resolution is never tested at all.
6.2 Two kinds of failure
The 677 pairs on unmatched endpoints come from six applications, and in four of them the analyzer matched no endpoint at all: careeros-local with 275 pairs, SquidC5 with 134, Lakehouse_Plumber with 68, and ai-crime-analytics-platform with 1. mypaios matched 6 of its 145 and watchTower 60 of its 120. The analyzer does find routes in all six. It records them under paths that disagree with the paths the framework serves, which happens when a router is mounted under a prefix the reading does not follow, or when the file declares several application objects and the reading takes the wrong one.
This is a different problem from resolving a provider, and it needs a different fix. Resolving a provider asks what a name refers to. Matching a route asks which endpoint a declaration belongs to, and an error there discards every provider on that endpoint at once. Just under half of what reading loses is lost this way, and no improvement in provider resolution would recover any of it.
We therefore report both denominators wherever we give a rate, and we keep the route-matching loss separate rather than folding it into a single figure.
6.3 What the resolution failures lose
The 338 pairs lost after the endpoint was matched are not spread evenly across the kinds of thing developers inject. Table 3 groups them by what the missing provider supplies.
What the provider supplies
Pairs
Share
Authentication or authorization check
289
85.5%
Other
24
7.1%
Request parsing or validation
13
3.8%
Database session or connection
9
2.7%
Configuration or settings
3
0.9%
External service client
0
0%
Total
338
100%
Table 3. What the lost providers supply. Licence and quota gates count as authorization. The 24 in the other category are two rate-limiting providers in a single application.
85.5% (289 out of 338) of these losses supply a check on the caller's identity or permissions. This is the result that matters for the tools in Section 1. They report a high-severity finding when an endpoint appears to lack such a check, and they decide that by reading the declarations this analysis shows to be least reliable.
The 338 pairs trace to 19 distinct provider definitions, because a provider used on many endpoints is lost once per endpoint. One application, Secure-Sleuths, accounts for 209 of the pairs and six of the definitions, which reflects its heavy use of factory-built authorization rather than anything about the sample.
6.4 Why they are lost
Five mechanisms account for every resolution failure, and one of them dominates.
Cause
Pairs
Share
A factory returns the provider
171
50.6%
The provider lives in an installed package
71
21.0%
A project-internal provider is recorded as external
60
17.8%
The provider is defined inside the application-building function
20
5.9%
The provider is a callable object
15
4.4%
No cause established
1
0.3%
Total
338
100%
Table 4. Causes of the 338 resolution failures.
A factory returns the provider (171 pairs). This is the form Section 5.2 sets out. Reading resolves the factory and inspects its parameters, then stops, because the dependencies live inside the returned function rather than on the factory itself. It accounts for half of all resolution failures on its own, and the provider it hides does not exist until the application starts.
The provider lives in an installed package (71 pairs). FastAPI's own HTTPBearer and similar helpers are defined outside the application. Whether a source reader should resolve into installed dependencies is a design question rather than a defect, so we report these separately and exclude them from claims about application code.
A project-internal provider is recorded as external (60 pairs). The provider is defined in the application, in another module, and the reading leaves it unresolved. This is a limitation of our implementation rather than of source reading in general, and we say so rather than counting it as evidence about what static analysis can achieve.
The provider is defined inside the application-building function (20 pairs), or is a callable object (15). A provider in a local scope is reachable in principle. A callable object hides its behaviour in a method the declaration does not name.
One pair has no established cause. Two files in the same repository define a provider of the same name at the same line number, one at the repository root and one inside the application package, and the analyzer records the wrong one.
Two of these causes, covering 80 pairs, are faults in our instrument. The rest describe code that resists reading however carefully a tool is written, or providers that sit outside the application altogether.
6.5 How the declaration forms relate to the failures
Section 5 classifies how a dependency is written. Section 6.4 classifies where its provider is defined or produced. Those are different properties, and Table 5 shows how far one predicts the other.
Declaration form from Section 5
Repositories using it
Pairs it loses
Share of losses
Provider produced by a function call
200 (9.2%)
171
50.6%
Callable object as the provider
4 (0.2%)
15
4.4%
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
152
45.0%
Table 5. Two declaration forms cause losses. Just under half of what is lost has no signature in the declaration at all.
Two forms carry just over half the loss, and both are visible in the source. The form that produces a provider by calling a function appears in roughly one project in eleven and accounts for 50.6% of resolution failures. The callable object appears in four repositories and accounts for 4.4%. A reader or a tool can see both at the declaration site, which means a tool could at least decline to vouch for them.
The rest cannot be seen at the declaration site at all. Providers defined inside an installed package (71 pairs), in another module of the same project (60), inside the function that builds the application (20), and one with no established cause together account for 152 pairs. None of these is a way of writing a declaration. Two endpoints with identical text fall on opposite sides of this line depending on where their provider happens to live. Counting what developers write therefore cannot predict almost half of what reading them loses, because that half is not in the writing.
One form turns out not to be a problem. Two of the 24 applications declare a provider that reads an object placed on the application while it starts. One has all seven such pairs recovered exactly; the other has one of fourteen, and the remaining thirteen lie on endpoints the analyzer never matched, so they are route-level losses rather than resolution failures. The form does not defeat resolution in this sample, despite appearing in 169 repositories.
The same declaration can mean two different things. One application in our benchmark constructs FastAPI's HTTPBearer twice: once with its default behaviour, and once with auto_error=False. The first rejects a request that arrives without credentials. The second returns nothing and lets the request proceed. Both are declared identically at the endpoint, as a dependency on an object, and the difference lives in a constructor argument written somewhere else in the project. Nothing at the declaration site separates the endpoint that is guarded from the one that is not.
Summary of RQ2. Reading the source recovers 28.07% (396 out of 1,411) of the dependencies FastAPI runs. Just under half of the loss, 677 pairs, comes from endpoints the reading never matched, and the remaining 338 from providers it could not resolve once it had. Of those resolution failures, 85.5% (289 out of 338) supply a check on the caller's identity or permissions, and one mechanism, a factory that returns the provider, accounts for half. Implication: Tools that judge a FastAPI endpoint by reading its declaration fail in two independent ways, and the larger one is silent: an endpoint whose path the tool resolves incorrectly produces no finding at all rather than a wrong one, so a reviewer sees nothing to question.
7 Implications
Tool builders. A declaration whose argument is a call should be treated as unresolved rather than as a satisfied check. Our data shows this one shape accounts for almost half of what reading loses, and a tool that reports an endpoint as guarded on the strength of Depends(require_role("admin")) is reporting the factory's name, not the check that runs. Two cheaper improvements also follow from Section 6.3: resolving providers imported from elsewhere in the same project, and following providers declared inside the function that builds the application, together recover 80 of the 338 resolution failures with no new analysis technique. A third improvement matters more than either: in four of our 24 applications the analyzer matched no endpoint at all, losing 478 pairs before provider resolution was even attempted, because it records routes under paths that disagree with the ones the framework serves. Following router prefixes correctly would recover more than any advance in resolving providers.
Developers. A reviewer cannot confirm from an endpoint's signature alone that a guard runs, and the forms that hide the provider are common rather than exotic. Where a dependency is produced by a call or supplied by an object, naming the resolved provider in a comment or asserting it in a test costs little and removes the ambiguity. FastAPI's own substitution mechanism makes the second option practical.
Framework maintainers. FastAPI resolves the full chain at startup and stores it on each route, so the information a reader lacks already exists in the running process. Exposing it, for instance through a command that prints the resolved dependencies per route, would let tools and reviewers check a declaration against what the framework will do, without any static resolution at all.
Researchers. Studies that mine FastAPI code for dependency structure should report which declaration forms their instrument resolves, because Section 6 shows the unresolved share is large and is not randomly distributed across the kinds of dependency.
What this paper does not claim. We have measured what reading recovers, not what dependency injection costs. We have separately measured the run-time overhead of these approaches under controlled load, and we report that in a companion study rather than here.
8 Threats to Validity
The corpus covers open-source GitHub repositories only. We have no access to private or in-house FastAPI applications, which may differ in size, team practice and security posture. Our eligibility rules also exclude applications contained in a single file, so the corpus skews towards projects large enough to split across modules. Collecting through the dependency graph API carries a further limit: it lists only repositories where GitHub has detected the dependency from a manifest it can parse, so a project that installs FastAPI in a way GitHub does not index does not appear, whatever its size or quality.
The parser counts text and does not resolve names across files. It records which declaration forms appear and how often. It does not determine what each name refers to beyond the file it appears in, so we report its output as counts rather than as a description of any repository's overall approach. Section 6 shows that cross-file resolution fails often, which is a direct reason not to report resolved figures from this instrument.
The counts in Table 1 are not yet validated by hand. We report an agreement figure for a sample in Section 4, and until that check is complete the counts rest on the parser alone.
One recorded field remains unidentified. An earlier version of this study reported a count of 956 repositories from a field we believed counted providers declared as classes or as objects aliased from another module. Counting those two forms directly gives 4 repositories and 7 sites, and the aliased-object branch of the rule never fires anywhere in our corpus. The 956 figure therefore counts something we have not identified, and we have removed it from our results rather than describe it incorrectly. Every form in Table 1 is counted directly from the recorded declaration sites. We also have no detector for dependencies constructed inside an endpoint body, so this paper says nothing about how often that occurs.
Stars are a weak proxy. We group repositories by stars because the measure is available for every repository, but stars correlate with age, visibility and size. The gradient we report in Section 5 may reflect project size rather than popularity.
Twenty-four applications is a small sample, and the pairs within it are unevenly spread. The benchmark holds 1,411 route-provider pairs across 24 applications. The largest contributor, Secure-Sleuths, holds 306 of them, which is 21.7%, and the three largest together hold 53%. We therefore report per-application results as the primary presentation. A reader should treat the pooled rates as describing this sample rather than FastAPI applications in general.
The missed pairs arise from few distinct providers. The 338 resolution failures trace back to a small number of distinct provider functions, because one provider used across many routes contributes one miss per route. Counting pairs therefore measures how much of a graph is lost, not how many distinct code shapes cause the loss, and we report both units. The 338 resolution failures trace to 19 distinct provider definitions, of which six lie in a single application.
The sample is of installable applications, not of FastAPI applications. Reaching 24 applications has taken 185 attempts, with 149 failures. Applications that install and start cleanly may systematically differ from those that do not, for instance by pinning dependencies more carefully or by requiring fewer external services.
The pool required a literal Depends( call. Our results therefore say nothing about applications that supply dependencies without the framework's mechanism at all.
Thirteen applications needed corrections to our startup probe. In eleven, the probe selected the wrong application object and recorded only the framework's default documentation routes. In one, it installed only base dependencies while the web stack sat in an optional extra. In one, it supplied a configuration value the application rejects. All three are faults in our instrument rather than properties of the applications, and all 24 now contribute a complete graph. We report the corrections because a partially recorded graph would penalise the tools under evaluation for routes our own probe failed to see.
One benchmark application is a trimmed release. Fourteen route modules that Secure-Sleuths imports have no source file in its public repository, so its recorded graph covers what the open release ships rather than the product's full surface.
Three applications contain routers that never load. One defines a router and never includes it, one has a router commented out with no module behind it, and one gates a router behind a configuration flag that defaults to off. These are properties of the applications rather than of our probe, and the endpoints concerned are absent from both sides of the comparison.
The cause labels are ours. We have assigned each missed pair to a cause and each missing provider to the kind of thing it supplies, by reading the code. Another team might group them differently. We publish the per-pair assignments so that readers can check them, and we report the mechanism behind each label rather than the label alone.
Providers from installed packages are a scope decision, not a finding. Some missed providers are defined inside third-party packages rather than in the application. Whether a source reader should be expected to resolve into installed dependencies is a design question, and we report those pairs separately rather than folding them into the headline rate.
The saved analysis outputs are not under version control. The per-repository reports behind Section 5 were produced by code at a recorded commit but are not themselves committed. We state in the replication package which commit regenerates them. [PENDING: confirm that regeneration reproduces the reported counts.]
9 Conclusion
FastAPI's dependency mechanism has displaced the alternatives almost completely: 1,371 of 2,179 repositories use it, and 7 use a third-party container. Its appeal is that an endpoint's needs are visible in its signature, and a growing body of security tooling reads those signatures to decide whether an endpoint is guarded. We have measured that reading against the graph the framework itself resolves, and it recovers 28.07% (396 out of 1,411) of the dependencies that run. The loss divides in two. Just under half comes from endpoints the reading never matched at all, and the rest from providers it could not resolve once it had. Of those resolution failures, 85.5% (289 out of 338) supply a check on the caller's identity or permissions, and half come from one code shape in which a function call produces the provider. What the code declares and what the framework runs are not the same thing, and the difference falls hardest on the checks that decide who may call an endpoint.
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
Still to verify before writing to overleaf
• Exact title and venue details for the Android static-analysis soundness study.
• Laigner et al., Journal of Systems and Software, volume and article number.
• Whether PyCG handles decorators, which bears on how we describe its applicability.
• The Jasmine paper's framing of Spring dependency injection in call graphs.
• Every grey-literature link in Sections 1 and 3, rechecked for availability and wording.
Removed from this paper
• The run-time cost study, including the controlled load tests and the hypotheses registered with them. It becomes a companion paper, referenced in one paragraph of Section 7.
• The single per-repository strategy label. Section 5 reports forms and counts instead.
• The cumulative ablation over declaration places. One sentence replaces it, stating that following providers through other providers accounts for most of what the analyzer recovers.
• Any claim that projects mix the framework's mechanism with hand-wiring. The detector behind it measures something narrower, as Section 8 records.
Superseded numbers. Earlier drafts carry 758 repositories with no mechanism detected, 1,372 repositories using Depends, and a count of 5,009 candidates. The current figures are 518, 1,371 and 5,000. The reports directory named for version 0.4 is internally labelled 0.2.1, so any number traced to it needs rechecking against its real source.
Answered on 14 December. The provider-produced-by-a-call form appears in 200 repositories across 7,490 sites, with 124, 64 and 12 repositories across the three star groups. The 302 missed pairs trace to 14 distinct provider definitions, 8 of them outside the dominant application. The callable-object form appears in 4 repositories across 7 sites. The aliased-object branch of the detector never fires anywhere in the corpus, so it is dead code.
New open question, and the most important one. The field manual_di_site_total reports 956 repositories and 14,687 sites, and the rule as written cannot produce that figure: the two forms it is documented to count total 4 repositories and 7 sites. No claim in this paper now rests on that field. Finding out what it counts is worth doing before the next draft, because a field covering 14,687 sites may be measuring something real that we are not yet reporting. Ask what the field is incremented by, in code order, rather than what it is named.
Corrected on 15 December. A full reinstall and re-probe of all 24 applications has raised the benchmark from 565 route-provider pairs across 13 applications to 1,411 across 24, over 1,951 endpoints. Three distinct harness faults were responsible: the probe selecting the wrong application object (11 applications), installing base dependencies only where the web stack sat in an optional extra (1), and injecting a configuration value the application rejects (1). An audit of all 24 confirms that FastAPI sits in an optional extra in only one of them and that only one rejects an injected value, so neither fault is widespread. Every recovery figure, cause count and provider count in Section 6 predates this correction.
Recomputed on 15 December. The frozen analyzer has run against the corrected benchmark. Recovery is 28.07% (396 of 1,411) exactly and 34.02% by name only. The loss splits into 677 pairs on endpoints the analyzer never matched and 338 resolution failures on endpoints it did. Authorization accounts for 85.5% of the resolution failures, down from 94.7% on the old subset but still dominant. The analyzer recognises WebSocket decorators, and the 10 WebSocket endpoints in the benchmark resolve no providers, so that scope decision changes nothing. Two applications use application-state providers and the form is recovered where routes match, which closes that open question.
Next, in order. Re-run the analyzer against the corrected benchmark. Bring WebSocket endpoints into scope on the static side to match the run-time side. Screen and run the existing detectors. Complete the hand check behind Table 1. Identify what manual_di_site_total counts.
