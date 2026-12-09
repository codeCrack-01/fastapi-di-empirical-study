# Probe amendment: project-owned app selection

Date: **2026-12-09**. Frozen before computing any new runtime pair.

This amendment changes only the runtime ground-truth probe. It does not touch
extractor v2.1, its outputs, its tag, any frozen file, or any existing result
under `analysis/out`. No analyzer is run. The original 13-app runtime results
remain the primary set.

## Selection rule

Use the **app object the project itself runs**. Check these sources in order:

1. **Dockerfile `CMD` / `ENTRYPOINT`.** Parse the final `uvicorn`, `gunicorn`,
   or `hypercorn` target as `module:attr`.
2. **Run script.** `run.sh`, `start.sh`, `serve.sh`, `docker-compose*.yml`,
   `Makefile` targets `run` / `start` / `serve`, or `Procfile`. Parse the
   `module:attr` target.
3. **README / docs.** The first explicit command containing
   `uvicorn module:attr`, `gunicorn module:attr`, or
   `python -m module` that starts an ASGI app.
4. **`pyproject.toml` entry point.** `[project.scripts]` or
   `[tool.poetry.scripts]`. Resolve the named function; call it with zero
   arguments only if it returns a FastAPI instance.
5. **Other deployment config.** `uvicorn` target in `fly.toml`, `render.yaml`,
   `app.json`, `railway.json`, `Procfile`, or equivalent.

If a target is found, the chosen app object is that exact object. If the target
is a factory, call it with zero arguments.

If several explicit targets qualify, choose the one whose expanded app has the
most routes; ties are broken by the lexicographic `module:attr` string. If the
chosen target cannot be imported or cannot produce a FastAPI object, record
`NOT FOUND` for that target and fall back to the next rule.

If **no** project-owned target is found, enumerate **every FastAPI app object in
the project**, including mounted sub-apps:

- module-level `FastAPI` instances;
- zero-argument factories named `create_app`, `get_application`,
  `create_application`, `make_app`, `build_app`;
- `Mount` sub-apps reached from those apps, recursively, with their mount
  prefixes.

When several fallback apps qualify, choose the app object with the **most total
routes after expanding mounts**; ties are broken by the lexicographic
`module:attr` string. A mounted sub-app is a candidate in its own right; the
parent is chosen only if its expanded route count is larger.

## Route and pair walk

- Walk `app.routes`; for each `APIRoute`, read `route.dependant.dependencies`
  recursively.
- For a `Mount`, walk the sub-app's routes under the mount prefix.
- Exclude FastAPI built-in docs routes and non-HTTP routes.
- Record the app object chosen, the rule source (`file:line`), route count, and
  provider pairs. Do not use analyzer predictions or extractor output.

## Comparison

The original 13-app results stay primary. New results go to
`analysis/out/unseen/results_probe_amendment/`. The comparison reports strict
and loose recall/precision under two denominators: all runtime pairs, and
runtime pairs on routes the extractor matched.
