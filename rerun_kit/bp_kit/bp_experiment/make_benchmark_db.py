#!/usr/bin/env python3
"""make_benchmark_db.py — build the read-only ReviewGate-R database the BP kit needs.

The two shipped zip files never contained `results/reviewgate_ro.db`, so both
sync apps died at startup with "read-only benchmark database missing". This
generator produces a deterministic, self-contained fixture with the exact
schema/tokens the shared read layer (core_read.py) queries.

Usage:
  python make_benchmark_db.py --out results/reviewgate_ro.db
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path

STATUSES = ["approved", "flagged", "pending", "deleted"]
ROLES = ["user", "editor", "admin"]
TOKENS = {"admin-token": "admin", "editor-token": "editor", "user-token": "user"}


def build(out: Path, reviews: int, comments: int, users: int, seed: int) -> None:
    rng = random.Random(seed)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    conn = sqlite3.connect(str(out))
    try:
        conn.executescript(
            """
            PRAGMA journal_mode=DELETE;
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                email TEXT NOT NULL,
                role TEXT NOT NULL,
                auth_token TEXT NOT NULL UNIQUE,
                suspended INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE reviews (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                author TEXT NOT NULL,
                status TEXT NOT NULL,
                rating INTEGER NOT NULL,
                votes INTEGER NOT NULL
            );
            CREATE TABLE comments (
                id INTEGER PRIMARY KEY,
                review_id INTEGER NOT NULL,
                author TEXT NOT NULL,
                body TEXT NOT NULL
            );
            CREATE TABLE audit (
                id INTEGER PRIMARY KEY,
                actor TEXT NOT NULL,
                action TEXT NOT NULL
            );
            CREATE TABLE config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE INDEX idx_reviews_status ON reviews(status);
            CREATE INDEX idx_comments_review ON comments(review_id);
            CREATE INDEX idx_audit_actor ON audit(actor);
            """
        )

        user_rows = []
        for i in range(1, users + 1):
            token = list(TOKENS)[(i - 1) % len(TOKENS)] if i <= len(TOKENS) else f"token-{i}"
            role = TOKENS.get(token, ROLES[(i - 1) % len(ROLES)])
            user_rows.append((i, f"user{i}", f"user{i}@example.test", role, token, 0))
        conn.executemany("INSERT INTO users VALUES (?,?,?,?,?,?)", user_rows)

        review_rows = []
        for i in range(1, reviews + 1):
            review_rows.append((
                i,
                f"Review {i}: performance notes",
                "A deterministic benchmark review body used by the read-only workload.",
                f"user{rng.randint(1, users)}",
                rng.choice(STATUSES),
                rng.randint(1, 5),
                rng.randint(0, 500),
            ))
        conn.executemany("INSERT INTO reviews VALUES (?,?,?,?,?,?,?)", review_rows)

        comment_rows = [
            (i, rng.randint(1, reviews), f"user{rng.randint(1, users)}", f"comment {i}")
            for i in range(1, comments + 1)
        ]
        conn.executemany("INSERT INTO comments VALUES (?,?,?,?)", comment_rows)

        conn.executemany(
            "INSERT INTO audit VALUES (?,?,?)",
            [(i, f"user{(i % users) + 1}", "read") for i in range(1, 101)],
        )
        conn.executemany(
            "INSERT INTO config VALUES (?,?)",
            [("mode", "read-only"), ("fixture", "generated"), ("seed", str(seed))],
        )
        conn.commit()
    finally:
        conn.close()
    # SQLite itself opens this with mode=ro; the chmod is a second guard.
    out.chmod(0o444)
    print(f"Created {out} ({reviews} reviews, {comments} comments, {users} users)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "results" / "reviewgate_ro.db"))
    ap.add_argument("--reviews", type=int, default=1000)
    ap.add_argument("--comments", type=int, default=2000)
    ap.add_argument("--users", type=int, default=20)
    ap.add_argument("--seed", type=int, default=20261123)
    args = ap.parse_args()
    build(Path(args.out), args.reviews, args.comments, args.users, args.seed)


if __name__ == "__main__":
    main()
