"""Section 3-4: build the Stack Overflow sampling frame.

Frame: questions tagged fastapi created 2019-01-01..2026-11-30 whose title
or body matches the protocol regex, after bot / short-body / non-English /
duplicate exclusions. Score, answers and reputation are not filters.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone

import requests

from common import (
    MATCH_RE, RAW, SRC, WINDOW_END_DATE, WINDOW_START_DATE,
    body_fingerprint, html_to_text, is_bot, is_non_english, load_stackexchange_key, log,
    normalise_url, utc_from_epoch, write_csv, write_json,
)

API = "https://api.stackexchange.com/2.3"
RAW_SO = RAW / "so"
COUNTS: dict[str, int] = {}


def bump(step: str, n: int = 1) -> None:
    COUNTS[step] = COUNTS.get(step, 0) + n


def year_slices() -> list[tuple[int, int, str]]:
    """Keyless API: page > 25 is rejected, so each slice stays under 2,500 rows."""
    out = []
    start = datetime.fromisoformat(WINDOW_START_DATE)
    end = datetime.fromisoformat(WINDOW_END_DATE)
    for year in range(start.year, end.year + 1):
        lo = max(datetime(year, 1, 1), start)
        hi = min(datetime(year, 12, 31, 23, 59, 59), end.replace(hour=23, minute=59, second=59))
        out.append((int(lo.replace(tzinfo=timezone.utc).timestamp()),
                    int(hi.replace(tzinfo=timezone.utc).timestamp()), str(year)))
    return out


def fetch_questions() -> list[dict]:
    RAW_SO.mkdir(parents=True, exist_ok=True)
    api_key = load_stackexchange_key()
    log(f"SO retrieval mode: {'keyed API' if api_key else 'keyless API (year slices)'}")
    items: list[dict] = []
    for fromdate, todate, label in year_slices():
        page = 1
        while True:
            cache = RAW_SO / f"questions_{label}_page_{page:03d}.json"
            if cache.exists():
                payload = json.loads(cache.read_text(encoding="utf-8"))
            else:
                params = {
                    "site": "stackoverflow",
                    "tagged": "fastapi",
                    "fromdate": fromdate,
                    "todate": todate,
                    "sort": "creation",
                    "order": "asc",
                    "page": page,
                    "pagesize": 100,
                    "filter": "withbody",
                }
                if api_key:
                    params["key"] = api_key
                resp = requests.get(API + "/questions", params=params, timeout=90)
                if resp.status_code != 200:
                    raise RuntimeError(f"SO {label} page {page}: {resp.status_code} {resp.text[:400]}")
                payload = resp.json()
                if "backoff" in payload:
                    log(f"SO backoff {payload['backoff']}s on {label} page {page}")
                    time.sleep(int(payload["backoff"]) + 1)
                if "error_id" in payload:
                    raise RuntimeError(f"SO error {label} page {page}: {payload}")
                write_json(cache, payload)
                time.sleep(0.3)
            batch = payload.get("items", [])
            items.extend(batch)
            log(f"SO {label} page {page}: +{len(batch)} (running {len(items)}, quota_left={payload.get('quota_remaining')})")
            if not payload.get("has_more"):
                break
            if int(payload.get("quota_remaining", 999)) < 3:
                raise SystemExit("SO quota nearly exhausted; rerun after quota reset")
            page += 1
            if page > 25 and not api_key:
                raise SystemExit(f"SO slice {label} exceeded keyless page limit; split it further")
    bump("so_fetched", len(items))
    return items


def main() -> int:
    questions = fetch_questions()
    frame: list[dict] = []
    seen_urls: set[str] = set()
    seen_prints: set[str] = set()
    matched = 0

    for q in questions:
        body_html = q.get("body") or ""
        body = html_to_text(body_html)
        title = q.get("title") or ""
        m = MATCH_RE.search(title)
        matched_field = "title" if m else ("body" if MATCH_RE.search(body) else "")
        if not matched_field:
            continue
        matched += 1
        owner = q.get("owner") or {}
        author = owner.get("display_name", "")
        if is_bot(author) or author.lower() in {"community"}:
            bump("excluded_bot")
            continue
        if len(body.strip()) < 50:
            bump("excluded_short_body")
            continue
        non_en, lang, prob = is_non_english(title + "\n" + body)
        if non_en:
            bump("excluded_non_english")
            log(f"non-English SO {q['question_id']} lang={lang} p={prob:.2f}")
            continue
        url = normalise_url(q.get("link", ""))
        fp = body_fingerprint(title, body)
        if url in seen_urls or fp in seen_prints:
            bump("excluded_duplicate")
            continue
        seen_urls.add(url)
        seen_prints.add(fp)
        frame.append({
            "source": "stackoverflow", "kind": "question", "id": f"so:{q['question_id']}",
            "url": q.get("link", ""), "created": utc_from_epoch(q.get("creation_date"))[:10],
            "title": title, "author": author, "body_len": len(body),
            "matched_field": matched_field, "tags": ";".join(q.get("tags", [])),
            "score": q.get("score", ""), "answer_count": q.get("answer_count", ""),
        })

    bump("so_matched", matched)
    bump("frame_so_total", len(frame))
    cols = ["source", "kind", "id", "url", "created", "title", "author", "body_len",
            "matched_field", "tags", "score", "answer_count"]
    write_csv(SRC / "frame_so.csv", sorted(frame, key=lambda r: (r["created"], r["id"])), cols)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_csv(SRC / "filter_log_so.csv",
              [{"step": k, "count": v, "at": stamp} for k, v in sorted(COUNTS.items())],
              ["step", "count", "at"])
    log(f"frame_so rows: {len(frame)}")
    print(json.dumps(COUNTS, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
