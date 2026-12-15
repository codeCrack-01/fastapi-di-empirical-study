#!/usr/bin/env python3
"""Create (or check) the pattern-3 object and report what it costs to load.

The object stands in for an embedding table or a small model: a float32
``arange`` array on disk. ``np.save`` of the same array is deterministic, so
the same --mb gives the same bytes and SHA-256 on every host (100 MiB:
sha256 64d8bf...aea5, as in scoped_results/).

  python prepare.py --mb 100            # write model.npy and time 5 loads
  python prepare.py --mb 100 --check    # exit 1 unless model.npy is exactly that

Pass the same file to the runner with ``P3_MODEL_PATH`` (default: model.npy
next to this script).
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


def matches(path: Path, n: int) -> str:
    """Empty string if the file is the expected array, else the reason."""
    try:
        arr = np.load(path, mmap_mode="r")
    except Exception as e:  # noqa: BLE001
        return f"unreadable: {e}"
    if arr.dtype != np.float32 or arr.shape != (n,):
        return f"shape {arr.shape} dtype {arr.dtype}, expected ({n},) float32"
    step = 1 << 22
    for i in range(0, n, step):
        if not np.array_equal(arr[i:i + step], np.arange(i, min(i + step, n), dtype=np.float32)):
            return f"content differs near element {i}"
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mb", type=int, default=100)
    ap.add_argument("--out", type=Path, default=HERE / "model.npy")
    ap.add_argument("--loads", type=int, default=5)
    ap.add_argument("--check", action="store_true",
                    help="verify an existing file instead of writing one")
    args = ap.parse_args()
    if args.mb <= 0:
        raise SystemExit("--mb must be positive")

    n = (args.mb * 1024 * 1024) // 4
    if args.check:
        if not args.out.is_file():
            print(f"missing: {args.out}")
            return 1
        why = matches(args.out, n)
        if why:
            print(f"model {args.out} does not match {args.mb} MiB: {why}")
            return 1
    else:
        tmp = args.out.with_name(args.out.name + ".tmp.npy")
        np.save(tmp, np.arange(n, dtype=np.float32))
        with open(tmp, "rb") as fh:
            os.fsync(fh.fileno())
        tmp.replace(args.out)  # never leave a half-written model behind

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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
