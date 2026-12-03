"""Entry point for one benchmark cell: python -m scoped_plan.bench.serve."""
from __future__ import annotations

import argparse

import uvicorn

try:
    from .apps import build
except ImportError:  # copied-standalone folder, run as `python -m serve`
    from apps import build


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--port", type=int, default=8801)
    args = ap.parse_args()
    uvicorn.run(build(args.version), host="127.0.0.1", port=args.port,
                log_level="warning", workers=1, access_log=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
