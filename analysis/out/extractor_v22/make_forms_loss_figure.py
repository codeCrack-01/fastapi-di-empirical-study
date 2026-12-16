"""Generate the combined Table 1 / Table 5 declaration-form and loss figure."""
from __future__ import annotations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parents[3]
OUTDIR = ROOT / "analysis/out/extractor_v22/figures"
OUTDIR.mkdir(parents=True, exist_ok=True)

# Panel A: Table 1 (working_paper.md, Table 1).
# (form, repositories, share_pct, sites_or_None, group)
# group: follow = declaration names the provider; cannot = declaration does not name it;
#        other = outside the framework mechanism.
forms = [
    ("Named provider in a parameter default", 1371, 62.9, 98243, "follow"),
    ("Provider that releases a resource", 759, 34.8, 1003, "follow"),
    ("Named provider in a type annotation", 384, 17.6, 12478, "follow"),
    ("Provider produced by a function call", 200, 9.2, 7490, "cannot"),
    ("Provider that reads application state", 169, 7.8, 489, "cannot"),
    ("Provider declared through the security helper", 104, 4.8, 620, "follow"),
    ("Third-party container", 7, 0.3, None, "other"),
    ("Callable object as the provider", 4, 0.2, 7, "cannot"),
]

# Panel B: Table 5 (working_paper.md, Table 5).
# (category, pairs_lost, share_pct, group)
losses = [
    ("Provider produced by a function call", 298, 63.0, "cannot"),
    ("No declaration-level signature", 160, 33.8, "other"),
    ("Callable object as the provider", 15, 3.2, "cannot"),
    ("Provider that reads application state", 0, 0.0, "cannot"),
    ("Every other form in Table 1", 0, 0.0, "follow"),
]

sns.set_theme(style="whitegrid", context="paper", font_scale=0.9)
palette = sns.color_palette("colorblind")
colors = {
    "follow": palette[0],   # blue
    "cannot": palette[1],   # orange
    "other": palette[7],    # gray
}
hatches = {"follow": "", "cannot": "///", "other": "\\\\"}
group_names = {
    "follow": "Reader can follow declaration",
    "cannot": "Reader cannot follow declaration",
    "other": "Other / no declaration signature",
}

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.1, 5.5), gridspec_kw={"height_ratios": [1.55, 1.0]})

# Panel A
y1 = list(range(len(forms)))
bars1 = ax1.barh(
    y1,
    [x[2] for x in forms],
    color=[colors[x[4]] for x in forms],
    edgecolor="white",
    linewidth=0.6,
    height=0.68,
)
for bar, row in zip(bars1, forms):
    bar.set_hatch(hatches[row[4]])
    if row[3] is None:
        note = f"{row[1]:,} repos · n/a sites"
    else:
        note = f"{row[1]:,} repos · {row[3]:,} sites"
    ax1.text(row[2] + 0.9, bar.get_y() + bar.get_height() / 2, note,
             va="center", ha="left", fontsize=6.9, color="#333333")
ax1.set_yticks(y1)
ax1.set_yticklabels([x[0] for x in forms])
ax1.invert_yaxis()
ax1.set_xlim(0, 78)
ax1.set_xlabel("Share of repositories (%)")
ax1.set_title("A  Declaration forms across 2,179 repositories", loc="left", fontsize=9.5, fontweight="bold")
ax1.grid(axis="x", color="#dddddd", linewidth=0.6)
ax1.grid(axis="y", visible=False)
ax1.set_axisbelow(True)

# Panel B
y2 = list(range(len(losses)))
bars2 = ax2.barh(
    y2,
    [x[2] for x in losses],
    color=[colors[x[3]] for x in losses],
    edgecolor="white",
    linewidth=0.6,
    height=0.64,
)
for bar, row in zip(bars2, losses):
    bar.set_hatch(hatches[row[3]])
    xpos = row[2] + 0.9 if row[2] > 0 else 0.7
    ax2.text(xpos, bar.get_y() + bar.get_height() / 2,
             f"{row[1]} pairs ({row[2]:.1f}%)", va="center", ha="left",
             fontsize=6.9, color="#333333")
ax2.set_yticks(y2)
ax2.set_yticklabels([x[0] for x in losses])
ax2.invert_yaxis()
ax2.set_xlim(0, 78)
ax2.set_xlabel("Share of unresolved pairs (%)")
ax2.set_title("B  Share of unresolved pairs lost by declaration form", loc="left", fontsize=9.5, fontweight="bold")
ax2.grid(axis="x", color="#dddddd", linewidth=0.6)
ax2.grid(axis="y", visible=False)
ax2.set_axisbelow(True)

# Shared legend using proxy handles.
from matplotlib.patches import Patch
handles = [Patch(facecolor=colors[k], edgecolor="#555555", hatch=hatches[k], label=group_names[k])
           for k in ("follow", "cannot", "other")]
fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False,
           bbox_to_anchor=(0.5, 1.02), fontsize=7.5, handlelength=1.4, columnspacing=1.0)

fig.tight_layout(pad=0.5, rect=(0, 0, 1, 0.96))
fig.savefig(OUTDIR / "fig_forms_loss.pdf", bbox_inches="tight")
fig.savefig(OUTDIR / "fig_forms_loss.png", dpi=300, bbox_inches="tight")
print("wrote", OUTDIR / "fig_forms_loss.pdf", OUTDIR / "fig_forms_loss.png")
