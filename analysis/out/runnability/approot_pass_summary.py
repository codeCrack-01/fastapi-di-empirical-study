"""Summarise the app-root correction pass against the original restoration."""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "analysis/out/runnability"


def main() -> int:
    with (OUT / "attempts.csv").open(newline="") as fh:
        bands = {(r["repo"], r["cell"]): r["band"] for r in csv.DictReader(fh)}

    original = [json.loads(l) for l in (OUT / "restoration_results.jsonl").read_text().splitlines() if l.strip()]
    fails = [r for r in original if not r.get("recovery")]
    pass_rows = []
    if (OUT / "approot_pass.jsonl").is_file():
        pass_rows = [json.loads(l) for l in (OUT / "approot_pass.jsonl").read_text().splitlines() if l.strip()]
    done = {(r["repo"], r["cell"]): r for r in pass_rows}
    succ = [r for r in pass_rows if r.get("success")]

    baseline_usable = sum(1 for r in original if r.get("recovery")) + 15
    # 15 baseline usable attempts are not in restoration_results.jsonl
    new_total = baseline_usable + len(succ)

    def band_counts(recovered):
        out = defaultdict(lambda: [0, 0])  # retried, recovered
        for r in fails:
            b = bands.get((r["repo"], r["cell"]), "")
            out[b][0] += 1
            if (r["repo"], r["cell"]) in recovered:
                out[b][1] += 1
        return out

    recovered = {(r["repo"], r["cell"]) for r in succ}
    bc = band_counts(recovered)
    # original usable by band: 9/53, 5/27, 1/8
    base_band = {"0": [53, 9], "1-9": [27, 5], "10+": [8, 1]}

    lines = []
    lines.append("# App-root correction pass — summary\n")
    lines.append(f"Population: **{len(fails)}** no-recovery attempts "
                 f"(install {sum(1 for r in fails if not r['install_ok'])}, "
                 f"probe {sum(1 for r in fails if r['install_ok'])}).\n")
    lines.append(f"Processed in this pass: **{len(pass_rows)}/{len(fails)}**. "
                 f"Recovered: **{len(succ)}**.\n")
    lines.append("## Totals\n")
    lines.append("| Metric | Original | New |")
    lines.append("|---|---:|---:|")
    lines.append(f"| Usable non-T attempts | 29/88 (33.0%) | **{new_total}/88 ({100*new_total/88:.1f}%)** |")
    lines.append(f"| Recoveries from the 59 | — | **{len(succ)}/{len(fails)} ({100*len(succ)/len(fails):.1f}%)** |")
    lines.append("")
    lines.append("## By band\n")
    lines.append("| Band | Retried | Recovered | Original usable | New usable |")
    lines.append("|---|---:|---:|---:|---:|")
    for b in ["0", "1-9", "10+"]:
        n, rec = bc[b]
        den, base = base_band[b]
        lines.append(f"| {b} | {n} | {rec} | {base}/{den} | **{base+rec}/{den} ({100*(base+rec)/den:.1f}%)** |")
    lines.append("")
    lines.append("## By original failure type\n")
    lines.append("| Original failure | n | Recovered | Rate |")
    lines.append("|---|---:|---:|---:|")
    for kind in ("install", "probe"):
        group = [r for r in fails if (("install" if not r["install_ok"] else "probe") == kind)]
        rec = sum(1 for r in group if (r["repo"], r["cell"]) in recovered)
        lines.append(f"| {kind} | {len(group)} | {rec} | {100*rec/len(group):.1f}% |")
    lines.append("")
    lines.append("## Recovery category\n")
    lines.append("| Category | n |")
    lines.append("|---|---:|")
    for k, v in Counter(r.get("category") for r in succ).most_common():
        lines.append(f"| {k} | {v} |")
    lines.append("")
    lines.append("`path_only` is the cleanest: app-root or probe-root change only. "
                 "`local_path` adds a local package directory. `missing_dep` adds an "
                 "extra package install. `env_fix` needs a dummy import-time environment.\n")
    lines.append("## Recovered repositories\n")
    lines.append("| Repo | Band | Entry | Routes | Category |")
    lines.append("|---|---|---|---:|---|")
    for r in sorted(succ, key=lambda x: (x.get("band", ""), x["repo"])):
        lines.append(f"| `{r['repo']}` | {r.get('band','')} | `{r.get('entry')}` | {r.get('route_count')} | {r.get('category')} |")
    lines.append("")
    lines.append("## Still unrecovered\n")
    rest = [r for r in pass_rows if not r.get("success")]
    lines.append(f"{len(rest)} processed failures, plus {len(fails)-len(pass_rows)} not yet processed.\n")
    for r in sorted(rest, key=lambda x: x["repo"]):
        lines.append(f"- `{r['repo']}` — {r.get('category')} — {r.get('note','')}")
    text = "\n".join(lines) + "\n"
    (OUT / "approot_pass_summary.md").write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
