"""Monthly operating-zone figure for the main experiment (new Figure 6 of the revised manuscript). English labels, same style as the package figures.
Usage: python3 -I fig_temporal.py <new_analysis_dir> <out_dir>
Inputs (written by temporal_analysis_v2.py): temporal_zone_share_by_month.csv, temporal_events_per_run.csv
"""
import os
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "svg.fonttype": "none", "axes.titlesize": 10, "axes.labelsize": 9, "legend.fontsize": 8, "figure.dpi": 100})
ZC = {"lack": "#CC79A7", "balance": "#009E73", "overload": "#D55E00"}      # same colours as the zone figure (Figure 8)
LAB = {"A": "A. Universal entry", "B": "B. Fixed expert core", "C": "C. Demand-gated entry"}
CX = {"baja": "simple", "alta": "complex"}
ADV = {"A": "lack", "B": "overload", "C": "overload"}                     # adverse zone that each rule is exposed to

zs = pd.read_csv(os.path.join(src, "temporal_zone_share_by_month.csv"))
ev = pd.read_csv(os.path.join(src, "temporal_events_per_run.csv"))

fig, axs = plt.subplots(2, 3, figsize=(12, 6.6), sharex=True, sharey=True)
for i, cx in enumerate(["baja", "alta"]):
    for j, a in enumerate("ABC"):
        ax = axs[i, j]
        d = zs[(zs.complejidad == cx) & (zs.arquitectura == a)].sort_values("mes")
        x = d.mes.values
        ax.stackplot(x, d.lack.values, d.balance.values, d.overload.values, colors=[ZC["lack"], ZC["balance"], ZC["overload"]], alpha=0.95, linewidth=0)
        e = ev[(ev.complejidad == cx) & (ev.arquitectura == a)]
        adv = ADV[a]
        onset = e[f"start_{adv}_k3"]
        first_exit = e["first_exit_lack"] if adv == "lack" else e["first_exit_over"]
        if onset.notna().mean() >= 0.5:
            m = float(onset.median())
            ax.axvline(m, color="black", lw=1.1, ls="--")
            ax.text(m + 0.8, 96, f"{m:.0f}", ha="left", va="top", fontsize=8, fontweight="bold",
                    bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.9))
        if first_exit.notna().mean() >= 0.5:
            m2 = float(first_exit.median())
            ax.axvline(m2, color="black", lw=1.1, ls=":")
            ax.text(m2 + 0.8, 86, f"{m2:.0f}", ha="left", va="top", fontsize=8, fontweight="bold",
                    bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.9))
        ax.set_xlim(1, 60); ax.set_ylim(0, 100)
        ax.set_xticks([1, 12, 24, 36, 48, 60]); ax.set_xticklabels(["1", "12", "24", "36", "48", "60"])
        ax.set_title(f"{LAB[a]} · {CX[cx]}", fontsize=9)
        if j == 0:
            ax.set_ylabel("% of runs in each zone")
        if i == 1:
            ax.set_xlabel("Month")
zone_handles = [Patch(facecolor=ZC["overload"], label="Overload"), Patch(facecolor=ZC["balance"], label="Balance"), Patch(facecolor=ZC["lack"], label="Lack of customers")]
line_handles = [Line2D([0], [0], color="black", lw=1.1, ls="--", label="First spell of at least 3 consecutive months in the adverse zone (median start month)"),
                Line2D([0], [0], color="black", lw=1.1, ls=":", label="First provider exit caused by that zone (median month; shown only if it occurs in at least half of the runs)")]
fig.tight_layout()
lg1 = fig.legend(handles=zone_handles, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.045), fontsize=8.5, columnspacing=2.0)
lg2 = fig.legend(handles=line_handles, loc="lower center", ncol=1, frameon=False, bbox_to_anchor=(0.5, -0.115), fontsize=8, labelspacing=0.5)

for ext in ("png", "svg"):
    fig.savefig(os.path.join(out, f"figure_monthly_zones.{ext}"), dpi=300, bbox_inches="tight", facecolor="white")
print("saved")
