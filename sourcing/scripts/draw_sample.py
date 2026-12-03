"""Section 4: draw the seeded sample and hash the frozen ID list.

The full list (150 per source) is drawn and hashed now; the pilot is the
first 30 per source, with the first 10 per source marked Round 0 and the
next 20 per source marked Round 1. Nothing is redrawn after the hash is
written.
"""
from __future__ import annotations

import json
import platform
import random
import subprocess
from datetime import datetime, timezone

from common import (
    FULL_PER_SOURCE, PILOT_PER_SOURCE, ROUND0_PER_SOURCE, SEED, SRC,
    read_csv, sha256_text, write_csv, log,
)

COLS = ["source", "draw_index", "thread_id", "url", "title", "created", "pilot", "round"]


def load_frames() -> dict[str, list[dict]]:
    out = {}
    for source, path in (("github_discussion", SRC / "frame_github.csv"), ("stackoverflow", SRC / "frame_so.csv")):
        out[source] = read_csv(path)
    # GitHub issues live in the same frame file as discussions; split by source value.
    gh = read_csv(SRC / "frame_github.csv")
    out["github_discussion"] = [r for r in gh if r["source"] == "github_discussion"]
    out["github_issue"] = [r for r in gh if r["source"] == "github_issue"]
    return out


def draw() -> tuple[list[dict], dict]:
    frames = load_frames()
    # One "source" for sampling is a platform: GitHub (discussions + issues) and SO.
    platforms = {
        "github": frames["github_discussion"] + frames["github_issue"],
        "stackoverflow": frames["stackoverflow"],
    }
    rows: list[dict] = []
    meta = {"seed": SEED, "python": platform.python_version(), "frames": {}, "drawn": {}}
    for platform_name, items in platforms.items():
        population = sorted(items, key=lambda r: r["id"])
        meta["frames"][platform_name] = len(population)
        k = min(FULL_PER_SOURCE, len(population))
        picked = random.Random(SEED).sample(population, k)
        meta["drawn"][platform_name] = k
        for idx, row in enumerate(picked):
            rows.append({
                "source": platform_name, "draw_index": idx, "thread_id": row["id"],
                "url": row["url"], "title": row["title"], "created": row["created"],
                "pilot": 1 if idx < PILOT_PER_SOURCE else 0,
                "round": (0 if idx < ROUND0_PER_SOURCE else 1) if idx < PILOT_PER_SOURCE else "",
            })
    # Interleave by draw index so the first 60 rows are 30 per platform.
    rows.sort(key=lambda r: (r["draw_index"], r["source"]))
    return rows, meta


def canonical_ids(rows: list[dict]) -> str:
    ordered = sorted(rows, key=lambda r: (r["source"], int(r["draw_index"])))
    return "".join(f"{r['source']}\t{r['thread_id']}\n" for r in ordered)


def main() -> int:
    rows, meta = draw()
    write_csv(SRC / "sample.csv", rows, COLS)
    ids = canonical_ids(rows)
    (SRC / "ids.txt").write_text(ids, encoding="utf-8")
    sample_bytes = (SRC / "sample.csv").read_bytes()
    ids_hash = sha256_text(ids)
    csv_hash = sha256_text(sample_bytes.decode("utf-8"))
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    (SRC / "sample.sha256").write_text(
        "# canonical ID list: source<TAB>thread_id, per-source draw order, UTF-8 LF\n"
        f"{ids_hash}  ids.txt\n"
        "# sample.csv\n"
        f"{csv_hash}  sample.csv\n"
        f"# generated {stamp}\n"
        f"# seed {SEED}\n"
        f"# frames {json.dumps(meta['frames'], sort_keys=True)}\n"
        f"# drawn {json.dumps(meta['drawn'], sort_keys=True)}\n",
        encoding="utf-8",
    )
    meta.update({"generated": stamp, "ids_sha256": ids_hash, "sample_csv_sha256": csv_hash,
                 "pilot_rows": sum(1 for r in rows if r["pilot"] == 1),
                 "round_rows": {str(k): sum(1 for r in rows if r["round"] == k) for k in (0, 1)}})
    (SRC / "sample_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    log(f"sample rows {len(rows)}; pilot {meta['pilot_rows']}; ids {ids_hash[:16]}")
    print(json.dumps(meta, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
