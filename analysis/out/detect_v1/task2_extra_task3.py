#!/usr/bin/env python3
"""Task 2 extras + Task 3 inventory from one alias+router scan."""
from __future__ import annotations

import ast
import csv
import importlib.util
import json
import multiprocessing as mp
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "analysis" / "out" / "detect_v1"
V4 = ROOT / "corpus" / "reports_v0.4"
V5 = ROOT / "corpus" / "reports_v0.5"
SOURCE = ROOT / "study_repos" / "corpus"
SEED = 42
TERMS = ["user", "auth", "permission", "admin", "role", "token", "security", "scope"]

spec = importlib.util.spec_from_file_location("rq1conf", ROOT / "analysis" / "rq1_confound_pass.py")
rq1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rq1)


def form_for(handler: dict, target: str, scan: dict, by_name: dict, baseline: dict) -> str:
    kinds = {a.get("kind") for a in scan.get("handler_aug", {}).get(handler["key"], []) if a.get("target") == target}
    if "router_app" in kinds:
        return "router_level"
    if kinds & {"security_signature", "aliased_security"}:
        return "security"
    if "type_alias" in kinds:
        return "alias_annotated"
    if kinds & {"annotated_alias", "aliased_annotated", "direct_annotated"}:
        return "inline_annotated"
    if "aliased_depends" in kinds:
        return "default_param"
    if "noarg_depends" in kinds:
        defs = by_name.get(target, [])
        if any(d.get("kind") == "class" for d in defs):
            return "bare_class"
        return "other"
    # fall back to the baseline site maps for this handler/target
    key = (handler["file"], handler["name"], target)
    if key in baseline["security"]:
        return "security"
    if key in baseline["annotated"]:
        return "inline_annotated"
    if key in baseline["depends"]:
        return "default_param"
    if key in baseline["router"]:
        return "router_level"
    if key in baseline["app"]:
        return "app_level"
    return "other"


def worker(task: tuple[str, list[str]]) -> tuple[str, list[dict], list[dict], list[str]]:
    stem, prod = task
    failures: list[str] = []
    alias_rows: list[dict] = []
    full_rows: list[dict] = []
    try:
        scan = rq1.scan_repo((stem, prod, []))
        by = rq1.build_by_name(scan)
        raw4 = json.loads((V4 / f"{stem}.json").read_text(encoding="utf-8"))
        files4 = []
        for fr in raw4.get("file_details", []):
            rel = rq1.rel_from_abs(fr.get("path", ""), stem)
            if rel is None:
                continue
            files4.append({"rel": rel, "is_test": bool(fr.get("is_test")), "route_handlers": fr.get("route_handlers", [])})
        base = rq1.load_handler_records({stem: {"files": files4}})
        alias = rq1.augment_handlers(base, {stem: scan}, {stem: by}, "alias")
        full = rq1.augment_handlers(base, {stem: scan}, {stem: by}, "router")

        # baseline site maps from v0.5
        baseline = {"depends": set(), "annotated": set(), "security": set(), "router": set(), "app": set()}
        raw5 = json.loads((V5 / f"{stem}.json").read_text(encoding="utf-8"))
        for fr in raw5.get("file_details", []):
            if fr.get("is_test"):
                continue
            rel = rq1.rel_from_abs(fr.get("path", ""), stem)
            if rel is None:
                continue
            for dc in fr.get("depends_calls", []):
                if dc.get("in_signature"):
                    baseline["depends"].add((rel, dc.get("context_function") or "", dc.get("argument") or "<empty>"))
            for ad in fr.get("annotated_depends", []):
                baseline["annotated"].add((rel, ad.get("context_function") or "", ad.get("depends_argument") or "<empty>"))
            for sc in fr.get("security_calls", []):
                baseline["security"].add((rel, sc.get("context_function") or "", (sc.get("argument") or "<empty>").split(",")[0].strip()))
            for rc in fr.get("router_dep_calls", []):
                for dep in rc.get("dependencies", []):
                    baseline["router"].add((rel, rc.get("router_name") or "", dep))
            for ac in fr.get("app_dep_calls", []):
                for dep in ac.get("dependencies", []):
                    baseline["app"].add((rel, ac.get("app_name") or "", dep))

        def rows_for(handlers, tag):
            out = []
            for h in handlers.get(stem, []):
                for target in h["deps"]:
                    if target in {"<empty>", "..."}:
                        continue
                    form = form_for(h, target, scan, by, baseline)
                    out.append({
                        "repo": stem, "file": h["file"], "line": h["line"], "handler": h["name"],
                        "is_async": h["is_async"], "provider": target, "form": form, "stage": tag,
                    })
            return out

        alias_rows = rows_for(alias, "alias")
        full_rows = rows_for(full, "router")
        return stem, alias_rows, full_rows, failures
    except Exception as exc:  # noqa: BLE001
        failures.append(f"{stem}\t{type(exc).__name__}: {exc}")
        return stem, [], [], failures


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = fields or list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    v4 = rq1.load_reports("v4", need_handlers=True)
    tasks = []
    for stem in sorted(v4):
        tasks.append((stem, sorted({f["rel"] for f in v4[stem]["files"] if not f["is_test"]})))
    with mp.get_context("fork").Pool(processes=min(8, mp.cpu_count() or 1)) as pool:
        results = pool.map(worker, tasks, chunksize=1)

    alias_rows, full_rows, failures = [], [], []
    for _, a, f, err in results:
        alias_rows += a
        full_rows += f
        failures += err

    # zift and baseline keys
    zift = list(csv.DictReader((OUT / "task2_sites_zift_0.2.1.csv").open()))
    zkeys = {(r["repo"], r["file"], r["context_function"], r["provider"]) for r in zift}
    base = list(csv.DictReader((OUT / "task2_sites_baseline_secondary.csv").open()))
    bkeys = {(r["repo"], r["file"], r["context_function"], r["provider"]) for r in base}

    for rows in (alias_rows, full_rows):
        for r in rows:
            k = (r["repo"], r["file"], r["handler"], r["provider"])
            r["seen_zift"] = "yes" if k in zkeys else "no"
            r["seen_baseline"] = "yes" if k in bkeys else "no"
            r["mechanical"] = "yes"

    write_csv(OUT / "task2_sites_alias_aware.csv", sorted(alias_rows, key=lambda r: (r["repo"], r["file"], r["line"], r["handler"], r["provider"])))
    write_csv(OUT / "task3_sites_full.csv", sorted(full_rows, key=lambda r: (r["repo"], r["file"], r["line"], r["handler"], r["provider"])))

    # term denominators and misses: full universe and alias-only universe
    def term_table(rows: list[dict], label: str) -> list[dict]:
        total = len(rows)
        out = []
        for term in TERMS:
            sites = [r for r in rows if term in r["provider"].lower()]
            missed = [r for r in sites if r["seen_zift"] == "no"]
            out.append({
                "universe": label,
                "term": term,
                "total_sites_with_term": len(sites),
                "missed_by_zift": len(missed),
                "missed_share_pct": (100.0 * len(missed) / len(sites)) if sites else 0.0,
                "mechanical": "yes",
            })
        union = [r for r in rows if any(t in r["provider"].lower() for t in TERMS)]
        miss_u = [r for r in union if r["seen_zift"] == "no"]
        out.append({
            "universe": label,
            "term": "UNION_AUTH_TERMS",
            "total_sites_with_term": len(union),
            "missed_by_zift": len(miss_u),
            "missed_share_pct": (100.0 * len(miss_u) / len(union)) if union else 0.0,
            "mechanical": "yes",
        })
        return out

    # exclude router/app-level for the repeated Task 2 comparison
    alias_no_ra = [r for r in alias_rows if r["form"] not in {"router_level", "app_level"}]
    full_no_ra = [r for r in full_rows if r["form"] not in {"router_level", "app_level"}]
    zift_no_ra = [r for r in zift if True]  # zift has no router/app sites by construction
    base_no_ra = [r for r in base if r.get("context_function") not in {"__router__"}]
    # baseline secondary router/app rows have context router/app names; drop by form inference:
    # baseline CSV has no form column; use v5 router/app contexts by matching task3 rows.
    base_keys_ra = {(r["repo"], r["file"], r["handler"], r["provider"]) for r in full_rows if r["form"] in {"router_level", "app_level"}}
    base_no_ra = [r for r in base if (r["repo"], r["file"], r["context_function"], r["provider"]) not in base_keys_ra]

    def compare(rows: list[dict], rule_keys: set[tuple], label: str) -> dict:
        keys = {(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows}
        missed = keys - rule_keys
        return {
            "comparison": label,
            "rule": "zift 0.2.1",
            "alias_sites": len(keys),
            "missed_sites": len(missed),
            "missed_share_pct": (100.0 * len(missed) / len(keys)) if keys else 0.0,
            "mechanical": "yes",
        }

    zkeys_no_ra = zkeys
    task2_repeat = [
        compare(alias_rows, zkeys, "alias-aware full, all forms"),
        compare(alias_no_ra, zkeys, "alias-aware full, excluding router/app-level"),
        compare(full_rows, zkeys, "alias-aware alias+router, all forms"),
        compare(full_no_ra, zkeys, "alias-aware alias+router, excluding router/app-level"),
    ]
    write_csv(OUT / "task2_repeat_no_router_app.csv", task2_repeat)

    terms = term_table(full_rows, "alias+router full")
    write_csv(OUT / "task2_term_shares.csv", terms)

    # Task 3 form table and matrix
    forms = ["default_param", "inline_annotated", "alias_annotated", "router_level", "app_level", "bare_class", "security", "other"]
    form_rows = []
    for form in forms:
        rows = [r for r in full_rows if r["form"] == form]
        if not rows and form == "app_level":
            # app-level only appears in baseline; still report a zero alias row
            pass
        form_rows.append({
            "form": form,
            "sites": len(rows),
            "handlers": len({(r["repo"], r["file"], r["handler"]) for r in rows}),
            "repos": len({r["repo"] for r in rows}),
            "seen_by_baseline": len({(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows if r["seen_baseline"] == "yes"}),
            "seen_by_zift": len({(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows if r["seen_zift"] == "yes"}),
            "missed_by_zift": len({(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows if r["seen_zift"] == "no"}),
            "mechanical": "yes",
        })
    write_csv(OUT / "task3_forms.csv", form_rows)

    matrix = []
    for form in forms:
        rows = [r for r in full_rows if r["form"] == form]
        matrix.append({
            "form": form,
            "alias_aware_sites": len(rows),
            "baseline_seen": len({(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows if r["seen_baseline"] == "yes"}),
            "zift_seen": len({(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows if r["seen_zift"] == "yes"}),
            "mechanical": "yes",
        })
    write_csv(OUT / "task3_matrix.csv", matrix)

    # 30 missed auth-term sites, label empty
    missed_auth = [r for r in full_rows if r["seen_zift"] == "no" and any(t in r["provider"].lower() for t in TERMS)]
    missed_auth.sort(key=lambda r: (r["repo"], r["file"], r["line"], r["handler"], r["provider"]))
    rng = random.Random(SEED)
    rng.shuffle(missed_auth)
    sample = []
    for i, r in enumerate(missed_auth[:30], start=1):
        lines = []
        try:
            lines = (SOURCE / r["repo"] / r["file"]).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            pass
        sample.append({
            "sample_id": i,
            "repo": r["repo"],
            "file": r["file"],
            "line": r["line"],
            "handler": r["handler"],
            "provider": r["provider"],
            "form": r["form"],
            "source_line": lines[r["line"] - 1].strip() if 0 < r["line"] <= len(lines) else "",
            "authorization_label": "",
            "selection_seed": SEED,
            "label_hidden": "yes",
            "mechanical": "yes",
        })
    write_csv(OUT / "task2_missed_auth_sample30.csv", sample)

    meta = {
        "task": "2-extra+3",
        "date": "2026-12-06",
        "commit": rq1.git_commit(),
        "seed": SEED,
        "alias_sites": len(alias_rows),
        "full_alias_router_sites": len(full_rows),
        "failures": failures,
        "note": "all numbers mechanical; no human check",
    }
    (OUT / "task2_extra_task3_metadata.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"alias_sites": len(alias_rows), "full_sites": len(full_rows), "failures": len(failures)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
