"""Section 5: write the two blind coding sheets.

Rater columns are present but empty. No theme label, detector match,
benchmark number, or per-thread hint is written here.
"""
from __future__ import annotations

import json

from common import SRC, write_csv, log

COLS = [
    "thread_id", "round", "title", "related",
    "primary_theme", "secondary_themes",
    "performance_related", "sync_async_related", "lifecycle_related",
    "testing_related", "ast_expressible", "notes",
]


def main() -> int:
    records = [json.loads(line) for line in (SRC / "threads.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [{"thread_id": r["thread_id"], "round": r["round"], "title": r["title"]} for r in records]
    for name in ("A", "B"):
        write_csv(SRC / f"coding_sheet_{name}.csv", rows, COLS)
    log(f"coding sheets written: {len(rows)} rows each")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
