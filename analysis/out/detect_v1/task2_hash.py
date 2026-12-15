#!/usr/bin/env python3
"""Hash every production file used by Task 2, then update metadata."""
from __future__ import annotations

import csv
import hashlib
import json
import multiprocessing as mp
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "analysis" / "out" / "detect_v1"
V4 = ROOT / "corpus" / "reports_v0.4"
SOURCE = ROOT / "study_repos" / "corpus"


def worker(task: tuple[str, str]) -> tuple[str, str, str, int, str]:
    stem, rel = task
    path = SOURCE / stem / rel
    try:
        h = hashlib.sha256()
        size = 0
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                h.update(chunk)
                size += len(chunk)
        return stem, rel, h.hexdigest(), size, ""
    except OSError as exc:
        return stem, rel, "", 0, type(exc).__name__


def main() -> int:
    tasks = []
    for path in sorted(V4.glob("*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        stem = d["repo"]["name"]
        for fr in d.get("file_details", []):
            if fr.get("is_test"):
                continue
            p = Path(fr.get("path", ""))
            rel = p
            try:
                rel = p.resolve().relative_to((SOURCE / stem).resolve()).as_posix()
            except Exception:
                continue
            tasks.append((stem, rel))

    t0 = time.time()
    with mp.get_context("fork").Pool(processes=min(8, mp.cpu_count() or 1)) as pool:
        rows = pool.map(worker, tasks, chunksize=64)
    elapsed = time.time() - t0

    rows.sort(key=lambda r: (r[0], r[1]))
    with (OUT / "task2_input_hashes.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["repo", "file", "sha256", "bytes", "error"])
        for r in rows:
            w.writerow(r)

    agg = hashlib.sha256()
    errors = 0
    for stem, rel, digest, size, err in rows:
        agg.update(f"{stem}\t{rel}\t{digest}\n".encode())
        if err:
            errors += 1

    summary = {
        "mode": "every production file",
        "files": len(rows),
        "errors": errors,
        "aggregate_sha256": agg.hexdigest(),
        "elapsed_seconds": round(elapsed, 2),
        "mechanical": "yes",
    }
    (OUT / "task2_input_hash_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    meta_path = OUT / "task2_metadata.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    else:
        meta = {}
    meta["input_hash_mode"] = "every production file"
    meta["input_hash_summary"] = summary
    meta_path.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
