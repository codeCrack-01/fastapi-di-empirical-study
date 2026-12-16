"""Generate the per-application recovery figure (Table 2 replacement) with seaborn."""
from __future__ import annotations
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[3]
CSV = ROOT / "analysis/out/extractor_v22/task_c_recovery_per_app.csv"
OUTDIR = ROOT / "analysis/out/extractor_v22/figures"
OUTDIR.mkdir(parents=True, exist_ok=True)

LABELS = {
    "AmitabhainArunachala__dharma_swarm": "dharma_swarm",
    "ChrysFu__hermes-feishu-a2a": "hermes-feishu-a2a",
    "Ciiceronee__Ciiceronee": "Ciiceronee",
    "Garrettc123__APEX-AI-ENGINE": "APEX-AI-ENGINE",
    "Mmodarre__Lakehouse_Plumber": "Lakehouse_Plumber",
    "Secure-Sleuths__DHRUVA": "Secure-Sleuths",
    "SquidSec__SquidC5": "SquidC5",
    "Tanishpd__linkedin-insights-microservice": "linkedin-insights-microservice",
    "Tanush-Jain__kelan": "kelan",
    "Thepizzapie__BuildersGate": "BuildersGate",
    "amanjha7783__ai-crime-analytics-platform": "ai-crime-analytics-platform",
    "breim__TAlib-altcoins-api": "TAlib-altcoins-api",
    "edp5__kompagnon-algo": "kompagnon-algo",
    "ejupi-djenis30__careeros-local": "careeros-local",
    "gowrishacv__azure-ai-agent-poc": "azure-ai-agent-poc",
    "moy-boy__agenticdb-registry": "agenticdb-registry",
    "mrwogu__factory-droid-openai": "factory-droid-openai",
    "mypaios__mypaios": "mypaios",
    "notarobot63__excerpta": "excerpta",
    "oodaooda__watchTower": "watchTower",
    "rmayen__halotrace": "halotrace",
    "tbdavid2019__telegram-bot-summary": "telegram-bot-summary",
    "theSamPadilla__montaj": "montaj",
    "toineenzo__tprint": "tprint",
}

df = pd.read_csv(CSV)
df = df[df["application"] != "TOTAL"].copy()
df["label"] = df["application"].map(LABELS)
assert df["label"].notna().all()
df["exact"] = df["exact_matches"]
df["name_only_only"] = df["name_only_matches"] - df["exact_matches"]
df["unresolved"] = df["framework_pairs"] - df["name_only_matches"]
assert (df["name_only_only"] >= 0).all()
assert (df["unresolved"] >= 0).all()
assert (df["exact"] + df["name_only_only"] + df["unresolved"] == df["framework_pairs"]).all()
df = df.sort_values(["framework_pairs", "exact_matches", "label"], ascending=[False, False, True]).reset_index(drop=True)

sns.set_theme(style="whitegrid", context="paper", font_scale=0.9)
palette = sns.color_palette("colorblind")
c_exact = palette[0]      # blue
c_name = palette[1]       # orange
c_unres = palette[7]      # gray

fig, ax = plt.subplots(figsize=(5.325, 4.05))
y = range(len(df))
left = [0] * len(df)
series = [
    ("Exact", "exact", c_exact, ""),
    ("Name-only only", "name_only_only", c_name, "///"),
    ("Unresolved by name", "unresolved", c_unres, "\\\\"),
]
for label, col, color, hatch in series:
    vals = df[col].tolist()
    bars = ax.barh(list(y), vals, left=left, height=0.68, color=color, edgecolor="white",
                   linewidth=0.6, hatch=hatch, label=label)
    left = [a + b for a, b in zip(left, vals)]

ax.set_yticks(list(y))
ax.set_yticklabels(df["label"])
ax.invert_yaxis()
ax.set_xlabel("Route-provider pairs")
ax.set_xlim(0, max(df["framework_pairs"]) * 1.12)
ax.grid(axis="x", color="#dddddd", linewidth=0.6)
ax.grid(axis="y", visible=False)
ax.set_axisbelow(True)
for i, row in df.iterrows():
    ax.text(row["framework_pairs"] + 2.5, i, f'{int(row["framework_pairs"])}',
            va="center", ha="left", fontsize=7.3, color="#333333")
ax.set_ylabel("")

handles, labels_ = ax.get_legend_handles_labels()
ax.legend(handles, labels_, loc="lower right", frameon=True, framealpha=0.95,
          fontsize=7.5, title="Pair outcome", title_fontsize=7.8)
fig.tight_layout(pad=0.4)
fig.savefig(OUTDIR / "fig_recovery.pdf", bbox_inches="tight")
fig.savefig(OUTDIR / "fig_recovery.png", dpi=300, bbox_inches="tight")
print("wrote", OUTDIR / "fig_recovery.pdf", OUTDIR / "fig_recovery.png")
