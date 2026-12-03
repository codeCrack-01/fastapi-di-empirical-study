"""Recover 8 truncated/control-char JSON records from census_out.jsonl raws.

The parse_error records actually contain well-formed intent but the LLM emitted
escaped-invalid JSON (raw literal newlines / control chars inside evidence
strings), so json.loads failed. We repair each raw leniently:

  1. replace literal control chars (except \t) with a space
  2. strip literal newlines INSIDE quoted strings
  3. retry json.loads; on failure, try a bracket-balanced best-effort parse
  4. merge recovered fields into the original record, clearing parse_error

Writes a repaired copy to analysis/out/census_out.repaired.jsonl (no mutation
of the audit raw; the raw stays for the record).
"""
import json
import re
import sys
from pathlib import Path

SRC = Path("analysis/out/census_out.jsonl")
DST = Path("analysis/out/census_out.repaired.jsonl")

KEYS = ("strategy", "zero_or_native_only", "s4_library", "s3_mechanism",
        "evidence", "confident", "notes")


def fold_newlines(s: str) -> str:
    out = []
    in_str = False
    esc = False
    for i, ch in enumerate(s):
        if esc:
            out.append(ch); esc = False; continue
        if ch == "\\":
            out.append(ch); esc = True; continue
        if ch == '"':
            in_str = not in_str
            out.append(ch); continue
        if in_str and ch == "\n":
            out.append(" ")
            continue
        out.append(ch)
    return "".join(out)


def repair(raw: str) -> dict:
    # 1) strip control chars (keep \n and \t for later in-string handling)
    txt = "".join(ch if ord(ch) >= 32 or ch in "\n\t" else " " for ch in raw)
    # 2) inside double-quoted strings, unescaped newline/tab breaks JSON: fold it
    #    (heuristic: a non-quote char, then quote... we handle quotes by escape)
    #    Simpler robust pass: remove newlines preceded by a word char inside strings.
    def fold_newlines(s: str) -> str:
        out = []
        in_str = False
        esc = False
        for i, ch in enumerate(s):
            if esc:
                out.append(ch); esc = False; continue
            if ch == "\\":
                out.append(ch); esc = True; continue
            if ch == '"':
                in_str = not in_str
                out.append(ch); continue
            if in_str and ch == "\n":
                out.append(" ")
                continue
            out.append(ch)
        return "".join(out)
    txt = fold_newlines(txt)
    # 3) retry
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        # bracket-balanced fallback: cut at the last balanced '}'
        depth = 0
        cut = -1
        for i, ch in enumerate(txt):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    cut = i
        if cut > 0:
            try:
                return json.loads(fold_newlines(txt[: cut + 1]))
            except json.JSONDecodeError:
                pass
    return {"parse_error": True, "raw": raw[:2000]}


def main() -> int:
    repaired = 0
    failed = []
    rows = []
    for line in SRC.read_text().splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if not rec.get("parse_error"):
            rows.append(rec)
            continue
        fixed = repair(rec["raw"])
        if fixed.get("parse_error") or not fixed.get("strategy"):
            failed.append(rec["full_name"])
            rows.append(rec)
            continue
        for k in KEYS:
            rec[k] = fixed.get(k, rec.get(k))
        rec["parse_error"] = False
        rec["notes"] = (rec.get("notes") or "") + " [recovered from raw]"
        repaired += 1
        rows.append(rec)

    DST.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
    print(f"[repair] repaired={repaired} still_failed={len(failed)} -> {DST}")
    if failed:
        for f in failed:
            print("  FAILED:", f)
    return 0


if __name__ == "__main__":
    sys.exit(main())