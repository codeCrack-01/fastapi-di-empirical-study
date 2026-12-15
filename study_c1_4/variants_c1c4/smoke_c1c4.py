"""smoke_c1c4.py -- functional-equivalence gate for the c1-c4 variant apps.

Same two hard assertions as the Tier-1 gate, retargeted at
variants_c1c4/apps_c1c4:

  1. SURFACE: exactly the 12 read routes, no write method, 405 on write methods
     of read paths, 404 on the nine removed write-only paths.
  2. IDENTITY: byte-identical (status, body) across all NINE apps, including the
     bare-token and no-credential 401 probes.

Also probes the C2 guard explicitly: c2_security declares
Security(HTTPBearer(auto_error=False)), and with auto_error=False a missing
credential is NOT a 401 from the guard -- it must fall through to
current_user()/require_role() so the response matches every other arm. The
identity check covers this, but any divergence is called out per path.

Run:  python variants_c1c4/smoke_c1c4.py
"""

from __future__ import annotations

import asyncio
import hashlib
import importlib
import json
import sys
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent          # variants_c1c4/
SYNCASYNC = HERE.parent
sys.path.insert(0, str(SYNCASYNC))
sys.path.insert(0, str(HERE))

import smoke as t1  # noqa: E402  (Tier-1 probe definitions, reused verbatim)
import gen_c1c4  # noqa: E402

ARMS = gen_c1c4.ARMS
OUT = HERE / "results" / "smoke_c1c4.json"


@asynccontextmanager
async def load_app(pattern: str, model: str):
    mod = importlib.import_module(
        f"variants_c1c4.apps_c1c4.{pattern}.{model}.app")
    app = mod.app
    async with app.router.lifespan_context(app):
        yield app


# c2 is the only arm whose guard could change a status; probe it explicitly.
BAD = {"Authorization": "Bearer definitely-not-a-token"}


async def probe_c2_guard(app) -> dict:
    return {
        "no_creds:/users/me": await t1.probe(app, "/users/me", 401, {}),
        "bad_token:/users/me": await t1.probe(app, "/users/me", 401, BAD),
        "no_creds:/admin/config": await t1.probe(app, "/admin/config", 401, {}),
    }


async def main() -> int:
    print("=" * 74)
    print("ReviewGate-R c1-c4  functional equivalence smoke")
    print("=" * 74)

    per_arm: dict[str, dict] = {}
    guard: dict[str, dict] = {}
    failures: list[str] = []

    async with AsyncExitStack() as stack:
        for pattern, model in ARMS:
            name = f"{pattern}/{model}"
            try:
                app = await stack.enter_async_context(load_app(pattern, model))
            except Exception as exc:
                failures.append(f"{name}: FAILED TO LOAD: {type(exc).__name__}: {exc}")
                print(f"  {name:24s} LOAD FAILED  {type(exc).__name__}: {exc}")
                continue

            errs = await t1.check_surface(pattern, model, app)
            errs += await t1.check_405(app)
            per_arm[name] = await t1.collect(pattern, model, app)
            if pattern == "c2_security":
                guard[name] = await probe_c2_guard(app)

            if errs:
                failures += [f"{name}: {e}" for e in errs]
                print(f"  {name:24s} {len(per_arm[name])} probes  FAIL")
                for e in errs:
                    print(f"      - {e}")
            else:
                print(f"  {name:24s} {len(per_arm[name])} probes  surface+read-only ok")

    print("-" * 74)
    if per_arm:
        ref_name = next(iter(per_arm))
        ref = per_arm[ref_name]
        print(f"identity vs {ref_name}:")
        for name, got in per_arm.items():
            if name == ref_name:
                continue
            diffs = []
            for key, want in ref.items():
                have = got.get(key)
                if have is None:
                    diffs.append(f"{key}: MISSING")
                elif have[0] != want[0]:
                    diffs.append(f"{key}: status {have[0]} != {want[0]}")
                elif have[1] != want[1]:
                    diffs.append(f"{key}: body differs")
            if diffs:
                failures += [f"{name}: {d}" for d in diffs]
                print(f"  {name:24s} {len(diffs)} DIFFS")
                for d in diffs:
                    print(f"      - {d}")
            else:
                print(f"  {name:24s} identical on all {len(ref)} probes")

    print("-" * 74)
    print("C2 guard probes (Security(HTTPBearer(auto_error=False))):")
    for name, res in guard.items():
        for k, (s, _b) in res.items():
            mark = "ok" if s == 401 else "UNEXPECTED"
            print(f"  {name:24s} {k:26s} -> {s}  {mark}")
            if s != 401:
                failures.append(f"{name}: {k} -> {s}, expected 401")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "arms": {
            k: {p: {"status": s, "body_sha256": hashlib.sha256(b.encode()).hexdigest()[:16]}
                for p, (s, b) in v.items()}
            for k, v in per_arm.items()
        },
        "c2_guard": {k: {p: s for p, (s, _b) in v.items()} for k, v in guard.items()},
        "failures": failures,
        "passed": not failures,
    }, indent=2))

    print("-" * 74)
    if failures:
        print(f"SMOKE FAILED: {len(failures)} problem(s)")
        return 1
    print(f"SMOKE PASSED: {len(ARMS)} apps, "
          f"{len(per_arm[next(iter(per_arm))])} probes each, identical")
    print(f"written {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
