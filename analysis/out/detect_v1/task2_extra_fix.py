#!/usr/bin/env python3
"""Reclassify router/app additions and recompute Task 2 extras + Task 3 tables."""
from __future__ import annotations

import csv, json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "analysis" / "out" / "detect_v1"
V5 = ROOT / "corpus" / "reports_v0.5"
SOURCE = ROOT / "study_repos" / "corpus"
SEED = 42
TERMS = ["user", "auth", "permission", "admin", "role", "token", "security", "scope"]
FORMS = ["default_param", "inline_annotated", "alias_annotated", "router_level", "app_level", "bare_class", "security", "other"]


def write_csv(path, rows, fields=None):
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = fields or list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    alias = list(csv.DictReader((OUT / "task2_sites_alias_aware.csv").open()))
    full = list(csv.DictReader((OUT / "task3_sites_full.csv").open()))
    alias_keys = {(r["repo"], r["file"], r["handler"], r["provider"]) for r in alias}

    # app-level providers per repo from v5 app_dep_calls
    app_deps = set()
    for p in V5.glob("*.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        stem = d["repo"]["name"]
        for fr in d.get("file_details", []):
            if fr.get("is_test"):
                continue
            for ac in fr.get("app_dep_calls", []):
                for dep in ac.get("dependencies", []):
                    app_deps.add((stem, dep))

    for r in full:
        key = (r["repo"], r["file"], r["handler"], r["provider"])
        if r["form"] == "other" and key not in alias_keys:
            r["form"] = "app_level" if (r["repo"], r["provider"]) in app_deps else "router_level"

    write_csv(OUT / "task3_sites_full.csv", sorted(full, key=lambda r: (r["repo"], r["file"], r["line"], r["handler"], r["provider"])))

    # forms and matrix
    form_rows = []
    for form in FORMS:
        rows = [r for r in full if r["form"] == form]
        keys = {(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows}
        form_rows.append({
            "form": form, "sites": len(keys),
            "handlers": len({(r["repo"], r["file"], r["handler"]) for r in rows}),
            "repos": len({r["repo"] for r in rows}),
            "seen_by_baseline": len({(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows if r["seen_baseline"] == "yes"}),
            "seen_by_zift": len({(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows if r["seen_zift"] == "yes"}),
            "missed_by_zift": len({(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows if r["seen_zift"] == "no"}),
            "mechanical": "yes",
        })
    write_csv(OUT / "task3_forms.csv", form_rows)
    write_csv(OUT / "task3_matrix.csv", [{
        "form": r["form"], "alias_aware_sites": r["sites"],
        "baseline_seen": r["seen_by_baseline"], "zift_seen": r["seen_by_zift"],
        "mechanical": "yes",
    } for r in form_rows])

    # term shares
    def term_table(rows, label):
        out = []
        for term in TERMS:
            sites = [r for r in rows if term in r["provider"].lower()]
            missed = [r for r in sites if r["seen_zift"] == "no"]
            out.append({
                "universe": label, "term": term,
                "total_sites_with_term": len(sites), "missed_by_zift": len(missed),
                "missed_share_pct": (100.0 * len(missed) / len(sites)) if sites else 0.0,
                "mechanical": "yes",
            })
        union = [r for r in rows if any(t in r["provider"].lower() for t in TERMS)]
        miss_u = [r for r in union if r["seen_zift"] == "no"]
        out.append({
            "universe": label, "term": "UNION_AUTH_TERMS",
            "total_sites_with_term": len(union), "missed_by_zift": len(miss_u),
            "missed_share_pct": (100.0 * len(miss_u) / len(union)) if union else 0.0,
            "mechanical": "yes",
        })
        return out
    terms = term_table(full, "alias+router full")
    write_csv(OUT / "task2_term_shares.csv", terms)

    # Task 2 repeat: all, and excluding router/app
    zift = list(csv.DictReader((OUT / "task2_sites_zift_0.2.1.csv").open()))
    zkeys = {(r["repo"], r["file"], r["context_function"], r["provider"]) for r in zift}
    def compare(rows, label):
        keys = {(r["repo"], r["file"], r["handler"], r["provider"]) for r in rows}
        missed = keys - zkeys
        return {
            "comparison": label, "rule": "zift 0.2.1",
            "alias_sites": len(keys), "missed_sites": len(missed),
            "missed_share_pct": (100.0 * len(missed) / len(keys)) if keys else 0.0,
            "mechanical": "yes",
        }
    no_ra = [r for r in full if r["form"] not in {"router_level", "app_level"}]
    write_csv(OUT / "task2_repeat_no_router_app.csv", [
        compare(full, "alias+router full, all forms"),
        compare(no_ra, "alias+router full, excluding router/app-level"),
    ])

    # 30 missed auth-term sample
    missed_auth = [r for r in full if r["seen_zift"] == "no" and any(t in r["provider"].lower() for t in TERMS)]
    missed_auth.sort(key=lambda r: (r["repo"], r["file"], r["line"], r["handler"], r["provider"]))
    rng = random.Random(SEED); rng.shuffle(missed_auth)
    sample = []
    for i, r in enumerate(missed_auth[:30], start=1):
        lines = []
        try:
            lines = (SOURCE / r["repo"] / r["file"]).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            pass
        lineno = int(r["line"])
        sample.append({
            "sample_id": i, "repo": r["repo"], "file": r["file"], "line": lineno,
            "handler": r["handler"], "provider": r["provider"], "form": r["form"],
            "source_line": lines[lineno - 1].strip() if 0 < lineno <= len(lines) else "",
            "authorization_label": "", "selection_seed": SEED, "label_hidden": "yes",
            "mechanical": "yes",
        })
    write_csv(OUT / "task2_missed_auth_sample30.csv", sample)
    print("updated")


if __name__ == "__main__":
    main()
