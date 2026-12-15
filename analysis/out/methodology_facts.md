# Methodology facts (read-only extraction)

Scope: answers are based only on files present in this workspace. No frozen files, extractor code, or tags were changed. “Not found” means no supporting evidence was located in the inspected files.

## A. Strategy labels (parser v0.5 and the human codebook)

### A1. Exact definition of S1, S2, S3, S4 as written in the codebook
- **Answer (S1–S4 strategy taxonomy, parser/verdict codebook in code):**
  - S1: “no dependency assembly mechanism detected” (residual; “no assembly mechanism and no recognized evidence, which is NOT the same claim as "no DI exists"”).
  - S2: “FastAPI resolves the dependency graph” (triggered by core FastAPI DI spellings: Depends/Security/Annotated).
  - S3: “application-side resolution outside FastAPI DI” (manual/wiring evidence outside FastAPI DI path; includes ambient-state providers/local aliases/Fowler forms as defined in code; service locators recorded separately and do not make S3).
  - S4: “third-party container imported…” / third-party container (known IoC container evidence; graded import/api/wired).
- **Evidence:** `extractor/verdict.py:1-21`, `extractor/verdict.py:102-120`, `extractor/verdict.py:160-210`.
- **Verbatim quotes:**
  - `extractor/verdict.py:7-14`: `Precedence (evidence order): S4 > S2 > S3 > S1. Rationale: S4 (third-party container, when wired to request path) is the outermost mechanism and outranks everything; FastAPI DI spellings (Depends/Security/Annotated/generators) are positive syntactic evidence the framework assembles the graph (S2); S3 is application-side wiring that happens outside the framework path (ambient-state providers, local aliases, and the Fowler constructor/setter/attribute/interface forms); S1 is the residual -- no assembly mechanism and no recognized evidence, which is NOT the same claim as "no DI exists".`
  - `extractor/verdict.py:187-210`: `return Verdict(\n            "S2",\n            "FastAPI resolves the dependency graph", ... )` / `return Verdict(\n            "S3",\n            f"application-side resolution outside FastAPI DI: {counts}", ... )` / `return Verdict("S1", "no dependency assembly mechanism detected", [])`
- **Human codebook note:** `analysis/out/phase2_sync_codebook.md` is a different codebook (sync dependency blocking classification: cheap/blocking/CPU-heavy-or-unclear), not an S1–S4 strategy codebook.
  - Evidence/quote: `analysis/out/phase2_sync_codebook.md:1-9`: `# Codebook: sync dependency blocking classification (Phase 2.4)` / `## Classes` / `1. **Cheap (non-blocking):** ... 2. **Blocking I/O:** ... 3. **CPU-heavy or unclear:** ...`

### A2. Is the strategy label single-valued per repo? Rule for repos that use more than one approach in different modules.
- **Answer:** Yes, single-valued per repo (one verdict label returned by classifier). Mixed evidence is resolved by fixed precedence `S4 > S2 > S3 > S1` (evidence-first short-circuit). No per-module override rule; classifier evaluates repo aggregate/files and returns one label.
- **Evidence:** `extractor/verdict.py:3-8`, `extractor/verdict.py:102`, `extractor/verdict.py:160-210`; `docs/ast_parser_classification.md:41-43`, `docs/ast_parser_classification.md:367-389`.
- **Verbatim quotes:**
  - `extractor/verdict.py:3-5`: `The construct extractor counts FastAPI DI spellings (C1-C4). This module maps additive evidence onto the four-way taxonomy (one row per repository), preferring strong positive evidence over inferred "ambient" patterns.`
  - `extractor/verdict.py:160-178`: `def classify(aggregate: RepoAggregate, files: Iterable[FileReport]) -> Verdict:\n    files = list(files)\n    libs = external_di_libs(aggregate, files)\n    grade, g_evidence = container_grade(aggregate, files)\n    if grade == "wired" or grade == "api": ... return Verdict("S4", ...`
  - `docs/ast_parser_classification.md:41-43`: `- **Strategy (S1–S4)** = *which mechanism assembles the graph* (one label per repository, evidence-weighted with a precedence order).`

### A3. How are repos with no dependency injection labeled?
- **Answer:** S1 when no recognized assembly mechanism/evidence is detected. Also explicitly: FastAPI app present with zero constructs/manual/container evidence is S1 (not S2).
- **Evidence:** `extractor/verdict.py:180-210`; `docs/ast_parser_classification.md:373-390`, `docs/ast_parser_classification.md:459-466`.
- **Verbatim quotes:**
  - `extractor/verdict.py:210`: `return Verdict("S1", "no dependency assembly mechanism detected", [])`
  - `docs/ast_parser_classification.md:380`: `4. otherwise:                       -> S1   (no assembly mechanism)`
  - `docs/ast_parser_classification.md:459-466`: `2. **Instantiating an app is not DI.** \`fastapi_app_count > 0\` with zero constructs is **S1**, not S2 (\`test_verdict_boundary.py:46-63\`). The S1/S2 boundary once shipped this wrong; it is now pinned by regression tests.`

## B. Run-time ground truth

### B4. Code that builds run-time pairs from `route.dependant`. Recurse into sub-dependants, or first level only? ("direct only" or "transitive")
- **Answer:** **Transitive**. Both runtime-truth builders walk dependency nodes recursively via `dependant.dependencies` (stack/DFS).
- **Evidence:** `analysis/out/extractor_v2/runtime_truth.py:38-61`, `analysis/out/extractor_v2/runtime_truth.py:79-92`; `analysis/out/extractor_v2/dev_runtime_truth.py:40-51`, `analysis/out/extractor_v2/dev_runtime_truth.py:66-89`.
- **Verbatim quotes:**
  - `analysis/out/extractor_v2/runtime_truth.py:48-61`: `def dependant_records(deps):\n    "Record Dependant nodes (objects with .call) recursively."\n    out=[]; stack=list(deps); seen=set()\n    while stack:\n        d=stack.pop()\n        if id(d) in seen: continue\n        seen.add(id(d))\n        fn=getattr(d,'call',None)\n        if fn is not None: out.append(rec(fn))\n        stack.extend(getattr(d,'dependencies',[]) or [])\n    return out`
  - `analysis/out/extractor_v2/runtime_truth.py:81-86`: `deps=list(inherited)+dependant_records(r.dependant.dependencies)\n                routes.append({... 'dependencies':deps})`
  - `analysis/out/extractor_v2/dev_runtime_truth.py:40-51`: `def deps_tree(ds):\n ... stack=list(ds); seen=set()\n while stack:\n  d=stack.pop()\n  ... stack.extend(getattr(d,'dependencies',[]) or [])\n return out`

### B5. How extractor's pairs are built. Does an extractor pair include providers reached through other providers (route -> provider -> sub-provider)? ("direct only" or "transitive")
- **Answer:** **Transitive**. v2 extractor expands providers by recursively resolving provider signature dependencies and marks them `attached='transitive'`.
- **Evidence:** `analysis/out/extractor_v2/v2_extract.py:289-317`, `analysis/out/extractor_v2/v2_extract.py:318-329`.
- **Verbatim quotes:**
  - `analysis/out/extractor_v2/v2_extract.py:289-305`: `# transitive providers\n    def transit(p,seen): ... for q in signature_providers(target,mod,res):\n                    out.append(q); out.extend(transit(q,seen))`
  - `analysis/out/extractor_v2/v2_extract.py:306-317`: `if isinstance(target,(ast.FunctionDef,ast.AsyncFunctionDef)):\n                for q in signature_providers(target,mod,res):\n                    q['attached']='transitive'; addprov(q,seen,out)`
  - `analysis/out/extractor_v2/v2_extract.py:318-322`: `for r in final:\n        seen=set(); expanded=[]\n        for p in r['providers']: addprov(p,seen,expanded)\n        r['providers']=expanded`

### B6. If 4 and 5 differ, say whether recall comparison in `analysis/out/tbreakdown` was made on the same basis.
- **Answer:** 4 and 5 do not differ on transitivity (both transitive). The tbreakdown comparison uses recorded runtime/analyzer outputs and compares provider pairs per matched route; it also evaluates rungs by `attached` including `transitive` at L5. Same route-matching/provider-pair comparison basis is documented; both sides include provider sets (runtime from truth JSON, analyzer from analyzer JSON) and L5 includes transitive.
- **Evidence:** `analysis/out/tbreakdown/protocol.md:1-47`; `analysis/out/tbreakdown/tbreakdown.py:27-36`, `analysis/out/tbreakdown/tbreakdown.py:149-181`.
- **Verbatim quotes:**
  - `analysis/out/tbreakdown/protocol.md:14-24`: `Same as the parent comparison: matched routes by \`(path, methods with HEAD dropped)\`, excluding FastAPI built-in docs routes and non-HTTP routes; provider pairs by definition file + line + final name, external providers by final name; ... An absent provider is a runtime pair ... not in the analyzer pair set ...`
  - `analysis/out/tbreakdown/tbreakdown.py:27-36`: `RUNGS = {\n    'L0': {'default_param'}, ... 'L5': {... 'app', 'transitive'},\n}`
  - `analysis/out/tbreakdown/tbreakdown.py:163-176`: `for rung, forms in RUNGS.items():\n                af = {an_pair(p) for p in a.get('providers', [])\n                      if p.get('attached') in forms} ... row['tp'] += len(set(rp) & af)`

## C. Unseen apps

### C7. Where were the 24 T apps drawn from (corpus, outside list, other)? Quote the selection rule and date.
- **Answer:** Drawn from the corpus eligible pool (after exclusions) as Batch T (test set), stratified by fixed star bands; selected by pre-defined random order and success/attempt rules. Protocol date is 2026-12-07.
- **Evidence:** `analysis/out/unseen/protocol.md:1-9`, `analysis/out/unseen/protocol.md:25-45`, `analysis/out/unseen/protocol.md:120-158`; `analysis/out/unseen/make_t_bands.py:1-33`; `analysis/out/unseen/batch_T_order.json` (bands B0/B1_9/B10).
- **Verbatim quotes:**
  - `analysis/out/unseen/protocol.md:1-4`: `# Protocol: runtime answer keys for unseen apps\n\nDate written: 2026-12-07. Written before any install attempt.`
  - `analysis/out/unseen/protocol.md:8-13`: `## Pool\n\n- Corpus repos: 2,179.\n- Excluded as three development apps and every app attempted earlier: 30 ...\n- Pool after exclusion: 2,149.`
  - `analysis/out/unseen/protocol.md:130-151`: `## Amendment 2026-12-07: fixed star bands for batch T ... - The quartile strata are replaced by three fixed star bands over the same 703 eligible repos: **0 stars (451)**, **1-9 stars (198)**, **10+ stars (54)**.\n- Batch T quota: **8 successes per band, 24 total**.\n- Order within a band: \`random.Random(7)\` shuffle of the lexicographically sorted band members, excluding every repo picked for D2. ...`

### C8. Is any T app also in the 2,179 corpus? How many?
- **Answer:** Yes. All 24 successful T apps are in the 2,179-repo corpus (overlap 24/24). (Also all T successes are in accepted manifest set.)
- **Evidence:** computed from `analysis/out/unseen/results/T_B0|T_B1_9|T_B10/progress.json` vs `corpus/reports_v0.5/*.json` and `corpus/manifest.json` (commands run in workspace); T success lists exist in progress files.
- **Verbatim quotes/evidence:**
  - `analysis/out/unseen/results/T_B0/progress.json` style/structure used by scripts: `analysis/out/tbreakdown/tbreakdown.py:149-153`: `for cell in ['T_B0', 'T_B1_9', 'T_B10']:\n        prog = json.loads((U / 'results' / cell / 'progress.json').read_text())\n        for repo in prog['successes']:`
  - Command result (this session): `T success count 24` / `overlap count 24` / `T in manifest accepted 24` (from comparing T progress successes to `corpus/reports_v0.5` and `corpus/manifest.json`).

### C9. Did any earlier extractor version (before v2.1) run on any T app? Check logs, git history and out/ folders.
- **Answer:** No evidence found of an earlier extractor version run on any T app. The only analyzer output folder for unseen T/D2 is `analysis/out/unseen/analyzer_v21/`, and its manifest shows runs using `analysis/out/extractor_v2/v2_1_extract.py`. No other `analyzer_v*` unseen folder was found.
- **Evidence:** `analysis/out/unseen/analyzer_v21/analyzer_manifest.json:1-35`; `analysis/out/unseen/run_analyzer_t.py:1-45`; directory listing `analysis/out/unseen/`.
- **Verbatim quotes:**
  - `analysis/out/unseen/run_analyzer_t.py:1-3`: `"""One allowed frozen v2.1 run on the T successes (and the D2 successes)."""`
  - `analysis/out/unseen/run_analyzer_t.py:32-35`: `p = subprocess.run([PY, str(R / 'v2_1_extract.py'), '--root',\n                                str(SRC / repo), '--out', str(out)], ... )`
  - `analysis/out/unseen/analyzer_v21/analyzer_manifest.json:2-10`: `"cell": "D2_g1", ... "out": ".../analysis/out/unseen/analyzer_v21/D2_g1/sulbaranjc__clientes_api.json"` (manifest records v2.1 output location; T cells also present in same manifest structure).

### C10. Which three repos were used to develop the extractor?
- **Answer:** `vstorm`, `azure`, `schniggie` (development apps).
- **Evidence:** `analysis/out/extractor_v2/report.md:63-72`; `analysis/out/extractor_v2/dev_runtime_truth.py:62-74`.
- **Verbatim quotes:**
  - `analysis/out/extractor_v2/report.md:63-71`: `## Development apps\n\n| App | Runtime routes | V2 routes | ... |\n| vstorm | 21 | 29 | ... |\n| azure | 22 | 26 | ... |\n| schniggie | 21 | 21 | ... |`
  - `analysis/out/extractor_v2/dev_runtime_truth.py:62-69`: `if a.app=='vstorm': ... elif a.app=='azure': ... elif a.app=='schniggie': ...`

## D. Extractor levels and corpus

### D11. Exact definition of L0 to L5.
- **Answer (tbreakdown rungs):** L0 includes `default_param`; L1 adds `inline_annotated`; L2 adds `alias_annotated`; L3 adds `route_decorator, add_api_route`; L4 adds `router, include_router, app`; L5 adds `transitive`.
- **Evidence:** `analysis/out/tbreakdown/protocol.md:42-47`; `analysis/out/tbreakdown/tbreakdown.py:27-36`.
- **Verbatim quotes:**
  - `analysis/out/tbreakdown/protocol.md:42-47`: `## Q3 L0-L5\n\nRungs filter analyzer providers by \`attached\`:\nL0 default_param; L1 + inline_annotated; L2 + alias_annotated; L3 +\nroute_decorator/add_api_route; L4 + router/include_router/app; L5 + transitive.`
  - `analysis/out/tbreakdown/tbreakdown.py:27-36`: `'L0': {'default_param'},\n    'L1': {'default_param', 'inline_annotated'}, ... 'L5': {'default_param', 'inline_annotated', 'alias_annotated', 'route_decorator', 'add_api_route', 'router', 'include_router', 'app', 'transitive'},`

### D12. Corpus selection rules (5,009 to 2,179) and the collection date.
- **Answer:** Selection/eligibility rules are E1–E4: E1 imports FastAPI in production (>=1 file, post-clone extractor), E2 not fork and not archived, E3 pushed_at within last 60 months, E4 >=2 distinct FastAPI-importing files; E2/E3 before clone, E1/E4 after clone. Manifest shows 2,179 accepted (`accepted_count 2179`) and generated at 2026-09-18T15:35:32.725256+00:00. A settings comment mentions a 5,000-candidate crawl target, but no explicit “5,009 -> 2,179” count line was found; counts/evidence available are target 5000 and accepted 2179.
- **Evidence:** `corpus/settings.py:5-33`; `corpus/filter.py:15-31`; `corpus/manifest.json` (top-level fields).
- **Verbatim quotes:**
  - `corpus/settings.py:5-8`: `# Discovery/acceptance targets (2026-09: discovery pool targeting a 5,000-\n# candidate crawl; acceptance is whatever clears E1-E3).\nTARGET_CANDIDATES = 5000\nTARGET_MIN_ACCEPTED = 50`
  - `corpus/settings.py:15-31`: `# Eligibility rules (census v2): ... E1  Imports FastAPI ... E2  Origin: not a fork and not archived. ... E3  Window: pushed_at within the last E3_MAX_AGE_MONTHS months. ... E4  Scale: at least E4_MIN_FASTAPI_FILES distinct files import FastAPI ... E3_MAX_AGE_MONTHS = 60 ... E4_MIN_FASTAPI_FILES = 2`
  - `corpus/filter.py:15-24`: `Rules (census v2) ... E1 ... E2 ... E3 ... E4 ... E2/E3 are metadata gates evaluated before cloning; E1/E4 are evaluated from the extractor report after cloning. All rules are binary existence checks — no magnitude thresholds.`
  - `corpus/manifest.json` (top-level): `"generated_at": "2026-09-18T15:35:32.725256+00:00"` and `"accepted_count": 2179` (also `"accepted_len": 2179` observed).

### D13. How were the 47 extra gold rows drawn?
- **Answer:** The 327-row gold set is described as Arm 1 (80) + Arm 2b (200) = 280 returned kit rows, plus 47 added class-stratified rows; gold rule = agreement kept, disagreement adjudicated by reviewer scan. The exact sampling procedure for those 47 added rows was not found beyond this description.
- **Evidence:** `analysis/out/oldpaper/reconcile.md:72-75`.
- **Verbatim quote:**
  - `analysis/out/oldpaper/reconcile.md:74`: `The 327-row gold set is Arm 1 (80) + Arm 2b (200) = 280 returned kit rows, plus 47 added class-stratified rows. **Yes, it depends on Arm 1 and Arm 2b**; Arm 2a supplies the rubric used for Arm 2b coding but contributes no gold rows. The gold rule (agreement kept, disagreement adjudicated by the reviewer scan) is applied to those returned rows.`

## E. Benchmark

### E14. Describe each arm (direct, Depends, middleware, container 1, container 2) in two sentences from the code: where objects are created and how the endpoint receives them. For middleware, say whether it creates the objects, or acts as the injection route via request state.
- **Answer (Tier-1 micro-benchmark code in `analysis/bench_di.py` has 4 styles: bare/klass/scoped/zero; not the 5-arm names asked).** For the 5-arm benchmark names used in results docs (direct/Depends/middleware/container 1/container 2 = s1_direct/s2_depends/s3_middleware/s4_container/s4_dishka), implementation code was not located in `analysis/experiment/` (no app/server file with those arms). I can only evidence the documented arm labels and the available 4-style micro-benchmark code.
- **Evidence (available):** `analysis/bench_di.py:8-20`, `analysis/bench_di.py:43-119`; `analysis/out/bench_di_results.md:1-18`; `docs/results_consolidated.md:176-207`, `docs/results_consolidated.md:320-326`.
- **Verbatim quotes:**
  - `analysis/bench_di.py:10-15`: `Styles:\n  bare       Depends(get_db) with a plain function dependency\n  klass      Depends(SomeClass) — FastAPI instantiates the class via its params\n  scoped     dependency reading request.state (current_* style request scope)\n  zero_di    handlers call a helper directly with \`db=None\`-style direct wiring`
  - `analysis/bench_di.py:47-57`: `def get_db():\n        return {"conn": "bare"} ... async def handler(get=Depends(get_db), item_id: int = i):\n            return {"db": get, "item": item_id}`
  - `analysis/bench_di.py:65-73`: `class DB:\n        def __init__(self, conn: str = "klass"):\n            self.conn = conn ... async def handler(db: DB = Depends(DB), item_id: int = i):`
  - `analysis/bench_di.py:81-93`: `def _current(request: Request):\n        return {"user": request.state.user ...}\n\n    @app.middleware("http")\n    async def _seed(request: Request, call_next):\n        request.state.user = "scoped-user"\n        return await call_next(request) ... async def handler(cur=_current, item_id: int = i):`
  - `analysis/bench_di.py:101-111`: `def get_db():\n        return {"conn": "zero"} ... async def handler(item_id: int = i):\n            return fetch(get_db(), item_id)`
  - `docs/results_consolidated.md:176`: `| s1_direct / s2_depends / s3_middleware / s4_container / s4_dishka (× sync,async) | ... |`
- **Middleware creation/injection-route note (from code):** In `scoped`/middleware micro-benchmark, middleware seeds `request.state.user`; dependency function reads from `request.state` and handler receives its return value (middleware seeds state, injection happens via dependency reading request state). Evidence: `analysis/bench_di.py:81-93`.
- **Not found:** Exact 2-sentence-per-arm descriptions for the named 5-arm experiment (`direct, Depends, middleware, container 1, container 2`) in benchmark source code.

### E15. Names and versions of the load tool and the two container libraries.
- **Answer:** Load tool: `k6` (version shown as `v2.2.0` in Tier-2 env; Tier-1 results mention k6 v2.2.0). Container libraries in 5-arm results: `dependency_injector` (s4_container) and `dishka` (s4_dishka). Exact package versions for the two container libraries were not found in the inspected result/docs files.
- **Evidence:** `analysis/out/experiment/results_matrix_01.md:25-26`; `docs/tier2_real_world_benchmark.md:255-260`; `docs/results_consolidated.md:74-76`, `docs/results_consolidated.md:176`.
- **Verbatim quotes:**
  - `analysis/out/experiment/results_matrix_01.md:25`: `| Load gen | k6 v2.2.0 (\`/usr/local/bin/k6\`), harness.js, steady 30 s window |`
  - `docs/tier2_real_world_benchmark.md:259`: `- **Toolchain:** k6 \`v2.2.0\` (sha256 \`9fced9ff140d73bf…\`), Docker \`29.1.3\`,`
  - `docs/results_consolidated.md:74-75`: `**S4 split** (7 repos): 5 \`dependency_injector\`, 2 \`dishka\`; all S4 are grade`

### E16. Tier-2: for each of the 4 repos, give name, stars, which endpoint was changed, and whether the existing dependency implementation was replaced, wrapped, or left in place for the as-found run.
- **Answer (from Tier-2 doc):**
  - `vstorm-co/pydantic-ai-backend` (117 stars): endpoint `GET /sessions`; existing DI is FastAPI `Depends` baseline (S2 as-found). Patches changed where service sourced (S1/S3/S4 variants) while preserving handler behavior; S2 is the shipped baseline. “Replaced/wrapped/left in place” per arm is described as mechanical patches on top of baseline; as-found S2 left as baseline implementation.
  - `Ciiceronee/Ciiceronee` (544): `GET /simulations/active`; S2 baseline as-found, others patched.
  - `johnsonhk88/AI-Bank-Statement-…` (616): `GET /api/auth/me`; S2 baseline as-found, others patched.
  - `Azure-Samples/chat-with-your-data-solution-accelerator` (1172): `GET /api/health`; S2 baseline as-found; S4 patch did not touch health router so measured route still resolved through `SettingsDep` (effectively left in place for S4 on that route).
- **Evidence:** `docs/tier2_real_world_benchmark.md:60-75`, `docs/tier2_real_world_benchmark.md:108-143`, `docs/tier2_real_world_benchmark.md:147-158`.
- **Verbatim quotes:**
  - `docs/tier2_real_world_benchmark.md:62-67`: `| \`vstorm-co/pydantic-ai-backend\` | 117 | MIT | \`GET /sessions\` ... |` (and rows for Ciiceronee 544, johnsonhk88 616, azure-samples 1172).
  - `docs/tier2_real_world_benchmark.md:108-114`: `### 3.2 The key selection fact: every repo's default is S2\n\n**No app was rewritten.** The default state of each repo (branch \`main\`/\`master\`) is its **S2** arm — all four already used idiomatic FastAPI \`Depends\`. S1, S3 and S4 are *mechanical patches* layered on top of that baseline ...`
  - `docs/tier2_real_world_benchmark.md:147-157`: `The azure bench route \`GET /api/health\` is served by \`routers/health.py\`, which the S4 patch **does not touch** ... The measured route therefore never crosses the S4 container seam ...`
  - `docs/tier2_real_world_benchmark.md:170-177`: `Every arm is generated by a **sourcing-only** transformation: it changes *where a service comes from*, never what the app does. ... preserve the exact same handler signatures/behaviour ... keep the underlying getter functions ...`

### E17. Why did 337 of 1,302 benchmark attempts fail? Give counts by cause if recorded.
- **Answer:** Not found. No evidence for “337 of 1,302 benchmark attempts fail” or cause-count breakdown for that total was located in `analysis/`, `docs/`, or `analysis/tier2_transform/results/`.
- **Evidence:** searched for `1302`/`337`/benchmark attempts in workspace; matches were unrelated (file line numbers/sizes/hashes), not benchmark-failure counts.
- **Verbatim quote:** not found.

## F. Validation set V

### F18. Current V size, and why the population is 73 and not 178.
- **Answer:** Not found. No evidence located for “validation set V” current size, population 73, or why 73 and not 178.
- **Evidence:** searched `analysis/out`, `analysis`, `docs` for `set V`, `validation set V`, `population is 73`, `73 and not 178`; no supporting definition found.
- **Verbatim quote:** not found.
