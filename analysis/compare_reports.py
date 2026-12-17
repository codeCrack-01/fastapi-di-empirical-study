#!/usr/bin/env python3
"""Compare two corpus report sets, repo by repo, for the S3 form upgrade.

`reextract_corpus.py --out` produces a new report set but its built-in verify
compares against the *frozen* 0.2 set. The S3 upgrade needs the previous
*current* set (`corpus/reports_v0.4`, internally schema 0.2 / extractor 0.2.1)
as the baseline, so this compares an arbitrary old/new pair
over the accepted manifest and answers the questions the change has to justify:

  * did the S1/S2/S3/S4 distribution move, and which repositories moved where
    (the old -> new transition table)?
  * how many S3 sites and S3 repositories are there per evidence type, so the
    new bucket can be audited rather than trusted as a single number?
  * does the total still partition the accepted set (the invariant the taxonomy
    must satisfy)?
  * did anything outside S3 change unexpectedly (schema, errors, coverage)?

It never writes into either report directory.

Usage
-----
    uv run python analysis/compare_reports.py \
        --old corpus/reports_v0.4 --new corpus/reports_v0.5 \
        --out analysis/out/compare_v0.4_v0.5.json
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extractor"))

from models import RepoReport  # noqa: E402
from verdict import classify_report  # noqa: E402

MANIFEST = ROOT / "corpus" / "manifest.json"

# Evidence kinds the S3 upgrade introduced, in the order they should be read.
FORM_KINDS = (
    "constructor_injection",
    "setter_injection",
    "attribute_injection",
    "interface_injection",
)
RECORDED_KINDS = FORM_KINDS + ("service_locator",)
# Kinds added by the S3 form upgrade; stripping them from a new report yields
# the counterfactual "new extractor, old S3 rules" label.
STRIP_KINDS = set(RECORDED_KINDS)


def accepted_stems() -> list[str]:
    manifest = json.loads(MANIFEST.read_text())
    return [r["full_name"].replace("/", "__") for r in manifest["accepted"]]


def load(directory: Path, stem: str) -> dict | None:
    path = directory / f"{stem}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def label_of(report: dict) -> str:
    return classify_report(RepoReport.model_validate(report)).label


def site_kinds(report: dict) -> collections.Counter:
    counts: collections.Counter = collections.Counter()
    for fr in report.get("file_details", []):
        for site in fr.get("manual_di_sites") or []:
            counts[site.get("kind", "?")] += 1
    return counts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--old", default="corpus/reports_v0.4")
    ap.add_argument("--new", default="corpus/reports_v0.5")
    ap.add_argument("--out", default="analysis/out/compare_reports.json")
    args = ap.parse_args()

    old_dir = ROOT / args.old
    new_dir = ROOT / args.new
    for d in (old_dir, new_dir):
        if not d.is_dir():
            print(f"no such directory: {d}", file=sys.stderr)
            return 2

    stems = accepted_stems()
    print(f"accepted set: {len(stems)} repositories")
    print(f"  old: {old_dir}")
    print(f"  new: {new_dir}\n")

    old_labels: collections.Counter = collections.Counter()
    new_labels: collections.Counter = collections.Counter()
    ctrl_labels: collections.Counter = collections.Counter()
    transitions: collections.Counter = collections.Counter()
    ctrl_transitions: collections.Counter = collections.Counter()
    old_kind_repos: collections.Counter = collections.Counter()
    new_kind_repos: collections.Counter = collections.Counter()
    old_kind_sites: collections.Counter = collections.Counter()
    new_kind_sites: collections.Counter = collections.Counter()
    moved: list[dict] = []
    schema_new: collections.Counter = collections.Counter()
    missing_old = missing_new = 0
    s3_new_repos = 0

    for stem in stems:
        old = load(old_dir, stem)
        new = load(new_dir, stem)
        if old is None:
            missing_old += 1
        if new is None:
            missing_new += 1
        if old is None or new is None:
            continue

        ol, nl = label_of(old), label_of(new)
        old_labels[ol] += 1
        new_labels[nl] += 1
        transitions[(ol, nl)] += 1
        schema_new[new.get("schema_version", "?")] += 1
        if nl == "S3":
            s3_new_repos += 1

        # Counterfactual of the NEW run with the added form/service-locator
        # evidence stripped. Because it shares the new run's aggregate counts,
        # control -> new isolates the form upgrade itself, separate from any
        # other difference between the old and new extractor.
        control = json.loads(json.dumps(new))
        for fd in control.get("file_details", []):
            fd["manual_di_sites"] = [
                s for s in (fd.get("manual_di_sites") or [])
                if s.get("kind") not in STRIP_KINDS
            ]
        cl = classify_report(RepoReport.model_validate(control)).label
        ctrl_labels[cl] += 1
        ctrl_transitions[(cl, nl)] += 1

        ok = site_kinds(old)
        nk = site_kinds(new)
        for kind in RECORDED_KINDS:
            if ok.get(kind):
                old_kind_repos[kind] += 1
            if nk.get(kind):
                new_kind_repos[kind] += 1
            old_kind_sites[kind] += ok.get(kind, 0)
            new_kind_sites[kind] += nk.get(kind, 0)

        if ol != nl:
            moved.append({
                "repo": stem,
                "old": ol,
                "new": nl,
                "new_forms": sorted(k for k in FORM_KINDS if nk.get(k)),
                "old_forms": sorted(k for k in FORM_KINDS if ok.get(k)),
            })

    total = sum(new_labels.values())
    print("distribution (accepted set)")
    print(f"  {'label':<5}{'old':>8}{'new':>8}{'delta':>8}{'control':>10}")
    for lab in ("S1", "S2", "S3", "S4"):
        print(f"  {lab:<5}{old_labels[lab]:>8}{new_labels[lab]:>8}"
              f"{new_labels[lab] - old_labels[lab]:>+8}{ctrl_labels[lab]:>10}")
    print(f"  {'total':<5}{sum(old_labels.values()):>8}{total:>8}")
    print(f"\npartition invariant (new)   holds: {total == len(stems)}")
    print(f"schema_version of new set: {dict(schema_new)}")
    print(f"missing old/new reports : {missing_old}/{missing_new}")

    print(f"\nISOLATED form effect (control -> new), repositories moved: "
          f"{sum(c for (a, b), c in ctrl_transitions.items() if a != b)}")
    for (a, b), count in sorted(ctrl_transitions.items()):
        if a != b:
            print(f"  {a} -> {b}: {count}")

    print(f"\ntransitions old -> new, repositories that moved: {len(moved)}")
    print(f"  {'old':<5}{'new':<5}{'n':>6}")
    for (o, n), count in sorted(transitions.items()):
        marker = "  <-" if o != n else ""
        print(f"  {o:<5}{n:<5}{count:>6}{marker}")

    print("\nS3 evidence by type (repos with >=1 / total sites)")
    print(f"  {'kind':<24}{'old r':>7}{'new r':>7}{'old s':>9}{'new s':>9}")
    for kind in RECORDED_KINDS:
        print(f"  {kind:<24}{old_kind_repos[kind]:>7}{new_kind_repos[kind]:>7}"
              f"{old_kind_sites[kind]:>9}{new_kind_sites[kind]:>9}")

    summary = {
        "old_dir": str(args.old),
        "new_dir": str(args.new),
        "accepted": len(stems),
        "old_labels": dict(old_labels),
        "new_labels": dict(new_labels),
        "control_labels": dict(ctrl_labels),
        "transitions": {f"{o}->{n}": c for (o, n), c in sorted(transitions.items())},
        "control_transitions": {
            f"{o}->{n}": c for (o, n), c in sorted(ctrl_transitions.items())
        },
        "new_kind_repos": dict(new_kind_repos),
        "new_kind_sites": dict(new_kind_sites),
        "old_kind_repos": dict(old_kind_repos),
        "old_kind_sites": dict(old_kind_sites),
        "s3_new_repos": s3_new_repos,
        "moved": moved,
    }
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
