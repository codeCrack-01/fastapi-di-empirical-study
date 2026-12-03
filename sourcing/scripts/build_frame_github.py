"""Section 3-4: build the GitHub sampling frame.

Frame: Discussions in the Questions category plus Issues in
fastapi/fastapi, created 2019-01-01..2026-11-30, whose title or first post
matches the protocol regex, after bot / short-body / non-English / duplicate
exclusions.

Amendment A1: fastapi/fastapi has no General discussion category (verified
2026-12-03); Questions is used. Recorded in sourcing/README.md.
"""
from __future__ import annotations

import calendar
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from common import (
    MATCH_RE, RAW, SRC, WINDOW_END_DATE, WINDOW_START_DATE,
    body_fingerprint, is_bot, is_non_english, load_github_token, log,
    markdown_to_text, normalise_url, write_csv, write_json,
)

OWNER, NAME = "fastapi", "fastapi"
API = "https://api.github.com"
GRAPHQL = API + "/graphql"
UA = {"User-Agent": "rq2-sourcing-kit/1.0", "Accept": "application/vnd.github+json"}
RAW_GH = RAW / "github"
COUNTS: dict[str, int] = {}


def bump(step: str, n: int = 1) -> None:
    COUNTS[step] = COUNTS.get(step, 0) + n


class GitHub:
    def __init__(self, token: str):
        self.s = requests.Session()
        self.s.headers.update(UA)
        self.s.headers["Authorization"] = f"Bearer {token}"

    def _wait(self, resp: requests.Response) -> None:
        remaining = resp.headers.get("x-ratelimit-remaining")
        reset = resp.headers.get("x-ratelimit-reset")
        if remaining is not None and int(remaining) < 5 and reset:
            wait = int(reset) - int(time.time()) + 2
            log(f"rate limit low ({remaining}); sleeping {wait}s")
            time.sleep(max(wait, 0))

    def gql(self, query: str, variables: dict | None = None) -> dict:
        for attempt in range(6):
            resp = self.s.post(GRAPHQL, json={"query": query, "variables": variables or {}}, timeout=90)
            if resp.status_code in (502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            if resp.status_code == 403 or resp.status_code == 429:
                self._wait(resp)
                time.sleep(2 ** attempt)
                continue
            resp.raise_for_status()
            payload = resp.json()
            if payload.get("errors"):
                kinds = {e.get("type") for e in payload["errors"]}
                if "RATE_LIMITED" in kinds:
                    self._wait(resp)
                    time.sleep(30)
                    continue
                raise RuntimeError(json.dumps(payload["errors"])[:800])
            self._wait(resp)
            return payload["data"]
        raise RuntimeError("GraphQL failed after retries")

    def rest(self, path: str, params: dict | None = None) -> requests.Response:
        for attempt in range(6):
            resp = self.s.get(API + path, params=params or {}, timeout=90)
            if resp.status_code in (502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            if resp.status_code in (403, 429):
                self._wait(resp)
                time.sleep(2 ** attempt)
                continue
            return resp
        raise RuntimeError(f"REST failed: {path}")


def fetch_categories(gh: GitHub) -> dict[str, str]:
    data = gh.gql(
        'query{repository(owner:"%s",name:"%s"){discussionCategories(first:25){nodes{id name}}}}' % (OWNER, NAME)
    )
    cats = {n["name"]: n["id"] for n in data["repository"]["discussionCategories"]["nodes"]}
    log(f"github categories: {sorted(cats)}")
    return cats


DISC_QUERY = """
query($categoryId: ID!, $cursor: String) {
  repository(owner: "%s", name: "%s") {
    discussions(first: 100, after: $cursor, categoryId: $categoryId,
                orderBy: {field: CREATED_AT, direction: ASC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { number title url createdAt body author { login __typename } category { name } }
    }
  }
}
""" % (OWNER, NAME)


def fetch_discussions(gh: GitHub, category_id: str) -> list[dict]:
    page_dir = RAW_GH / "discussions"
    page_dir.mkdir(parents=True, exist_ok=True)
    nodes: list[dict] = []
    cursor = None
    page = 1
    total = None
    while True:
        cache = page_dir / f"page_{page:04d}.json"
        if cache.exists():
            payload = json.loads(cache.read_text(encoding="utf-8"))
        else:
            payload = gh.gql(DISC_QUERY, {"categoryId": category_id, "cursor": cursor})
            write_json(cache, payload)
            time.sleep(0.05)
        block = payload["repository"]["discussions"]
        if total is None:
            total = block.get("totalCount")
            log(f"discussions totalCount in Questions: {total}")
        nodes.extend(block["nodes"])
        log(f"discussions page {page}: +{len(block['nodes'])} (running {len(nodes)})")
        if not block["pageInfo"]["hasNextPage"]:
            break
        cursor = block["pageInfo"]["endCursor"]
        page += 1
    bump("discussions_fetched", len(nodes))
    return nodes


def month_slices() -> list[tuple[str, str]]:
    out = []
    start = datetime.fromisoformat(WINDOW_START_DATE).date()
    end = datetime.fromisoformat(WINDOW_END_DATE).date()
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        first = datetime(y, m, 1)
        last = datetime(y, m, calendar.monthrange(y, m)[1])
        lo = max(first.date(), start).isoformat()
        hi = min(last.date(), end).isoformat()
        out.append((lo, hi))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def fetch_issues(gh: GitHub) -> list[dict]:
    raw_dir = RAW_GH / "issues"
    raw_dir.mkdir(parents=True, exist_ok=True)
    items: list[dict] = []
    for lo, hi in month_slices():
        cache = raw_dir / f"{lo[:7]}.json"
        if cache.exists():
            payload = json.loads(cache.read_text(encoding="utf-8"))
        else:
            q = f"repo:{OWNER}/{NAME} is:issue created:{lo}..{hi}"
            payload = {"query": q, "items": []}
            page = 1
            while True:
                resp = gh.rest("/search/issues", {"q": q, "per_page": 100, "page": page, "sort": "created", "order": "asc"})
                if resp.status_code != 200:
                    raise RuntimeError(f"issue search {lo} page {page}: {resp.status_code} {resp.text[:300]}")
                body = resp.json()
                payload["total_count"] = body.get("total_count")
                payload["items"].extend(body.get("items", []))
                if len(body.get("items", [])) < 100 or page * 100 >= body.get("total_count", 0):
                    break
                page += 1
            write_json(cache, payload)
            time.sleep(2.2)  # 30 search requests/minute
        items.extend(payload["items"])
        log(f"issues {lo[:7]}: total={payload.get('total_count')} fetched={len(payload['items'])} (running {len(items)})")
    bump("issues_fetched", len(items))
    return items


def in_window(iso: str) -> bool:
    if not iso:
        return False
    return WINDOW_START_DATE <= iso[:10] <= WINDOW_END_DATE


def main() -> int:
    token = load_github_token()
    gh = GitHub(token)
    cats = fetch_categories(gh)
    if "Questions" not in cats:
        raise SystemExit("Questions category missing")

    frame: list[dict] = []
    seen_urls: set[str] = set()
    seen_prints: set[str] = set()

    # ---- Discussions ----
    discussions = fetch_discussions(gh, cats["Questions"])
    bump("discussions_in_window", sum(1 for d in discussions if in_window(d["createdAt"])))
    matched = 0
    for d in discussions:
        if not in_window(d["createdAt"]):
            continue
        body = markdown_to_text(d.get("body"))
        title = d.get("title") or ""
        m = MATCH_RE.search(title)
        matched_field = "title" if m else ("body" if MATCH_RE.search(body) else "")
        if not matched_field:
            continue
        matched += 1
        author = (d.get("author") or {}).get("login", "")
        typename = (d.get("author") or {}).get("__typename", "")
        if is_bot(author, typename):
            bump("excluded_bot")
            continue
        if len(body.strip()) < 50:
            bump("excluded_short_body")
            continue
        non_en, lang, prob = is_non_english(title + "\n" + body)
        if non_en:
            bump("excluded_non_english")
            log(f"non-English discussion #{d['number']} lang={lang} p={prob:.2f}")
            continue
        url = normalise_url(d["url"])
        fp = body_fingerprint(title, body)
        if url in seen_urls or fp in seen_prints:
            bump("excluded_duplicate")
            continue
        seen_urls.add(url)
        seen_prints.add(fp)
        frame.append({
            "source": "github_discussion", "kind": "discussion", "id": f"ghd:{d['number']}",
            "url": d["url"], "created": d["createdAt"][:10], "title": title,
            "author": author, "body_len": len(body), "matched_field": matched_field,
            "category": "Questions",
        })
    bump("discussions_matched", matched)

    # ---- Issues ----
    issues = fetch_issues(gh)
    bump("issues_in_window", sum(1 for i in issues if in_window(i.get("created_at", ""))))
    matched = 0
    for it in issues:
        if not in_window(it.get("created_at", "")):
            continue
        if it.get("pull_request"):
            continue
        body = markdown_to_text(it.get("body"))
        title = it.get("title") or ""
        m = MATCH_RE.search(title)
        matched_field = "title" if m else ("body" if MATCH_RE.search(body) else "")
        if not matched_field:
            continue
        matched += 1
        user = it.get("user") or {}
        author = user.get("login", "")
        if is_bot(author, user.get("type")):
            bump("excluded_bot")
            continue
        if len(body.strip()) < 50:
            bump("excluded_short_body")
            continue
        non_en, lang, prob = is_non_english(title + "\n" + body)
        if non_en:
            bump("excluded_non_english")
            log(f"non-English issue #{it['number']} lang={lang} p={prob:.2f}")
            continue
        url = normalise_url(it["html_url"])
        fp = body_fingerprint(title, body)
        if url in seen_urls or fp in seen_prints:
            bump("excluded_duplicate")
            continue
        # Converted issues redirect to a discussion; check only matched issues.
        final = url
        try:
            resp = requests.get(it["html_url"], allow_redirects=True, timeout=30, headers={"User-Agent": "rq2-sourcing-kit/1.0"})
            final = normalise_url(resp.url)
            time.sleep(0.2)
        except Exception as exc:
            log(f"redirect check failed #{it['number']}: {exc}")
        if "/discussions/" in final:
            bump("excluded_converted_to_discussion")
            if final not in seen_urls:
                log(f"issue #{it['number']} converted outside the Questions frame: {final}")
            continue
        seen_urls.add(url)
        seen_prints.add(fp)
        frame.append({
            "source": "github_issue", "kind": "issue", "id": f"ghi:{it['number']}",
            "url": it["html_url"], "created": it["created_at"][:10], "title": title,
            "author": author, "body_len": len(body), "matched_field": matched_field,
            "category": "",
        })
    bump("issues_matched", matched)
    bump("frame_github_total", len(frame))

    cols = ["source", "kind", "id", "url", "created", "title", "author", "body_len", "matched_field", "category"]
    write_csv(SRC / "frame_github.csv", sorted(frame, key=lambda r: (r["created"], r["id"])), cols)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_csv(SRC / "filter_log_github.csv",
              [{"step": k, "count": v, "at": stamp} for k, v in sorted(COUNTS.items())],
              ["step", "count", "at"])
    log(f"frame_github rows: {len(frame)}")
    print(json.dumps(COUNTS, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
