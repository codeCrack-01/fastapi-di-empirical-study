"""parity_audit.py -- per-request WORK-PARITY audit (LOCAL, in-process, no box).

Motivation: two arms can return byte-identical responses while doing different
amounts of per-request work. If one arm acquires fewer DB connections, builds
fewer objects, or makes fewer resolver calls than another, a latency/CPU
difference between them is partly a WORKLOAD difference, not a construct effect.
Tier 1's headline ("a container is free") is under suspicion for exactly this:
the S4 arms measured *cheaper than no DI at all*.

This script drives each arm for N requests in-process (httpx ASGITransport) and
counts, per request:

  conns    -- pooled DB connections ACQUIRED (core_read sync_conn/async_conn
              enter). This is the pool-checkout count.
  objects  -- instances constructed, per class defined in the app module.
              Reported per class and summed.
  resolvers-- calls the arm makes into its component-resolution mechanism:
                s1_direct    : 0 (imperative; handlers call core_read directly)
                s2_depends   : executions of the FastAPI Depends callables
                s3_middleware: middleware resolution entries (request_conn,
                               _resolve_user)
                s4_container : dependency-injector provider __call__ (user_service)
                s4_dishka    : dishka provider invocation (fallback proxy:
                               UserService method calls) 
              The definition is mechanism-specific by necessity; each arm's
              counter is named in the output so no two are silently averaged.

Reuse claim to test: the container arms hold UserService as a per-PROCESS
singleton (dependency-injector Singleton / dishka APP scope), so it is
constructed ONCE and reused across requests; no other arm constructs a
UserService at all. Whether that reuse is what makes them cheap is a separate
question from whether they do LESS DB work -- which the lease count answers.

No experiment code is modified. Every core_read patch is applied BEFORE the app
module is imported (the apps bind names with `from core_read import ...` at
import time). Each arm runs in its own subprocess.

Run:  python variants_c1c4/parity_audit.py --tier1 [--n 1000]
"""

from __future__ import annotations

import argparse
import importlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SYNCASYNC = HERE.parent
sys.path.insert(0, str(SYNCASYNC))
sys.path.insert(0, str(HERE))

TIER1_PATTERNS = ["s1_direct", "s2_depends", "s3_middleware",
                  "s4_container", "s4_dishka"]
MODELS = ["sync", "async"]

ADMIN = {"Authorization": "Bearer admin-token"}
USER = {"Authorization": "Bearer user-token"}
PROBES = [
    ("/health", {}), ("/reviews?limit=20&offset=0", {}),
    ("/reviews/search?q=Review&limit=10", {}), ("/reviews/stats", {}),
    ("/reviews/export", ADMIN), ("/users/me", USER), ("/users/admins", USER),
    ("/admin/dashboard", ADMIN), ("/admin/config", ADMIN),
    ("/reviews/1", {}), ("/reviews/1/comments", {}), ("/users/alice/audit", ADMIN),
]
OUT = HERE / "results" / "parity_audit"

CORE_AUTH_ASYNC = ["current_user", "lookup_user"]
CORE_AUTH_SYNC = ["require_role", "bearer_token"]
SERVICE_FNS = ["health_check", "list_reviews", "get_review", "search_reviews",
               "review_stats", "list_comments", "me", "list_admins",
               "export_reviews", "audit_trail", "admin_dashboard", "get_config"]


def app_module(tier: str, pattern: str, model: str) -> str:
    if tier == "tier1":
        return f"apps.{pattern}.{model}.app"
    raise SystemExit(f"unknown tier {tier}")


def child(tier: str, pattern: str, model: str, nreq: int) -> None:
    import asyncio as _a
    import inspect
    import time as _time
    from contextlib import asynccontextmanager as _acm, contextmanager as _cm

    import httpx
    import core_read

    cnt = {"conns": 0, "resolvers": 0, "resolver_detail": {}}
    obj = {"per_class_armed": {}, "per_class_total": {}}
    armed = False

    orig = {n: getattr(core_read, n) for n in
            ["sync_conn", "async_conn", "resolve"] + SERVICE_FNS
            + CORE_AUTH_ASYNC + CORE_AUTH_SYNC}

    @_cm
    def sync_conn(path=None):
        if armed:
            cnt["conns"] += 1
        with orig["sync_conn"](path) as c:
            yield c

    @_acm
    async def async_conn(path=None):
        if armed:
            cnt["conns"] += 1
        async with orig["async_conn"](path) as c:
            yield c

    core_read.sync_conn = sync_conn
    core_read.async_conn = async_conn

    for name in list(sys.modules):
        if name.startswith("apps."):
            del sys.modules[name]

    mod = importlib.import_module(app_module(tier, pattern, model))

    def nz(key):
        cnt["resolver_detail"][key] = cnt["resolver_detail"].get(key, 0) + 1
        cnt["resolvers"] += 1

    def kind_wrap(fn, key):
        """Wrap a callable while preserving generator / async-generator / async
        / sync KIND -- FastAPI and dishka detect a dependency's kind with
        inspect.isgeneratorfunction / isasyncgenfunction, so a plain wrapper
        would break resolution (observed: a generator dep's yielded conn came
        back as the generator object itself)."""
        name = getattr(fn, "__name__", "call")
        if inspect.isasyncgenfunction(fn):
            async def g(*a, **kw):
                if armed:
                    nz(key)
                async for x in fn(*a, **kw):
                    yield x
        elif inspect.isgeneratorfunction(fn):
            def g(*a, **kw):
                if armed:
                    nz(key)
                yield from fn(*a, **kw)
        elif inspect.iscoroutinefunction(fn):
            async def g(*a, **kw):
                if armed:
                    nz(key)
                return await fn(*a, **kw)
        else:
            def g(*a, **kw):
                if armed:
                    nz(key)
                return fn(*a, **kw)
        g.__name__ = name
        return g

    def instrument_resolvers():
        if pattern == "s2_depends":
            # Only SUB-dependencies are resolvers; the route's own dependant.call
            # is the endpoint, not a resolution step. A given Depends callable is
            # shared by several routes as the SAME function object, so wrap each
            # original ONCE and point every route's dependant at that one wrapper
            # (otherwise only the first route's copy would be counted).
            wrappers = {}

            def walk(dep):
                call = getattr(dep, "call", None)
                if call is not None and call not in (None,):
                    nm = getattr(call, "__name__", "dep")
                    key = id(call)
                    if key not in wrappers:
                        wrappers[key] = kind_wrap(call, nm)
                    dep.call = wrappers[key]
                for sub in getattr(dep, "dependencies", []) or []:
                    walk(sub)
            for route in getattr(mod.app, "routes", []):
                dep = getattr(route, "dependant", None)
                if dep is not None:
                    for sub in getattr(dep, "dependencies", []) or []:
                        walk(sub)
        elif pattern == "s3_middleware":
            for nm in ("request_conn", "_resolve_user"):
                f = getattr(mod, nm, None)
                if f is not None and not getattr(f, "_parity_wrapped", False):
                    w = kind_wrap(f, nm)
                    w._parity_wrapped = True
                    setattr(mod, nm, w)
        elif pattern == "s4_container":
            c = getattr(getattr(mod.app, "state", None), "container", None)
            p = getattr(c, "user_service", None) if c is not None else None
            if p is not None:
                cls = type(p)
                base = cls.__call__
                if not getattr(base, "_parity_wrapped", False):
                    def newcall(self, *a, **kw):
                        if armed and self is p:
                            nz("container.user_service()")
                        return base(self, *a, **kw)
                    newcall._parity_wrapped = True
                    try:
                        cls.__call__ = newcall
                    except Exception:  # noqa: BLE001
                        _wrap_service_methods()
            else:
                _wrap_service_methods()
        elif pattern == "s4_dishka":
            # dishka builds its container at MODULE import and captures the
            # AppProvider method then, so wrapping the class attr afterwards does
            # not intercept resolution. Report service-method calls instead as a
            # documented proxy for "component in use per request".
            _wrap_service_methods()

    def _wrap_service_methods():
        svc = getattr(mod, "UserService", None)
        for nm in ("current_user", "require_role"):
            f = getattr(svc, nm, None) if svc is not None else None
            if f is not None and not getattr(f, "_parity_wrapped", False):
                w = kind_wrap(f, f"UserService.{nm}")
                w._parity_wrapped = True
                setattr(svc, nm, w)

    classes = {name: o for name, o in vars(mod).items()
               if isinstance(o, type) and getattr(o, "__module__", None) == mod.__name__}

    def instrument_classes():
        for name, cls in classes.items():
            init = cls.__dict__.get("__init__")
            if init is not None and getattr(init, "_parity_wrapped", False):
                continue
            if init is None:
                # UserService / Container inherit object/DI __init__; count those
                # too so a per-process singleton shows up in built_total.
                def make_inherit(cname, klass):
                    def _init(self, *a, **kw):
                        obj["per_class_total"][cname] = obj["per_class_total"].get(cname, 0) + 1
                        if armed:
                            obj["per_class_armed"][cname] = obj["per_class_armed"].get(cname, 0) + 1
                        return super(klass, self).__init__(*a, **kw)
                    _init._parity_wrapped = True
                    return _init
                cls.__init__ = make_inherit(name, cls)
                continue
            base = init

            def make(cname, orig_init):
                def _init(self, *a, **kw):
                    obj["per_class_total"][cname] = obj["per_class_total"].get(cname, 0) + 1
                    if armed:
                        obj["per_class_armed"][cname] = obj["per_class_armed"].get(cname, 0) + 1
                    return orig_init(self, *a, **kw)
                _init._parity_wrapped = True
                return _init
            cls.__init__ = make(name, base)

    instrument_classes()  # records startup-time constructions too (armed=False)

    async def run():
        async with mod.app.router.lifespan_context(mod.app):
            instrument_classes()       # catch classes defined/bound in lifespan
            instrument_resolvers()     # container exists only after lifespan
            transport = httpx.ASGITransport(app=mod.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
                # warm one request (lazy singleton construction, import warmup)
                await c.get(PROBES[0][0], headers=PROBES[0][1])
                t0 = _time.process_time()
                for i in range(nreq):
                    path, headers = PROBES[i % len(PROBES)]
                    nonlocal armed
                    armed = True
                    r = await c.get(path, headers=headers)
                    armed = False
                    if r.status_code >= 500:
                        raise SystemExit(f"{pattern}.{model} {path} -> {r.status_code}")
                cpu = _time.process_time() - t0
        return cpu / nreq

    cpu_per_req = _a.run(run())

    out = {
        "pattern": pattern, "model": model, "nreq": nreq,
        "conns": cnt["conns"], "conns_per_req": cnt["conns"] / nreq,
        "resolvers": cnt["resolvers"], "resolvers_per_req": cnt["resolvers"] / nreq,
        "resolver_detail": cnt["resolver_detail"],
        "objects_per_class_per_req": {k: v / nreq for k, v in obj["per_class_armed"].items()},
        "objects_built_total": obj["per_class_total"],
        "objects_per_req": sum(obj["per_class_armed"].values()) / nreq,
        "cpu_us_per_req": cpu_per_req * 1e6,
    }
    print("AUDIT " + json.dumps(out))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{pattern}.{model}.json").write_text(json.dumps(out, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier1", action="store_true")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--child", nargs=3, metavar=("PATTERN", "MODEL", "N"))
    args = ap.parse_args()

    if args.child:
        child("tier1", args.child[0], args.child[1], int(args.child[2]))
        return 0

    if not args.tier1:
        ap.error("choose --tier1")

    OUT.mkdir(parents=True, exist_ok=True)
    rows = {}
    for pattern in TIER1_PATTERNS:
        for model in MODELS:
            r = subprocess.run(
                [sys.executable, __file__, "--child", pattern, model, str(args.n)],
                capture_output=True, text=True, cwd=SYNCASYNC)
            line = [l for l in r.stdout.splitlines() if l.startswith("AUDIT ")]
            if r.returncode != 0 or not line:
                print(f"FAIL {pattern}.{model}\n{r.stdout}\n{r.stderr}")
                return 1
            rows[f"{pattern}/{model}"] = json.loads(line[0][6:])

    print(f"\nPer-request work counts (N={args.n} requests, 12-route cycle)\n")
    hdr = (f"{'arm':22s}{'conns/req':>10s}{'objects':>10s}{'resolvers/req':>14s}"
           f"{'cpu us/req':>12s}   resolver detail")
    print(hdr)
    print("-" * (len(hdr) + 20))
    for k, v in rows.items():
        detail = ", ".join(f"{a}={b}" for a, b in v["resolver_detail"].items()) or "-"
        print(f"{k:22s}{v['conns_per_req']:10.3f}{v['objects_per_req']:10.3f}"
              f"{v['resolvers_per_req']:14.3f}{v['cpu_us_per_req']:12.1f}   {detail}")
    print("\nobjects constructed per request, by class:")
    for k, v in rows.items():
        oc = {a: round(b, 4) for a, b in v["objects_per_class_per_req"].items()}
        print(f"  {k:22s}{oc}")

    print("\n" + "=" * 78)
    print("REUSE  (objects constructed over the WHOLE process, incl. startup/lazy)")
    print("=" * 78)
    for k, v in rows.items():
        print(f"  {k:22s} built_total={v['objects_built_total']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
