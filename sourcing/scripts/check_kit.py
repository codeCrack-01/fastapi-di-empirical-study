"""Acceptance checks for the pilot kit (protocol section 10)."""
from __future__ import annotations

import hashlib
import json
import sys

from common import SRC, read_csv
from draw_sample import canonical_ids, draw

RATER_COLS = [
    "related", "primary_theme", "secondary_themes", "performance_related",
    "sync_async_related", "lifecycle_related", "testing_related",
    "ast_expressible", "notes",
]
ALLOWED_THREAD_KEYS = {
    "thread_id", "source", "title", "body", "replies", "tags", "date",
    "fastapi_version", "body_len", "round",
}

fails: list[str] = []
warns: list[str] = []


def check(cond: bool, msg: str) -> None:
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        fails.append(msg)


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    sample = read_csv(SRC / "sample.csv")
    frames = read_csv(SRC / "frame_github.csv") + read_csv(SRC / "frame_so.csv")
    frame_ids = {r["id"] for r in frames}

    check(len(frames) > 0, f"frames non-empty ({len(frames)} eligible threads)")
    expected_rows, _ = draw()
    check([r["thread_id"] for r in sample] == [r["thread_id"] for r in expected_rows],
          "sample regenerates identically from seed 42")
    check(canonical_ids(sample) == (SRC / "ids.txt").read_text(encoding="utf-8"),
          "ids.txt matches canonical per-source draw order")

    text = (SRC / "sample.sha256").read_text(encoding="utf-8")
    ids_hash = hashlib.sha256((SRC / "ids.txt").read_bytes()).hexdigest()
    csv_hash = sha(SRC / "sample.csv")
    check(ids_hash in text, "ID-list SHA-256 recorded and current")
    check(csv_hash in text, "sample.csv SHA-256 recorded and current")

    ids = [r["thread_id"] for r in sample]
    urls = [r["url"] for r in sample]
    check(len(ids) == len(set(ids)), "no duplicate thread IDs in sample")
    check(len(urls) == len(set(urls)), "no duplicate URLs in sample")
    check(all(i in frame_ids for i in ids), "every sampled ID is in a frame")

    pilot = [r for r in sample if r["pilot"] == "1"]
    by_source = {s: sum(1 for r in pilot if r["source"] == s) for s in ("github", "stackoverflow")}
    check(len(pilot) == 60, f"pilot has 60 rows ({len(pilot)})")
    check(by_source["github"] == 30 and by_source["stackoverflow"] == 30,
          f"pilot split is 30/30 ({by_source})")
    for rnd in ("0", "1"):
        for src in ("github", "stackoverflow"):
            n = sum(1 for r in pilot if r["round"] == rnd and r["source"] == src)
            want = 10 if rnd == "0" else 20
            check(n == want, f"round {rnd} {src} has {want} threads ({n})")

    threads = [json.loads(l) for l in (SRC / "threads.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    tids = [t["thread_id"] for t in threads]
    check(len(tids) == len(set(tids)), "no duplicate threads in threads.jsonl")
    check(tids == [r["thread_id"] for r in pilot], "threads.jsonl is complete and in pilot order")
    check(all(set(t) == ALLOWED_THREAD_KEYS for t in threads), "thread records carry only blind fields")
    with_body = [t for t in threads if t["body"].strip()]
    check(len(with_body) >= 0.95 * len(pilot),
          f"at least 95% of sampled threads have a body ({len(with_body)}/{len(pilot)})")
    check(all(t["body_len"] == len(t["body"]) for t in threads), "body_len matches body")

    for name in ("A", "B"):
        rows = read_csv(SRC / f"coding_sheet_{name}.csv")
        check(len(rows) == len(pilot), f"sheet {name} has one row per pilot thread ({len(rows)})")
        check([r["thread_id"] for r in rows] == [r["thread_id"] for r in pilot],
              f"sheet {name} follows pilot order")
        blank = all(not (r.get(c) or "").strip() for r in rows for c in RATER_COLS)
        check(blank, f"sheet {name} has no pre-coded labels")

    for log_name, steps in (
        ("filter_log_github.csv", {"frame_github_total"}),
        ("filter_log_so.csv", {"frame_so_total"}),
    ):
        rows = read_csv(SRC / log_name)
        check(bool(rows) and steps <= {r["step"] for r in rows}, f"{log_name} has filter counts")

    meta = json.loads((SRC / "pilot_manifest.json").read_text(encoding="utf-8"))
    check(meta["requested"] == len(pilot), "pilot manifest requested count matches")

    print()
    if fails:
        print(f"RESULT: FAIL ({len(fails)} checks)")
        return 1
    print("RESULT: PASS (all checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
