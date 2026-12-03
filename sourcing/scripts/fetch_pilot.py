"""Section 5: fetch the 60-thread pilot and write the blind rater artifact.

Only the pilot rows (30 GitHub, 30 Stack Overflow) are fetched. Output keeps
code blocks, drops usernames, and carries no theme, detector, or benchmark
information. The round column only marks the Amendment 2 boundary: Round 0
is the first 10 per source, Round 1 the next 20 per source.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone

import requests

from common import (
    RAW, SRC, fastapi_version, html_to_text, load_github_token, log,
    markdown_to_text, read_csv, strip_usernames, write_json,
)

API = "https://api.github.com"
GRAPHQL = API + "/graphql"
UA = {"User-Agent": "rq2-sourcing-kit/1.0", "Accept": "application/vnd.github+json"}
RAW_PILOT = RAW / "pilot"

DISC = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    discussion(number: $number) {
      title body createdAt url
      author { login }
      category { name }
      comments(first: 5) { nodes { body author { login } } }
    }
  }
}
"""


class Fetcher:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers.update(UA)
        self.s.headers["Authorization"] = f"Bearer {load_github_token()}"

    def gql(self, query: str, variables: dict) -> dict:
        for attempt in range(5):
            r = self.s.post(GRAPHQL, json={"query": query, "variables": variables}, timeout=90)
            if r.status_code in (502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            if r.status_code in (403, 429):
                time.sleep(30)
                continue
            r.raise_for_status()
            d = r.json()
            if d.get("errors"):
                raise RuntimeError(json.dumps(d["errors"])[:500])
            return d["data"]
        raise RuntimeError("graphql retries exhausted")

    def rest(self, path: str, params: dict | None = None):
        for attempt in range(5):
            r = self.s.get(API + path, params=params or {}, timeout=90)
            if r.status_code in (502, 503, 504) or r.status_code in (403, 429):
                time.sleep(2 ** attempt + 5)
                continue
            return r
        raise RuntimeError("rest retries exhausted")


def gh_discussion(f: Fetcher, number: int) -> dict:
    cache = RAW_PILOT / f"ghd_{number}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    data = f.gql(DISC, {"owner": "fastapi", "name": "fastapi", "number": number})["repository"]["discussion"]
    write_json(cache, data)
    time.sleep(0.05)
    return data


def gh_issue(f: Fetcher, number: int) -> dict:
    cache = RAW_PILOT / f"ghi_{number}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    issue = f.rest(f"/repos/fastapi/fastapi/issues/{number}")
    issue.raise_for_status()
    payload = {"issue": issue.json(), "comments": []}
    if issue.json().get("comments", 0) > 0:
        cr = f.rest(f"/repos/fastapi/fastapi/issues/{number}/comments", {"per_page": 5})
        if cr.status_code == 200:
            payload["comments"] = cr.json()[:5]
    write_json(cache, payload)
    time.sleep(0.1)
    return payload


def so_questions(ids: list[str]) -> tuple[dict[str, dict], dict[str, list[dict]]]:
    cache = RAW_PILOT / "so_questions.json"
    answers_cache = RAW_PILOT / "so_answers.json"
    if cache.exists() and answers_cache.exists():
        cached_q = json.loads(cache.read_text(encoding="utf-8"))
        cached_a = json.loads(answers_cache.read_text(encoding="utf-8"))
        if all(i in cached_q for i in ids) and all(i in cached_a for i in ids):
            return cached_q, cached_a
    joined = ";".join(ids)
    q = requests.get(
        "https://api.stackexchange.com/2.3/questions/" + joined,
        params={"site": "stackoverflow", "filter": "withbody", "pagesize": 100},
        timeout=90,
    )
    q.raise_for_status()
    questions = {str(x["question_id"]): x for x in q.json().get("items", [])}

    answers: dict[str, list[dict]] = {i: [] for i in ids}
    page = 1
    while True:
        a = requests.get(
            "https://api.stackexchange.com/2.3/questions/" + joined + "/answers",
            params={"site": "stackoverflow", "filter": "withbody", "sort": "creation",
                    "order": "asc", "pagesize": 100, "page": page},
            timeout=90,
        )
        a.raise_for_status()
        payload = a.json()
        for item in payload.get("items", []):
            answers.setdefault(str(item["question_id"]), []).append(item)
        if not payload.get("has_more"):
            break
        page += 1
        time.sleep(0.3)
    for key in answers:
        answers[key] = answers[key][:5]
    write_json(cache, questions)
    write_json(answers_cache, answers)
    return questions, answers


def main() -> int:
    RAW_PILOT.mkdir(parents=True, exist_ok=True)
    rows = [r for r in read_csv(SRC / "sample.csv") if r["pilot"] == "1"]
    log(f"pilot rows: {len(rows)}")
    f = Fetcher()

    so_ids = [r["thread_id"].split(":", 1)[1] for r in rows if r["source"] == "stackoverflow"]
    so_q, so_a = so_questions(so_ids) if so_ids else ({}, {})

    out = []
    failed = []
    for r in rows:
        tid = r["thread_id"]
        kind, num = tid.split(":", 1)
        try:
            if kind == "ghd":
                d = gh_discussion(f, int(num))
                body = markdown_to_text(d.get("body"))
                title = d.get("title") or ""
                replies = [markdown_to_text(c.get("body")) for c in d["comments"]["nodes"]]
                names = [(d.get("author") or {}).get("login", "")] + [
                    (c.get("author") or {}).get("login", "") for c in d["comments"]["nodes"]
                ]
                tags = (d.get("category") or {}).get("name", "")
                date = (d.get("createdAt") or "")[:10]
            elif kind == "ghi":
                p = gh_issue(f, int(num))
                issue = p["issue"]
                body = markdown_to_text(issue.get("body"))
                title = issue.get("title") or ""
                replies = [markdown_to_text(c.get("body")) for c in p["comments"]]
                names = [((issue.get("user") or {}).get("login", ""))] + [
                    ((c.get("user") or {}).get("login", "")) for c in p["comments"]
                ]
                tags = ";".join(l.get("name", "") for l in issue.get("labels", []))
                date = (issue.get("created_at") or "")[:10]
            elif kind == "so":
                q = so_q.get(num)
                if not q:
                    raise RuntimeError("question not returned by API")
                body = html_to_text(q.get("body"))
                title = q.get("title") or ""
                ans = so_a.get(num, [])
                replies = [html_to_text(a.get("body")) for a in ans]
                names = [((q.get("owner") or {}).get("display_name", ""))] + [
                    ((a.get("owner") or {}).get("display_name", "")) for a in ans
                ]
                tags = ";".join(q.get("tags", []))
                date = datetime.fromtimestamp(q["creation_date"], tz=timezone.utc).strftime("%Y-%m-%d")
            else:
                raise RuntimeError(f"unknown id {tid}")
        except Exception as exc:
            log(f"fetch failed {tid}: {exc}")
            failed.append({"thread_id": tid, "error": str(exc)[:200]})
            continue

        body = strip_usernames(body, names)
        replies = [strip_usernames(x, names) for x in replies]
        record = {
            "thread_id": tid,
            "source": r["source"],
            "title": title,
            "body": body,
            "replies": replies,
            "tags": tags,
            "date": date,
            "fastapi_version": fastapi_version(title + "\n" + body),
            "body_len": len(body),
            "round": int(r["round"]),
        }
        out.append(record)

    with open(SRC / "threads.jsonl", "w", encoding="utf-8") as fh:
        for rec in out:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    write_json(SRC / "pilot_manifest.json", {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "requested": len(rows), "written": len(out), "failed": failed,
        "sources": {s: sum(1 for x in out if x["source"] == s) for s in {x["source"] for x in out}},
    })
    log(f"threads written {len(out)}/{len(rows)}; failed {len(failed)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
