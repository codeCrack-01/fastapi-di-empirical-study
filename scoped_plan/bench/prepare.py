#!/usr/bin/env python3
"""Create the pattern-3 object and report what it costs to load.

The object stands in for an embedding table or a small model: a fixed-size
float32 array on disk. Run this once on the benchmark host, because load time is
a property of that machine's disk and memory, not of this repository.

  python prepare.py                 # default 50 MB
  python prepare.py --mb 100        # if 50 MB is too cheap to matter

Then pass the same file to the runner with ``P3_MODEL_PATH`` (the default is
``model.npy`` next to this script, which is what this writes).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mb", type=int, default=50)
    ap.add_argument("--out", type=Path, default=HERE / "model.npy")
    ap.add_argument("--loads", type=int, default=5)
    args = ap.parse_args()

    n = (args.mb * 1024 * 1024) // 4
    arr = np.arange(n, dtype=np.float32)
    np.save(args.out, arr)

    loads = []
    for _ in range(args.loads):
        t0 = time.perf_counter()
        loaded = np.load(args.out)
        loads.append((time.perf_counter() - t0) * 1000)
        del loaded

    print(f"file      {args.out}")
    print(f"bytes     {args.out.stat().st_size}")
    print(f"sha256    {sha256(args.out)}")
    print(f"elements  {n}")
    print("load ms   " + ", ".join(f"{x:.1f}" for x in loads))
    print(f"median    {sorted(loads)[len(loads) // 2]:.1f} ms")
    print("\nKeep this file on the benchmark host and pass it as P3_MODEL_PATH.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
