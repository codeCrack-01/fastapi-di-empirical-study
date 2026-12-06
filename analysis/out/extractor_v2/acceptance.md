# Extractor v2 — acceptance criteria

Frozen 2026-12-06. Do not edit after this point.

## Synthetic apps

Every synthetic app in `analysis/out/extractor_v2/synthetic/apps/` must match
FastAPI's own answer exactly at the route/provider-set level.

- Exact match means equality of the normalised provider set for every runtime
  route.
- A missing route, extra route, missing provider, extra provider, or wrong
  provider identity counts as a failure and must be listed with the difference.

## Development apps

On the three development apps only:

- vstorm-co/pydantic-ai-backend
- Azure-Samples/chat-with-your-data-solution-accelerator
- schniggie__openapi-anything

report, per app and pooled:

- precision;
- recall;
- handler-level exact match;
- UNRESOLVED share and counts by reason code.

There is no pass/fail line for the development apps. No unseen app may be
opened or used for tuning.

## Keys

Report precision and recall under both:

- loose key: final provider name plus exact route/file;
- strict key: provider definition file + line + qualified name.

All numbers are mechanical; no human check.
