"""
analysis/render_census_inputs.py — Phase-2 census evidence renderer (all repos).

Render, for EVERY accepted repo in corpus/manifest.json (n=2179), a compact
evidence pack that the Phase-2 census driver sends to the single analysis LLM
(qwen3:14b). The pack is deterministic: it combines

  * the stored extractor report (corpus/reports/*.json) — the C1-C4 / zero-DI
    baseline computed by the static extractor, pinned to commit_sha, and
  * a fresh lexical scan of the local depth-1 clone (already pinned to the same
    commit_sha) that yields the repository's IMPORT TABLE plus excerpts of the
    lines that touch DI-relevant vocabulary (external-container libraries,
    manual-wiring tokens, middleware/state sites).

The import table supplies deterministic vocabulary; the LLM does the S3/S4
reasoning. It is NOT an AST rule-matcher. Nothing is shipped over the network:
the remote executor consumes only this renderer's output.

Outputs (analysis/out/):
  census_input/census_<owner>__<repo>.json   per-repo evidence
  census_input/census_index.json             index + one row per repo
  census_input/census_import_sheet.csv       (repo, module, count) vocabulary

Usage:
    uv run python analysis/render_census_inputs.py
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from di_vocab import EXTERNAL_DI_LIBS  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent / "novelty"))
from labels import CATALOG  # noqa: E402

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
INPUT_DIR = OUT / "census_input"
MANIFEST = ROOT.parent / "corpus" / "manifest.json"
REPORTS = ROOT.parent / "corpus" / "reports"
CLONES = ROOT.parent / "study_repos" / "corpus"

IGNORED_DIRS = {
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__",
    "dist", "build", ".tox", ".egg-info", "htmlcov", ".mypy_cache",
    ".pytest_cache", "site-packages", ".idea", ".vscode", ".github",
}

# Deterministic vocabulary that marks a repo as a possible external-DI (S4) user.
# Amendment 2: this used to be a narrower, locally-defined 11-name set that had
# drifted from the vocabulary the review workbooks used to find candidates. Both
# now read one canonical set — see analysis/di_vocab.py for the incident.
DI_LIBS = set(EXTERNAL_DI_LIBS)

# Vocabulary that marks manual-wiring (S3) possibilities. Intentionally noisy:
# the LLM reasons over these excerpts; this is vocabulary supply, not judgment.
MANUAL_TOKENS = {
    "request.state", "app.state", "RequestContext", "AppContext",
    "add_middleware", "include_router", "get_container", "get_provider",
    "get_settings", "get_config", "settings", "Depends(get_container",
    "Depends(get_provider", "container.wire", "Container(",
}

MAX_FILE_BYTES = 1_500_000
EXCERPT_HALF = 4
EXCERPT_CAP = 40
IMPORT_CAP = 150

# Deterministic iteration order for token matching (set order varies per process).
_MANUAL_ORDER = tuple(sorted(MANUAL_TOKENS))


def _rel_path(fp: Path, root: Path) -> str:
    return fp.relative_to(root).as_posix()


def _import_split(name: str) -> str:
    parts = name.split(".")
    if parts[0] in {"google", "azure"}:
        return parts[0] + "." + (parts[1] if len(parts) > 1 else "")
    return parts[0] if parts else ""


def scan_repo(clone: Path) -> dict:
    """Lexical pass: import table + DI-vocabulary excerpt hits."""
    modules: Counter = Counter()
    hits: list[dict] = []
    py_files = 0
    py_loc = 0
    for dirpath, dirnames, filenames in os.walk(clone):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS)
        dp = Path(dirpath)
        rel = dp.relative_to(clone)
        if any(p in IGNORED_DIRS for p in rel.parts):
            continue
        for fn in sorted(filenames):
            if not fn.endswith(".py"):
                continue
            fp = dp / fn
            py_files += 1
            try:
                st = fp.stat()
                if st.st_size > MAX_FILE_BYTES:
                    continue
                lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            py_loc += len(lines)
            for lineno, line in enumerate(lines, start=1):
                m = re.match(r"\s*(?:import|from)\s+([A-Za-z0-9_.]+)", line)
                if m:
                    mod = _import_split(m.group(1))
                    if mod:
                        modules[mod] += 1
                if any(tok in line for tok in _MANUAL_ORDER):
                    if len(hits) >= EXCERPT_CAP:
                        continue
                    hits.append({
                        "file": _rel_path(fp, clone),
                        "line": lineno,
                        "token": next(t for t in _MANUAL_ORDER if t in line),
                        "text": line.strip()[:160],
                    })
    return {
        "py_files": py_files,
        "py_loc": py_loc,
        "import_table": dict(modules.most_common(IMPORT_CAP)),
        "hits": [h for h in hits if h["line"]],  # already capped; kept ordered
    }


def render_evidence(full_name: str, report: dict) -> dict:
    """Baseline fields recombined from the extractor report (parity with the
    327-sample renderer)."""
    agg = report.get("aggregate", {})
    known = [cid for cid, _n, key in CATALOG if agg.get(key, 0) > 0]
    return {
        "full_name": full_name,
        "commit_sha": (report.get("repo") or {}).get("commit_sha"),
        "catalog_baseline": "; ".join(known) if known else "ZERO-DI-or-framework-only",
        "aggregate": {key: agg.get(key, 0) for _cid, _n, key in CATALOG},
        "depends_total": agg.get("depends_total", 0),
        "coverage": report.get("coverage", {}),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=str(MANIFEST))
    ap.add_argument("--clones", default=str(CLONES))
    ap.add_argument("--out", default=str(INPUT_DIR))
    args = ap.parse_args()

    manifest = json.loads(Path(args.manifest).read_text())
    accepted = sorted(manifest["accepted"], key=lambda r: r["full_name"])
    clones = Path(args.clones)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    n_di_lib = 0
    n_manual = 0
    for repo in accepted:
        full = repo["full_name"]
        name = full.replace("/", "__")
        report = json.loads((REPORTS / f"{name}.json").read_text())
        clone = clones / name
        scan = scan_repo(clone) if clone.is_dir() else {
            "py_files": 0, "py_loc": 0, "import_table": {}, "hits": [],
        }

        di_libs = sorted(m for m in scan["import_table"] if m in DI_LIBS)
        evidence = render_evidence(full, report)
        evidence.update({
            "stars_gh": repo.get("stars_gh"),
            "tutorial_flag": bool(repo.get("tutorial_flag")),
            "census_payload": scan,
            "di_lib_hits": di_libs,
            "n_manual_hits": len(scan["hits"]),
        })
        (out_dir / f"census_{name}.json").write_text(json.dumps(evidence, indent=2, ensure_ascii=False))

        if di_libs:
            n_di_lib += 1
        if scan["hits"]:
            n_manual += 1

        rows.append({
            "repo": full,
            "stars_gh": repo.get("stars_gh"),
            "baseline": evidence["catalog_baseline"],
            "depends_total": evidence["depends_total"],
            "py_files": scan["py_files"],
            "py_loc": scan["py_loc"],
            "di_libs": ";".join(di_libs),
            "n_manual_hits": len(scan["hits"]),
        })

    # vocabulary sheet: (repo, module, count)
    sheet = StringIO()
    w = csv.writer(sheet)
    w.writerow(["repo", "module", "count"])
    for repo in accepted:
        name = repo["full_name"].replace("/", "__")
        scan = json.loads((out_dir / f"census_{name}.json").read_text())["census_payload"]
        for m, c in scan["import_table"].items():
            w.writerow([repo["full_name"], m, c])

    (out_dir / "census_import_sheet.csv").write_text(sheet.getvalue())
    index = {
        "schema_version": "0.1",
        "population": len(accepted),
        "repos": {r["repo"]: {k: r[k] for k in
                              ("stars_gh", "baseline", "depends_total", "py_files",
                               "py_loc", "di_libs", "n_manual_hits")} for r in rows},
    }
    (out_dir / "census_index.json").write_text(json.dumps(index, indent=2))
    print(f"[render_census] {len(accepted)} repos -> {out_dir}")
    print(f"[render_census] di_lib repos={n_di_lib}, manual-wiring repos={n_manual}, "
          f"import-sheet rows={len(rows)} (est)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())