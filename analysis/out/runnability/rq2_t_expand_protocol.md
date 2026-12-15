# Protocol: recapture runtime graphs for 11 zero-pair RQ2 apps

Written before running. Analyzer v2.1 is not run or edited.

## Population

The 11 T apps whose recorded runtime result has an app entry and HTTP routes
but **0 provider pairs**:

`edp5__kompagnon-algo`, `ejupi-djenis30__careeros-local`,
`AmitabhainArunachala__dharma_swarm`,
`Tanishpd__linkedin-insights-microservice`,
`amanjha7783__ai-crime-analytics-platform`, `notarobot63__excerpta`,
`Mmodarre__Lakehouse_Plumber`, `SquidSec__SquidC5`,
`breim__TAlib-altcoins-api`, `mypaios__mypaios`,
`theSamPadilla__montaj`.

These apps already have frozen analyzer v2.1 outputs. The prior runtime
capture picked an app object but found no providers, usually because it ran
from the repository root and missed the real app/router.

## Rule

- Reuse the app-root discovery, nearest-requirements install, local-package
  path repair, missing-import repair, and dummy import-time environment from
  `approot_pass.py`.
- Run the existing `analysis/out/unseen/probe.py` from each candidate app root.
  Keep the app with the most routes and provider pairs.
- Do **not** run the analyzer. Do not edit analyzer or probe code.
- Save the best runtime JSON to
  `analysis/out/unseen/results_rq2_expand/<cell>/<repo>.json`, with provider
  `file` paths remapped to `study_repos/corpus/<repo>/...`.
- Record one row per app in
  `analysis/out/runnability/rq2_t_expand.jsonl`.
- One app at a time; 20-minute install limit; 2 GB RAM gate.

## Inclusion

An app enters the expanded RQ2 set only if the recaptured runtime graph has at
least one provider pair. Strict and loose keys are the same as RQ2:
strict = file + line + final name, external by final name; loose = final name.
The published 13-app T results are not modified; new apps are added and the
expanded totals are reported separately.
