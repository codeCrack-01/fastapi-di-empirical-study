# Extractor v2 — specification

## Target

For each route defined in the repository's own code, the extractor must output
the set of dependency functions FastAPI would run for that route.

FastAPI's own `route.dependant` tree is the answer key. The runtime set includes:

- dependencies declared on route parameters;
- dependencies declared on route decorators and `add_api_route`;
- dependencies declared on `APIRouter`, `include_router`, and `FastAPI`;
- nested router/app dependencies and their transitive sub-dependencies;
- dependencies on callable classes and their `__init__`/sub-dependencies.

## Output

One record per `(route, provider)`:

- route identity: method(s), path, route file, route function;
- provider qualified name (`module.qualname`);
- provider definition file and line;
- provider kind: function, class, class instance, builtin, unresolved;
- where attached: parameter default, inline Annotated, alias Annotated,
  route decorator, add_api_route, router, include_router, app, transitive;
- unresolved flag and reason code.

The record keeps v1-readable fields and adds new fields rather than renaming
v1 fields.

## Resolution rules

1. Follow import aliases for `Depends`, `Security`, `Annotated`, `FastAPI`,
   `APIRouter`, `include_router`, and module aliases such as `fastapi as f`.
2. Follow short names for Annotated declarations across files.
3. Follow named variables inside `dependencies=[...]`.
4. Propagate router/app dependencies through nested `include_router` and
   prefixes.
5. Record routes inside factory functions returning the app.
6. Handle `fastapi.Depends(...)` and `fastapi.Security(...)`.
7. Resolve each provider's own dependencies transitively.
8. Record provider definitions at the definition site; for class instances,
   record the class's qualified name and class definition line.

## Unresolved

Do not guess. If a route/provider cannot be resolved by static reading, emit an
`UNRESOLVED` record with one reason code:

- `dynamic_route_construction`
- `getattr_or_computed_attribute`
- `conditional_mount`
- `unresolved_import`
- `unresolved_alias`
- `unresolved_variable`
- `unsupported_syntax`
- `no_route_object`

## Non-goals

- Do not run on the corpus or unseen evaluation apps.
- Do not change v1 or earlier outputs.
- Do not infer behavior from runtime; runtime is only the test answer key.

All numbers are mechanical.
