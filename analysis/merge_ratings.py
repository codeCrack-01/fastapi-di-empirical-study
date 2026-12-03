"""analysis/merge_ratings.py — merge filled review workbooks into one ledger.

Amendment 2 revised the kit mid-field. The registered draws were preserved
exactly, so the set of repositories in each arm is unchanged between kit
versions — only the column layout moved, because the machine columns were
relocated to a hidden `machine` sheet. That is what makes an in-flight merge
possible at all: every rating your collaborator already made lands on a row
that still exists, under the same repository.

Ratings are therefore carried across by repository name, never by row number.
Row numbers are not a safe key: they shift when rows are sorted, inserted, or
filtered, and a positional merge will silently attach a judgment to the wrong
repository. That failure is quiet — it produces a complete-looking table.

What this script will not do is present a merged ledger as if it came from one
kit. Every row records the `kit_version` it was collected under, and the
summary separates them. The instrument changed; the paper should say so.

Usage:
    .venv/bin/python analysis/merge_ratings.py A.xlsx [B.xlsx ...]
    .venv/bin/python analysis/merge_ratings.py --gate A.xlsx
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "peer_review_kit" / "merged"

RATER1 = "Zain Ahmed Khan"
RATER2 = "Yahya Ahmed"

# Columns present in kit v1 that were relocated to the machine sheet in v2.
# Audit mode restored AST_VERDICT and the v1 hint text to the visible-facing
# machine sheet, so v1 and v2 machine sheets now differ only by the added
# `RATER MODE` / corrected-signal columns. See `MACHINE_ONLY`.
V1_MACHINE_COLS = ("COMMIT", "AST_VERDICT", "TRIAGE HINT (not a verdict)")

ARM_SHEETS = {"AUDIT_80": "audit", "S3S4_200": "prevalence", "S3S4_CANDIDATES": "candidates"}

# Fields a rating row can carry, in ledger order. Per-arm extras (Arm 2a's
# taxonomy) are appended at merge time -- see LEDGER_TAIL.
LEDGER_FIELDS = ("REPO", "COMMIT", RATER1, RATER2, "FINAL", "WHAT KIND (if yes)", "NOTE")
LEDGER_TAIL = ("KIT VERSION(S)",)

# Arm 2a's answers. These are the rubrics Arms 1 and 2b are scored against, so
# dropping them would discard the instrument rather than the ratings.
ARM2A_FIELDS = ("MECHANISM", "IS THIS DI?", "LIBRARY / MECHANISM NAME", "EVIDENCE (file:line)")

# Present in the workbook, written by the builder, never by a rater. Differences
# between a v1 and a v2 file here are expected and informative -- they are the
# instrument change made visible -- so they are reported, not resolved.
#
# In audit mode the v2 machine sheet also carries the v1 label verbatim plus the
# corrected v2 signals side by side, so a v1/v2 machine diff is now expected on
# *every* row rather than being a red flag. `MACHINE_LABELS_AGREE` names the
# columns that must match if the two files really did show the same label.
MACHINE_ONLY = {"AST_VERDICT", "TRIAGE HINT (not a verdict)", "WHY FLAGGED",
                "LINK", "KEY", "KIT VERSION", "MACHINE SEES", "RATER MODE",
                "TRIAGE HINT (v1 text, not a verdict)",
                "MACHINE SEES (v2 text, not a verdict)",
                "MACHINE SIGNALS (not a verdict)", "MACHINE SIGNALS (v2 text, not a verdict)"}

# The label each rater was shown. `AST_VERDICT` is the audited claim; the v1 hint
# is the supporting text. In audit mode these are expected to be identical across
# versions, and the merge asserts it: a difference here would mean the two raters
# were shown different labels, which invalidates kappa as inter-rater agreement.
MACHINE_LABELS_AGREE = ("AST_VERDICT", "TRIAGE HINT (not a verdict)",
                        "TRIAGE HINT (v1 text, not a verdict)")

# v2 renamed the hint column to distinguish the reproduced v1 text from the
# corrected v2 text beside it. Both are the same audited label, so they collapse
# to one canonical field before comparison -- otherwise the mismatch check above
# would silently never fire, which is the exact failure it exists to catch.
LABEL_ALIAS = {
    "TRIAGE HINT (v1 text, not a verdict)": "TRIAGE HINT (not a verdict)",
}

HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(color="FFFFFF", bold=True, size=10)


def arm_of(path: Path) -> str:
    stem = path.stem
    for name in ARM_SHEETS:
        if name in stem:
            return name
    raise SystemExit(
        f"cannot tell which arm {path.name} belongs to; expected one of "
        + ", ".join(ARM_SHEETS)
        + " somewhere in the file name"
    )


def header_map(ws) -> dict[str, int]:
    return {str(c.value).strip(): c.column for c in ws[1] if c.value}


def read_rows(path: Path) -> tuple[str, str, list[dict]]:
    """Return (arm, kit_version, rows) from a filled workbook of either version.

    Kit version is detected from the layout rather than trusted from a file
    name: v2 carries a `machine` sheet with an explicit KIT VERSION column, v1
    carries the machine columns inline and has no such column.
    """
    arm = arm_of(path)
    wb = load_workbook(path, data_only=True)
    ws = wb[ARM_SHEETS[arm]]
    cols = header_map(ws)

    version = "unknown"
    commit_by_repo: dict[str, str] = {}
    label_by_repo: dict[str, dict] = {}
    if "machine" in wb.sheetnames:
        m = wb["machine"]
        mh = header_map(m)
        if "KIT VERSION" in mh:
            version = str(m.cell(row=2, column=mh["KIT VERSION"]).value or "unknown")
        if "REPO" in mh and "COMMIT" in mh:
            for r in range(2, m.max_row + 1):
                k = m.cell(row=r, column=mh["REPO"]).value
                if not k:
                    continue
                k = str(k)
                commit_by_repo[k] = str(m.cell(row=r, column=mh["COMMIT"]).value or "")
                # The audited label lives here in v2, so read it here. Without
                # this the label-mismatch check could never fire: the rating
                # sheet carries no machine columns, so `merge` would only ever
                # see the v1 file's inline copy and conclude the two raters
                # necessarily saw the same thing.
                for name, col in mh.items():
                    if name in MACHINE_LABELS_AGREE:
                        label_by_repo.setdefault(k, {})[LABEL_ALIAS.get(name, name)] = \
                            str(m.cell(row=r, column=col).value or "")
    if version == "unknown":
        version = "v1" if any(c in cols for c in V1_MACHINE_COLS) else "unknown"

    if "REPO" not in cols:
        raise SystemExit(f"{path.name}: no REPO column; is this the right sheet?")

    rows = []
    for r in range(2, ws.max_row + 1):
        repo = ws.cell(row=r, column=cols["REPO"]).value
        if not repo:
            continue
        # Take every value-bearing column, not a fixed list. A hardcoded list
        # silently dropped Arm 2a's taxonomy the first time this ran; reading
        # the header means an arm that gains a column cannot lose its data.
        row: dict = {}
        for name, col in cols.items():
            if name in ("#", "REPO"):
                continue
            row[name] = ws.cell(row=r, column=col).value
        row["REPO"] = str(repo)
        if "COMMIT" in cols:
            row["COMMIT"] = str(ws.cell(row=r, column=cols["COMMIT"]).value or "")
        else:
            # v2 keeps COMMIT on the machine sheet; carry it in, since it
            # is what pins a rating to a specific revision of the code.
            row["COMMIT"] = commit_by_repo.get(str(repo), "")
        # v2 shows the label on the machine sheet, v1 inline. Both land in the
        # same canonical field so the merge can compare what each rater saw.
        row.update(label_by_repo.get(str(repo), {}))
        rows.append(row)
    return arm, version, rows


def merge(files: list[Path]) -> tuple[dict[str, dict], dict]:
    """Merge by repository. Later files do not silently overwrite earlier ones."""
    by_arm: dict[str, dict[str, dict]] = {}
    provenance: dict = {
        "sources": [], "conflicts": [], "per_arm": {},
    }

    for path in files:
        arm, version, rows = read_rows(path)
        ledger = by_arm.setdefault(arm, {})
        stats = Counter()
        if version == "unknown":
            raise SystemExit(
                f"{path.name}: cannot tell which kit version this is. v2 carries a "
                f"'machine' sheet with a KIT VERSION column; v1 has machine columns "
                f"inline. Refusing to guess, because a mislabelled row would put a v1 "
                f"rating in a v2 count without warning."
            )

        for row in rows:
            repo = row["REPO"]
            entry = ledger.get(repo)
            if entry is None:
                entry = {"KIT VERSION": set()}
                ledger[repo] = entry
            # Only claim a kit version for this row if this file actually
            # carries a rating in it. A v2 file that has not been filled yet
            # contributes identity, not an answer, and recording it as v2 would
            # claim rows were collected under the new instrument when they were not.
            if any(row.get(f) not in (None, "") for f in (*LEDGER_FIELDS, *ARM2A_FIELDS)
                   if f not in ("REPO", "COMMIT", "FINAL")):
                entry["KIT VERSION"].add(version)
            # REPO is the join key, so it is always present even though the
            # ledger is already keyed by it; dropping it would leave a merged
            # sheet with no repository column to read.
            entry.setdefault("_fields", set()).update(
                f for f in row
                if row[f] not in (None, "") and f != "FINAL"
            )
            for field in row:
                if row.get(field) in (None, ""):
                    continue
                # Collapse the v2 alias before anything reads the field, so the
                # label-mismatch check compares like with like.
                field = LABEL_ALIAS.get(field, field)
                if field == "COMMIT":
                    entry["COMMIT"] = row["COMMIT"]
                    continue
                if field in ("FINAL", "_fields"):
                    continue
                # Machine columns are provenance, not ratings. They carry no
                # judgment, so a difference in them is a real finding about the
                # two kit builds, not a rater conflict to be silently resolved.
                if field in MACHINE_ONLY:
                    # The audited label is not just provenance, it is the shared
                    # thing both raters were shown. If it differs between files,
                    # kappa would be measuring agreement between two raters who
                    # saw different instruments, so refuse rather than merge.
                    if field in MACHINE_LABELS_AGREE and field in entry \
                            and entry[field] not in (None, "", row[field]):
                        raise SystemExit(
                            f"{path.name}: {arm}/{repo}: '{field}' differs from an "
                            f"earlier file ({entry[field]!r} vs {row[field]!r}). "
                            f"This is the label raters were shown; merging would make "
                            f"kappa meaningless. Check the files share an audit target."
                        )
                    if field in entry and entry[field] not in (None, "", row[field]):
                        stats["machine_diff"] += 1
                        provenance.setdefault("machine_diffs", []).append({
                            "arm": arm, "repo": repo, "field": field,
                            "kept": entry[field], "other": row[field],
                            "from": str(path),
                        })
                    entry.setdefault(field, row[field])
                    continue
                if entry.get(field) in (None, ""):
                    entry[field] = row[field]
                    stats[f"filled:{field}"] += 1
                elif entry[field] != row[field]:
                    stats["conflict"] += 1
                    provenance["conflicts"].append({
                        "arm": arm, "repo": repo, "field": field,
                        "kept": entry[field], "ignored": row[field],
                        "from": str(path),
                    })

        try:
            shown = str(path.relative_to(ROOT))
        except ValueError:
            shown = str(path)
        provenance["sources"].append({
            "file": shown,
            "arm": arm, "kit_version": version, "rows": len(rows), **dict(stats),
        })

    for arm, ledger in by_arm.items():
        versions = Counter()
        for e in ledger.values():
            for v in e["KIT VERSION"]:
                versions[v] += 1
        provenance["per_arm"][arm] = {
            "repos": len(ledger),
            "rows_by_kit_version": dict(versions),
            "rows_unrated": sum(1 for e in ledger.values() if not e["KIT VERSION"]),
            "rater1_filled": sum(1 for e in ledger.values() if e.get(RATER1)),
            "rater2_filled": sum(1 for e in ledger.values() if e.get(RATER2)),
            "both_filled": sum(1 for e in ledger.values() if e.get(RATER1) and e.get(RATER2)),
        }
    return by_arm, provenance


def consensus(a, b):
    if not a or not b:
        return None
    return a if a == b else "DISAGREE"


VALID = {"yes", "no", "unclear", ""}


def gate_estimators(rows: list[dict], expected: int | None = None) -> dict:
    """Arm 1 STOP decision, per the estimator fixed on the gate sheet.

    A MISS is a machine-called-S1 row where a human found DI. The machine called
    every Arm 1 row S1 by frame construction, so the human verdict is the whole
    signal. `unclear` is a permitted answer for the rater but is charged as a
    potential miss, because it does not confirm the machine's S1 either.

    Two guards, both because the failure modes are quiet:

    A partial sheet cannot clear the gate. E3 only grows as ratings arrive, so
    "proceed" is the one answer a half-filled sheet could still produce and
    would later be contradicted. The asymmetry is deliberate: a sheet that has
    already reached E3 >= 4 does report STOP, because that count can only rise.
    The guard suppresses premature clearance, never a warranted stop.

    Case and padding are normalised, so "Yes" and " YES " both count as yes.
    Anything else that is not a verdict -- "y", "maybe", "1", a pasted note --
    matches no verdict and would fall outside both the yes and the charged set,
    understating E3. Undercounting a miss count is the worst available error
    here, so such values are reported and the sheet is held rather than scored.
    """
    total = expected if expected is not None else len(rows)
    yes = {"yes"}
    charged = {"yes", "unclear"}
    e1 = e2 = e3 = 0
    disagree = 0
    unparsed: list[dict] = []
    for r in rows:
        a = str(r.get(RATER1) or "").strip().lower()
        b = str(r.get(RATER2) or "").strip().lower()
        for who, val in ((RATER1, a), (RATER2, b)):
            if val not in VALID:
                unparsed.append({"repo": r.get("REPO"), "rater": who, "value": val})
        if a in yes and b in yes:
            e1 += 1
        if (a in yes) or (b in yes):
            e2 += 1
        if (a in charged) or (b in charged):
            e3 += 1
        if a and b and a != b:
            disagree += 1

    r1 = sum(1 for r in rows if str(r.get(RATER1) or "").strip())
    r2 = sum(1 for r in rows if str(r.get(RATER2) or "").strip())
    complete = r1 == total and r2 == total

    if e3 >= 4:
        decision = "STOP"
    elif unparsed:
        decision = "HOLD — unrecognised answers present, see unparsed_answers"
    elif not complete:
        decision = "HOLD — sheet incomplete; E3 can only rise, so no clearance yet"
    else:
        decision = "proceed"

    return {
        "rows_total": total,
        "rater1_filled": r1,
        "rater2_filled": r2,
        "sheet_complete": complete,
        "E1_consensus_yes": e1,
        "E2_union_yes": e2,
        "E3_conservative": e3,
        "disagreements": disagree,
        "unparsed_answer_count": len(unparsed),
        "gate_rule": "STOP if E3 >= 4",
        "decision": decision,
        "unparsed_answers": unparsed[:20],
    }


def write_ledger(by_arm: dict[str, dict], provenance: dict) -> None:
    from openpyxl import Workbook

    OUT.mkdir(parents=True, exist_ok=True)
    for arm, ledger in by_arm.items():
        # Column order is derived from the data, so a field is present in the
        # ledger if and only if some file actually supplied it. Hardcoding this
        # is what dropped Arm 2a's taxonomy on the first run.
        seen: list[str] = []
        for repo in sorted(ledger):
            for f in ledger[repo].get("_fields", ()):
                if f not in seen:
                    seen.append(f)
        fields = [f for f in LEDGER_FIELDS if f in seen] + [f for f in seen if f not in LEDGER_FIELDS]

        wb = Workbook()
        ws = wb.active
        ws.title = "merged"
        ws.append(fields + list(LEDGER_TAIL))
        for c in range(1, len(fields) + len(LEDGER_TAIL) + 1):
            cell = ws.cell(row=1, column=c)
            cell.fill, cell.font = HDR_FILL, HDR_FONT
        for repo in sorted(ledger):
            e = ledger[repo]
            ws.append([e.get(f) for f in fields] + [",".join(sorted(e["KIT VERSION"]))])
        for i, f in enumerate(fields, start=1):
            ws.column_dimensions[get_column_letter(i)].width = min(
                40, max(10, int(len(f) * 0.95) + 6))
        ws.column_dimensions[get_column_letter(len(fields) + 1)].width = 16
        ws.freeze_panes = "A2"
        path = OUT / f"{arm}_MERGED.xlsx"
        wb.save(path)
        print(f"  wrote {path.relative_to(ROOT)}  ({len(ledger)} repos, {len(fields)} fields)")

    (OUT / "provenance.json").write_text(json.dumps(provenance, indent=2, default=str))
    print(f"  wrote {(OUT / 'provenance.json').relative_to(ROOT)}")


def main(argv: list[str]) -> None:
    args = [a for a in argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    files = [Path(a).resolve() for a in args]
    for f in files:
        if not f.exists():
            raise SystemExit(f"no such file: {f}")

    by_arm, provenance = merge(files)

    print("SOURCES")
    for s in provenance["sources"]:
        extra = ", ".join(f"{k.split(':')[1]}={v}" for k, v in s.items()
                          if k.startswith("filled:"))
        print(f"  {s['file']}")
        print(f"     arm={s['arm']}  kit={s['kit_version']}  rows={s['rows']}  {extra}")
        if s.get("conflict"):
            print(f"     {s['conflict']} conflict(s) recorded, see provenance.json")

    print("\nPROVENANCE BY ARM")
    for arm, p in provenance["per_arm"].items():
        vs = ", ".join(f"{k}:{v}" for k, v in sorted(p["rows_by_kit_version"].items())) or "none"
        print(f"  {arm}: {p['repos']} repos | rows rated under each kit version -> {vs}")
        print(f"     rater1={p['rater1_filled']}  rater2={p['rater2_filled']}  "
              f"both={p['both_filled']}  unrated={p['rows_unrated']}")
        mixed = len(p["rows_by_kit_version"]) > 1
        print(f"     mixed-version arm: {mixed}"
              + ("  <- report this; the instrument changed mid-field"
                 if mixed else ""))
        if p["rows_unrated"]:
            print(f"     {p['rows_unrated']} row(s) have no rating from any file")

    if provenance.get("machine_diffs"):
        print("\nMACHINE-COLUMN DIFFERENCES (v1 vs v2 builds, not rater conflicts)")
        print(f"  {len(provenance['machine_diffs'])} difference(s); see provenance.json")
        for d in provenance["machine_diffs"][:5]:
            print(f"    {d['repo']}  {d['field']}: {d['kept']!r} vs {d['other']!r}")

    if provenance["conflicts"]:
        print("\nRATER CONFLICTS (same field, two different answers, both files kept first)")
        print(f"  {len(provenance['conflicts'])} conflict(s); see provenance.json")
        for c in provenance["conflicts"][:5]:
            print(f"    {c['repo']}  {c['field']}: kept {c['kept']!r}, ignored {c['ignored']!r}")

    if "AUDIT_80" in by_arm:
        print("\nARM 1 GATE (estimator fixed before rating)")
        for k, v in gate_estimators(list(by_arm["AUDIT_80"].values())).items():
            print(f"  {k:24s} {v}")

    write_ledger(by_arm, provenance)


if __name__ == "__main__":
    main(sys.argv)
