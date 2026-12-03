"""
analysis/llm_census.py — Phase-2 census driver: attribute S1..S4 per repo.

Drives the single analysis LLM (default qwen3:14b, the only model allowed for
analysis, per the pre-registered design) over ALL accepted repos (n=2179) to
attribute each repository's dependency-management strategy:

    S1  direct construction (zero-DI)
    S2  framework-native DI (Depends/Security/annotated/yield — the C1..C4 hub)
    S3  manual Python DI (hand-rolled wiring, request.state context,
        explicit context object threading)
    S4  external DI container (dependency-injector, fastapi-injector, ...)

The LLM reasons over a DETERMINISTIC evidence pack built by
render_census_inputs.py: the extractor baseline (pinned to commit_sha) plus the
repo's import table and the excerpt lines that touch DI vocabulary. The LLM
labels; it does not re-derive C1-C4.

The output feeds (a) the S3/S4 census rows in results_matrix_01.md and (b) the
peer-review workbook that human reviewers verify.

Resumable: records appended to out/census_out.jsonl; re-running skips repos
already present. Seeded, temperature=0, executor profile captured per record.

Usage (Ollama reachable, local or on Lium after sync):
    OLLAMA_HOST=http://<host>:11434 uv run python analysis/llm_census.py
Options see --help.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "novelty"))
from client import OllamaClient  # noqa: E402
from executor import ExecutorProfile  # noqa: E402

ROOT = Path(__file__).resolve().parent
INPUT_DIR = ROOT / "out" / "census_input"
DEFAULT_OUT = ROOT / "out" / "census_out.jsonl"
MANIFEST = ROOT.parent / "corpus" / "manifest.json"
PROMPT_VERSION = "0.3"

MAX_IMPORTS_IN_PROMPT = 90


def _strategy_label(strategy: str) -> str:
    return {
        "S1": "S1 direct construction (zero-DI)",
        "S2": "S2 framework-native DI",
        "S3": "S3 manual Python DI (explicit context/wiring)",
        "S4": "S4 external DI container",
    }.get(strategy, strategy)


SYSTEM_BLOCK = (
    "You are an attributor for a peer-reviewed empirical study of how FastAPI "
    "repositories manage dependencies. You inspect a DETERMINISTIC evidence pack "
    "for ONE repository and attribute its DI strategy.\n\n"
    "Define every repo as exactly ONE of:\n"
    "  S1 = direct construction (zero-DI): handlers build their own state "
    "(e.g. `async with get_db() as session`, explicit function calls), no "
    "framework injection of dependencies.\n"
    "  S2 = framework-native DI: the FastAPI machinery (Depends, Security, "
    "Annotated, generator dependencies) provides dependencies. This is the "
    "common, idiomatic baseline.\n"
    "  S3 = manual Python DI (explicit context): wiring done by hand in Python "
    "-- middleware builds a RequestContext / app.state object and handlers "
    "receive or look up that context explicitly; or hand-rolled provider/"
    "container classes written in the repo.\n"
    "  S4 = external DI container: a third-party DI library (dependency-injector, "
    "fastapi-injector, injector, kink, lagom, wireup, ...) owns the wiring, often "
    "via `Container()`, providers, and `container.wire(...)`.\n\n"
    "Rules:\n"
    "- The C1..C4 baseline in the pack is deterministic and already computed; do "
    "NOT re-derive it. It tells you whether S2 constructs are present.\n"
    "- If the baseline is S2 and you see no manual-wiring or external-container "
    "evidence, attribute S2. Absence of a keyword is evidence of absence only "
    "when the excerpt set is non-empty.\n"
    "- Attribute S3 only if you see REAL manual wiring in the excerpts (a context "
    "object in request.state, explicit context threading, a hand-rolled provider).\n"
    "- Attribute S4 only if an external DI library import appears in the import "
    "table or excerpt lines (dependency_injector, etc.) and is ACTUALLY used, not "
    "a type in a docstring. Name the exact library.\n"
    "- For S3/S4, list concrete file:line evidence (use the excerpts verbatim).\n"
    "- Never invent identifiers absent from the evidence. If uncertain say so in "
    "`notes` and set `confident` false.\n"
    "- Be concise."
)

USER_TEMPLATE = (
    "REPO: {full_name} (stars={stars_gh})\n"
    "C1..C4 BASELINE: {baseline}\n"
    "DEPENDS_TOTAL: {depends_total}\n"
    "EXTERNAL-DI LIBRARY IMPORTS PRESENT: {di_libs}\n"
    "IMPORT TABLE (module × count): {imports}\n"
    "DI-VOCABULARY EXCERPTS (file:line [token] text):\n{excerpts}\n"
    "\n"
    "Answer EXACTLY this JSON:\n"
    "{{\n"
    "  \"strategy\": \"S1\" | \"S2\" | \"S3\" | \"S4\",\n"
    "  \"zero_or_native_only\": <true if S1 or S2, else false>,\n"
    "  \"s4_library\": <null or exact external-DI library name>,\n"
    "  \"s3_mechanism\": <null or short name of the manual wiring pattern>,\n"
    "  \"evidence\": [\"<file>:<line> <token>\", ...],\n"
    "  \"confident\": <true|false>,\n"
    "  \"notes\": \"<1-2 sentences if needed>\"\n"
    "}}\n"
    "Output ONLY the JSON object (no markdown fences)."
)


def render_user(evidence: dict) -> str:
    payload = evidence["census_payload"]
    excerpts = "\n".join(
        f"{h['file']}:{h['line']} [{h['token']}] {h['text']}" for h in payload["hits"]
    ) or "(no excerpt lines matched DI vocabulary)"
    imports = ", ".join(f"{m}×{c}" for m, c in list(payload["import_table"].items())[:MAX_IMPORTS_IN_PROMPT])
    return USER_TEMPLATE.format(
        full_name=evidence["full_name"],
        stars_gh=evidence.get("stars_gh"),
        baseline=evidence.get("catalog_baseline", "-"),
        depends_total=evidence.get("depends_total", 0),
        di_libs=", ".join(evidence.get("di_lib_hits", [])) or "(none)",
        imports=imports,
        excerpts=excerpts,
    )


def parse_response(text: str) -> dict:
    import re
    m = re.search(r"\{[\s\S]*\}", text)
    chunk = m.group(0) if m else text
    try:
        data = json.loads(chunk)
    except json.JSONDecodeError:
        return {"parse_error": True, "raw": text[:800]}
    return data


def manifest_stars() -> dict[str, int] | None:
    if not Path(MANIFEST).exists():
        return None
    import json as _json
    manifest = _json.loads(Path(MANIFEST).read_text())
    return {r["full_name"]: r.get("stars_gh") for r in manifest["accepted"]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen3:14b")
    ap.add_argument("--host", default="")
    ap.add_argument("--input-dir", default=str(INPUT_DIR))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0, help="0 = all")
    ap.add_argument("--num-ctx", type=int, default=8192)
    ap.add_argument("--force", action="store_true", help="re-run already-recorded repos")
    args = ap.parse_args()

    manifests = manifest_stars()
    input_dir = Path(args.input_dir)
    files = sorted(
        f for f in input_dir.glob("census_*.json") if f.name != "census_index.json"
    )
    full_names = sorted(
        json.loads(f.read_text())["full_name"] for f in files
    )
    out = Path(args.out)

    done = {json.loads(l)["full_name"] for l in out.read_text().splitlines()} if out.exists() else set()
    client = OllamaClient(model=args.model, host=args.host, num_ctx=args.num_ctx)
    profile = ExecutorProfile.capture(models=[args.model]).to_dict()
    run_id = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def record(rec: dict) -> None:
        with out.open("a") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    processed = 0
    for i, full in enumerate(full_names):
        if i < args.start:
            continue
        if args.limit and processed >= args.limit:
            break
        if not args.force and full in done:
            continue
        ev_path = input_dir / f"census_{full.replace('/', '__')}.json"
        evidence = json.loads(ev_path.read_text())
        evidence["stars_gh"] = manifests.get(full) if manifests else evidence.get("stars_gh")
        system = SYSTEM_BLOCK
        user = render_user(evidence)
        resp = client.generate(system, user)
        parsed = parse_response(resp["content"])
        rec = {
            "run_id": run_id,
            "prompt_version": PROMPT_VERSION,
            "model": args.model,
            "full_name": full,
            "stars_gh": evidence["stars_gh"],
            "strategy": parsed.get("strategy"),
            "zero_or_native_only": parsed.get("zero_or_native_only"),
            "s4_library": parsed.get("s4_library"),
            "s3_mechanism": parsed.get("s3_mechanism"),
            "evidence": parsed.get("evidence", []),
            "confident": parsed.get("confident"),
            "notes": parsed.get("notes"),
            "parse_error": parsed.get("parse_error", False),
            "raw": resp["content"],
            "latency_s": resp["latency_s"],
            "executor": profile,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        record(rec)
        processed += 1
        if processed % 10 == 0 or processed == 1:
            print(f"[census] {processed}/{args.limit or len(full_names)} "
                  f"{full} -> {rec['strategy'] or 'PARSE-ERR'} "
                  f"lib={rec['s4_library'] or '-'} man={rec['s3_mechanism'] or '-'}")

    print(f"[census] done. fresh records appended to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())