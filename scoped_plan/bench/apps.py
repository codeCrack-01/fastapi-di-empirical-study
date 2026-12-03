"""Benchmark apps for pattern 2 and pattern 3.

Every pair returns byte-identical JSON apart from the version string, so the
only difference between cells is where or how often the work runs.

Pattern 2 (blocking call inside ``async def``):
  p2_block   async route, ``time.sleep(D)``      -> blocks the event loop
  p2_thread  sync route,  ``time.sleep(D)``      -> worker thread
  p2_async   async route, ``await asyncio.sleep``-> non-blocking wait

Pattern 3 (heavy object built per request):
  p3_per_request  sync dependency loads the array on every request
  p3_startup      sync dependency returns a singleton loaded in the lifespan

Both pattern 3 routes are ``async def`` and both dependencies are ``def``, so
the thread hop is held constant and only the construction frequency changes.

Usage: ``python -m scoped_plan.bench.serve --version p2_block``.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path

from fastapi import Depends, FastAPI

DELAY_MS = int(os.environ.get("P2_DELAY_MS", "50"))
MODEL_PATH = Path(os.environ.get(
    "P3_MODEL_PATH", str(Path(__file__).resolve().parent / "model.npy")
))


def _payload(version: str) -> dict:
    return {"ok": True, "version": version, "delay_ms": DELAY_MS}


# ---------------------------------------------------------------- pattern 2
def build_p2(version: str) -> FastAPI:
    app = FastAPI()

    if version == "p2_block":

        @app.get("/work")
        async def work():
            time.sleep(DELAY_MS / 1000)
            return _payload(version)

    elif version == "p2_thread":

        @app.get("/work")
        def work():
            time.sleep(DELAY_MS / 1000)
            return _payload(version)

    elif version == "p2_async":

        @app.get("/work")
        async def work():
            await asyncio.sleep(DELAY_MS / 1000)
            return _payload(version)

    else:
        raise SystemExit(f"unknown pattern-2 version: {version}")

    @app.get("/health")
    async def health():
        return {"ok": True}

    return app


# ---------------------------------------------------------------- pattern 3
def _load_model() -> "object":
    import numpy as np

    return np.load(MODEL_PATH, mmap_mode=None)


def build_p3(version: str) -> FastAPI:
    app = FastAPI()

    if version == "p3_per_request":

        def get_model():
            model = _load_model()
            return model

        @app.get("/work")
        async def work(model=Depends(get_model)):
            return {"ok": True, "version": version, "size": int(model.shape[0])}

    elif version == "p3_startup":

        @app.on_event("startup")
        def load_once():
            app.state.model = _load_model()

        def get_model():
            return app.state.model

        @app.get("/work")
        async def work(model=Depends(get_model)):
            return {"ok": True, "version": version, "size": int(model.shape[0])}

    else:
        raise SystemExit(f"unknown pattern-3 version: {version}")

    @app.get("/health")
    async def health():
        return {"ok": True}

    return app


def build(version: str) -> FastAPI:
    if version.startswith("p2_"):
        return build_p2(version)
    if version.startswith("p3_"):
        return build_p3(version)
    raise SystemExit(f"unknown version: {version}")


if __name__ == "__main__":
    # quick manual check: python apps.py p2_block
    import sys

    import uvicorn

    v = sys.argv[1] if len(sys.argv) > 1 else "p2_block"
    uvicorn.run(build(v), host="127.0.0.1", port=int(os.environ.get("PORT", "8801")))
