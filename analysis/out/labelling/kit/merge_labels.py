#!/usr/bin/env python3
"""Report agreement between two completed rater sheets. Writes no merged file."""
from __future__ import annotations
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path


def load_sheet(path: Path):
    with path.open(newline='', encoding='utf-8-sig') as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise SystemExit(f'{path}: empty CSV or missing header')
        required = {'row_id', 'application', 'provider_name', 'definition_file',
                    'definition_line', 'provider_kind', 'is_authorization', 'reason'}
        missing = sorted(required - set(reader.fieldnames))
        if missing:
            raise SystemExit(f'{path}: missing required columns: {", ".join(missing)}')
        rows = list(reader)
    if not rows:
        raise SystemExit(f'{path}: sheet has no data rows')
    return rows


def row_label(row):
    rid = (row.get('row_id') or '').strip()
    app = (row.get('application') or '').strip()
    prov = (row.get('provider_name') or '').strip()
    return f'{rid} ({app} / {prov})' if app or prov else (rid or '<no row_id>')


def md(s: str) -> str:
    return (s or '').replace('\r', ' ').replace('\n', ' ').replace('|', '\\|')


def main() -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description='Report agreement between two completed rater sheets.')
    ap.add_argument('rater_a', nargs='?', default=str(here / 'rater_zain.csv'),
                    help='first completed rater CSV (default: rater_zain.csv beside this script)')
    ap.add_argument('rater_b', nargs='?', default=str(here / 'rater_yahya.csv'),
                    help='second completed rater CSV (default: rater_yahya.csv beside this script)')
    args = ap.parse_args()
    pa, pb = Path(args.rater_a), Path(args.rater_b)

    ra, rb = load_sheet(pa), load_sheet(pb)

    # Refuse empty is_authorization cells before doing any agreement work.
    empties = []
    for path, rows in ((pa, ra), (pb, rb)):
        bad = [row_label(r) for r in rows if not (r.get('is_authorization') or '').strip()]
        if bad:
            empties.append((path, bad))
    if empties:
        print('Refusing to run: `is_authorization` is empty in one or both sheets.', file=sys.stderr)
        for path, bad in empties:
            print(f'\n{path} ({len(bad)} empty rows):', file=sys.stderr)
            for label in bad:
                print(f'  - {label}', file=sys.stderr)
        return 1

    ids_a = [(r.get('row_id') or '').strip() for r in ra]
    ids_b = [(r.get('row_id') or '').strip() for r in rb]
    if len(ra) != len(rb):
        print(f'Refusing to run: row counts differ ({len(ra)} vs {len(rb)}).', file=sys.stderr)
        return 1
    if ids_a != ids_b:
        first = next((i for i, (x, y) in enumerate(zip(ids_a, ids_b), 1) if x != y), None)
        print('Refusing to run: row_id values or row order differ between sheets.', file=sys.stderr)
        if first:
            print(f'First difference at data row {first}: {ids_a[first-1]!r} vs {ids_b[first-1]!r}', file=sys.stderr)
        return 1
    if len(set(ids_a)) != len(ids_a):
        print('Refusing to run: duplicate row_id values in the sheets.', file=sys.stderr)
        return 1

    n = len(ra)
    labels_a = [(r.get('is_authorization') or '').strip() for r in ra]
    labels_b = [(r.get('is_authorization') or '').strip() for r in rb]
    matches = sum(a == b for a, b in zip(labels_a, labels_b))
    disagreements = [i for i, (a, b) in enumerate(zip(labels_a, labels_b)) if a != b]
    raw = matches / n

    ca = Counter(labels_a)
    cb = Counter(labels_b)
    categories = sorted(set(ca) | set(cb))
    pe = sum((ca.get(c, 0) / n) * (cb.get(c, 0) / n) for c in categories)
    if abs(1.0 - pe) < 1e-12:
        kappa = None
    else:
        kappa = (raw - pe) / (1.0 - pe)

    print(f'Sheet A: {pa}')
    print(f'Sheet B: {pb}')
    print(f'Rows: {n}')
    print(f'Raw agreement: {100.0 * raw:.2f}% ({matches}/{n})')
    if kappa is None:
        print("Cohen's kappa: undefined (expected disagreement is 0; both raters used one identical label)")
    else:
        print(f"Cohen's kappa: {kappa:.4f}")
    print(f'Disagreements: {len(disagreements)}')

    if disagreements:
        print()
        print('| Row ID | Application | Provider | Definition | Label A | Reason A | Label B | Reason B |')
        print('|---|---|---|---|---|---|---|---|')
        name_a = pa.stem
        name_b = pb.stem
        for i in disagreements:
            x, y = ra[i], rb[i]
            definition = f'{x.get("definition_file", "")}:{x.get("definition_line", "")}'
            print('| ' + ' | '.join([
                md(x.get('row_id', '')),
                md(x.get('application', '')),
                md(x.get('provider_name', '')),
                md(definition),
                md(labels_a[i]),
                md(x.get('reason', '')),
                md(labels_b[i]),
                md(y.get('reason', '')),
            ]) + ' |')
        print()
        print(f'Columns A/B come from: {name_a} / {name_b}')
    else:
        print('No disagreeing rows.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
