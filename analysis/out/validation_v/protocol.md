# Protocol V: validation on usable corpus apps

Written before reading any restoration output. Nothing was run for this
protocol. No T app, analyzer, frozen file, or `analysis/out` artifact is touched.

## Unit and inclusion

The unit is a **repository**, not an attempt. A repository enters V when it has
a usable status in the original pipeline record (the 39 usable attempts) or in
the restoration run, deduplicated across cells.

Excluded regardless of status:
- all **24 T apps** (`T_B0`, `T_B1_9`, `T_B10` successes);
- analyzer-development repos, by name:
  - `vstorm-co__pydantic-ai-backend`
  - `Azure-Samples__chat-with-your-data-solution-accelerator`
  - `schniggie__openapi-anything`

The 40 synthetic apps are not corpus repos and are not in V. D2 apps are not
analyzer-development repos and remain eligible; restoration-recovered repos
remain eligible.

A V repository is included in the accuracy tables only if its runtime key
contains **at least one provider pair**. Repositories with zero pairs are
reported separately, not used in recall/precision.

**n is reported first.** If fewer than 30 V repositories have at least one
runtime pair, the protocol is underpowered and this must be flagged before any
metric.

## Runtime key

Import candidate modules, find a `FastAPI` instance, or call a zero-argument
`create_app`, `get_application`, `make_app`, `build_app` or `app_factory` one
level deep; if the result is a FastAPI instance, use it. Walk
`route.dependant.dependencies` recursively. No HTTP requests and no
startup/lifespan execution. A provider pair is (route, provider callable).

## Analyzer and matching

Extractor `v2_1_extract.py` unchanged (tag `extractor-v2.1-frozen`). Matched
routes by `(path, methods with HEAD dropped)`, excluding FastAPI built-in docs
routes and non-HTTP routes.

- **Strict key**: provider definition file + line + final name; external
  providers by final name. Runtime instance names recorded as
  `<Class object at 0x...>` normalised to the class name.
- **Loose key**: provider final name only.

Rungs are the same as the earlier ladder, filtering analyzer providers by
`attached`: L0 `default_param`; L1 + `inline_annotated`; L2 + `alias_annotated`;
L3 + `route_decorator`/`add_api_route`; L4 + `router`/`include_router`/`app`;
L5 + `transitive`.

## Reporting order

1. **n**: included usable repos; repos with ≥1 runtime pair; flag if <30.
2. **Per app first**: a table with repo, star band, runtime pairs, TP/FN/FP at
   L5, strict and loose recall/precision at L5; full L0–L5 per app in a CSV
   appendix.
3. **Macro mean and median** across apps with ≥1 runtime pair, unweighted, for
   strict and loose recall/precision at each L0–L5.
4. **Pooled** across all runtime pairs and all analyzer pairs, strict and loose,
   at each L0–L5.
5. **Pooled without the largest app**, where largest = most runtime pairs. This
   is labelled **post hoc**.
6. **Zero-pair usable apps**: count and reason, first match wins:
   - no `Depends`/`Security` in non-test source;
   - app did not run (no entry or no routes);
   - capture failed (source has `Depends`/`Security` but runtime key has zero
     pairs);
   - other.

No recommendation is part of this protocol.
