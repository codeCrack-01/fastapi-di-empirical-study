#!/usr/bin/env python3
"""Screen repos for the Task 1 v2 light-install sample."""
from __future__ import annotations

import ast
import csv
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "analysis" / "out" / "detect_v1" / "task1_v2"
V4 = ROOT / "corpus" / "reports_v0.4"
SOURCE = ROOT / "study_repos" / "corpus"
SEED = 42
HEAVY = [
    "torch", "tensorflow", "jax", "jaxlib", "transformers", "opencv-python",
    "opencv-contrib-python", "opencv-python-headless", "spacy", "scikit-learn",
    "sklearn", "pandas", "numpy", "scipy", "matplotlib", "seaborn", "xgboost",
    "lightgbm", "catboost", "onnx", "onnxruntime", "keras", "paddlepaddle", "mxnet",
]
EXTRAS = {
    "vstorm-co__pydantic-ai-backend",
    "Azure-Samples__chat-with-your-data-solution-accelerator",
    "Ciiceronee__Ciiceronee",
    "johnsonhk88__AI-Bank-Statement-Document-Automation-By-LLM-And-Personal-Finanical-Analysis-Prediction",
}


def req_count_and_names(path: Path) -> tuple[int, list[str]]:
    names = []
    if path.name == "pyproject.toml":
        text = path.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"^dependencies\s*=\s*\[(.*?)\]", text, re.S | re.M)
        if not m:
            return 0, []
        raw = re.findall(r"['\"]([^'\"]+)['\"]", m.group(1))
    else:
        raw = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("-"):
                continue
            raw.append(line)
    for spec in raw:
        name = re.split(r"[<>=!~;\[\s]", spec.strip(), 1)[0].lower()
        if name:
            names.append(name)
    return len(names), names


def has_app(path: Path) -> bool:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return False
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            val = node.value
            if isinstance(val, ast.Call):
                fn = val.func
                name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
                if name == "FastAPI":
                    return True
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in {"create_app", "make_app", "build_app"}:
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call):
                    fn = sub.func
                    name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
                    if name == "FastAPI":
                        return True
    return False


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for p in sorted(V4.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        stem = d["repo"]["name"]
        repo = SOURCE / stem
        reqs = list(repo.glob("requirements*.txt")) + list(repo.glob("pyproject.toml"))
        reqs = [r for r in reqs if r.is_file()]
        if not reqs:
            # allow one subdirectory level
            reqs = [r for r in repo.glob("*/*") if r.is_file() and (r.name == "pyproject.toml" or r.name.startswith("requirements"))]
        if not reqs:
            continue
        req = reqs[0]
        count, names = req_count_and_names(req)
        if any(n in HEAVY or any(n.startswith(h + "-") for h in HEAVY) for n in names):
            continue
        prod = [f for f in d.get("file_details", []) if not f.get("is_test")]
        if not any(has_app(Path(f["path"])) for f in prod):
            continue
        rows.append({
            "repo": stem,
            "commit": d.get("repo", {}).get("commit_sha", ""),
            "requirements": str(req.relative_to(repo)),
            "direct_requirements": count,
            "requirements_preview": ";".join(names[:12]),
            "mechanical": "yes",
        })
    rows.sort(key=lambda r: (r["direct_requirements"], r["repo"]))
    n = len(rows)
    tercile = max(1, n // 3)
    low = rows[:tercile]
    rng = random.Random(SEED)
    sample = low[:]
    rng.shuffle(sample)
    picked = sample[:30]
    with (OUT / "screened.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    with (OUT / "sample30.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(picked)
    meta = {
        "screened": n,
        "lowest_tercile": tercile,
        "sample30": len(picked),
        "extras": sorted(EXTRAS),
        "seed": SEED,
        "heavy_exclusion_list": HEAVY,
    }
    (OUT / "screen_meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
    print(json.dumps(meta, indent=2))
    for r in picked[:5]: print(r["repo"], r["direct_requirements"], r["requirements"])


if __name__ == "__main__":
    main()
