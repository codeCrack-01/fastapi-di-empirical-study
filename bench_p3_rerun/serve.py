"""Entry point for one benchmark cell: python serve.py --version p3_startup."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apps import build  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--port", type=int, default=8801)
    args = ap.parse_args()
    uvicorn.run(build(args.version), host="127.0.0.1", port=args.port,
                log_level="warning", workers=1, access_log=False,
                timeout_graceful_shutdown=5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
