"""probe_errors.py — scan steady/*/run.csv on the box, count window requests and
errors per strategy, and write probe_error_counts.json (compact artifact to pull
back instead of the raw k6 CSVs).

Denominator  = rows with metric_name=lat_window_measure (requests in the 30s
               steady window at constant target rate).
Numerator    = rows with metric_name=http_req_failed and value=1.000000
               (responses k6 marked as failures, expected_response=false).
Writes: {strategy: {"n_runs": .., "requests": .., "errors": ..}}
"""
from __future__ import annotations

import csv
import glob
import json
import pathlib

ROOT = pathlib.Path("/opt/rgt/experiment/results")


def main() -> None:
    counts: dict[str, dict] = {}
    dirs = sorted(glob.glob(str(ROOT / "steady/*-s*.A.390*")))
    if not dirs:
        dirs = sorted(glob.glob(str(ROOT / "steady/*")))
    for d in dirs:
        name = pathlib.Path(d).name
        strategy = name.split("-s")[1].split(".")[0]
        c = counts.setdefault(strategy, {"n_runs": 0, "requests": 0, "errors": 0})
        c["n_runs"] += 1
        with open(pathlib.Path(d) / "run.csv") as f:
            for row in csv.DictReader(f):
                m = row["metric_name"]
                if m == "lat_window_measure":
                    c["requests"] += 1
                elif m == "http_req_failed" and row["metric_value"] == "1.000000":
                    c["errors"] += 1
    out = ROOT / "probe_error_counts.json"
    out.write_text(json.dumps(counts, indent=2, sort_keys=True))
    print(out)
    print(json.dumps(counts, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()