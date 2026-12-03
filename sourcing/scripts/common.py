"""Shared helpers for the RQ2 sourcing kit (protocol v1.0, sections 3-5).

No theme assignment happens anywhere in this package. The scripts only
retrieve, filter, sample, and format.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup
from langdetect import DetectorFactory, detect_langs

DetectorFactory.seed = 0

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "sourcing"
RAW = SRC / "raw"
SCRIPTS = SRC / "scripts"

WINDOW_START_DATE = "2019-01-01"
WINDOW_END_DATE = "2026-11-30"
WINDOW_START_TS = 1546300800  # 2019-01-01T00:00:00Z
WINDOW_END_TS = 1795996800    # 2026-11-30T23:59:59Z
SEED = 42
FULL_PER_SOURCE = 150
# Amendment 2 (2026-12-04): pilot is 60 threads, 30 per source.
# Round 0 is the first 10 per source (20 total); Round 1 is the next 20 per
# source (40 total).
PILOT_PER_SOURCE = 30
ROUND0_PER_SOURCE = 10

# Amendment 1 (2026-12-04): strict frame precision rule.
# Case-sensitive code tokens, plus the case-insensitive phrase.
MATCH_RE = re.compile(
    r"\bDepends\b"            # case-sensitive
    r"|\bSecurity\("          # case-sensitive
    r"|\bdependency_overrides\b"  # case-sensitive
    r"|(?i:dependency\s+injection)"
)
MATCH_DESCRIPTION = (
    "title or first post contains `Depends` (case-sensitive), `Security(` "
    "(case-sensitive), `dependency_overrides` (case-sensitive), or the phrase "
    "\"dependency injection\" (case-insensitive)"
)
BOT_RE = re.compile(r"(\[bot\]$|[-_ ]bot$|^bot[-_]|^bot$|bot$)", re.I)
VERSION_RE = re.compile(r"fastapi[^\n]{0,25}?v?(\d+\.\d+(?:\.\d+)?)", re.I)
USER_MENTION_RE = re.compile(r"(?<![\w/])@[A-Za-z0-9_.-]{2,}")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_github_token() -> str:
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if tok:
        return tok
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("GITHUB_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("GITHUB_TOKEN is not set and not found in .env")


def load_stackexchange_key() -> str:
    key = os.environ.get("STACKEXCHANGE_KEY", "").strip()
    if key:
        return key
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("STACKEXCHANGE_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def log(message: str, logfile: str = "build.log") -> None:
    line = f"[{now_iso()}] {message}"
    print(line, flush=True)
    with open(SRC / logfile, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in columns})


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def html_to_text(html: str | None) -> str:
    """Convert post HTML to text, keeping fenced code blocks."""
    if not html:
        return ""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style"]):
        tag.decompose()
    for pre in soup.find_all("pre"):
        code = pre.get_text("\n").strip("\n")
        pre.replace_with("\n```\n" + code + "\n```\n")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for p in soup.find_all(["p", "div", "li", "h1", "h2", "h3", "h4", "blockquote"]):
        p.append("\n")
    text = soup.get_text("")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def markdown_to_text(md: str | None) -> str:
    """Light normalisation for GitHub markdown bodies; code fences are kept."""
    if not md:
        return ""
    text = md.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text.strip()


def detect_language(text: str) -> tuple[str, float]:
    plain = re.sub(r"```.*?```", " ", text, flags=re.S)
    plain = re.sub(r"`[^`]*`", " ", plain)
    plain = re.sub(r"https?://\S+", " ", plain)
    plain = re.sub(r"[^A-Za-z0-9\s]", " ", plain)
    plain = re.sub(r"\s+", " ", plain).strip()
    if len(plain) < 40:
        return "unknown", 0.0
    try:
        langs = detect_langs(plain[:4000])
    except Exception:
        return "unknown", 0.0
    if not langs:
        return "unknown", 0.0
    top = max(langs, key=lambda d: d.prob)
    return top.lang, float(top.prob)


def is_non_english(text: str, min_len: int = 80, min_prob: float = 0.90) -> tuple[bool, str, float]:
    """Conservative exclusion: only clear non-English text is dropped."""
    if len(text) < min_len:
        return False, "unknown", 0.0
    lang, prob = detect_language(text)
    return (lang != "en" and lang != "unknown" and prob >= min_prob), lang, prob


def is_bot(login: str | None, typename: str | None = None) -> bool:
    if typename and typename.lower() == "bot":
        return True
    return bool(login and BOT_RE.search(login))


def normalise_url(url: str) -> str:
    return re.sub(r"[?#].*$", "", (url or "").strip().rstrip("/")).lower()


def body_fingerprint(title: str, body: str) -> str:
    norm = re.sub(r"\s+", " ", (title + "\n" + body).lower()).strip()
    return sha256_text(norm)[:32]


def strip_usernames(text: str, names: list[str]) -> str:
    for name in sorted({n for n in names if n}, key=len, reverse=True):
        text = re.sub(r"(?<![\w/])" + re.escape(name) + r"(?![\w])", "[[user]]", text)
    text = USER_MENTION_RE.sub("@[[user]]", text)
    return text


def fastapi_version(text: str) -> str:
    m = VERSION_RE.search(text or "")
    return m.group(1) if m else ""


def sleep_until(epoch: float) -> None:
    delay = max(0.0, epoch - time.time())
    if delay:
        time.sleep(min(delay, 900))


def utc_from_epoch(ts: int | float | None) -> str:
    if not ts:
        return ""
    return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
