# -*- coding: utf-8 -*-
"""中信证券各条线三年投资规模。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "分条线.csv", encoding="utf-8-sig")))

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

COLORS = {"2024": "#B9C2CC", "2025": "#2E7D74", "2026": "#3B67A8"}
lines = [r["条线"] for r in rows]
years = ["2024", "2025", "2026"]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.0), facecolor="white",
                               gridspec_kw={"width_ratios": [1.45, 1]})
fig.subplots_adjust(left=0.07, right=0.975, top=0.74, bottom=0.17, wspace=0.28)

w = 0.26
for i, y in enumerate(years):
    vals = [float(r[f"{y}(亿元)"]) for r in rows]
    pos = [j + (i - 1) * w for j in range(len(lines))]
    bars = ax1.bar(pos, vals, width=w, color=COLORS[y], label=f"{y}年")
    for b, v in zip(bars, vals):
        if v > 0.4:
            ax1.text(b.get_x() + b.get_width() / 2, v + 0.35, f"{v:.1f}", ha="center", fontsize=8, color="#3A4A5C")
ax1.set_xticks(range(len(lines))); ax1.set_xticklabels(lines, fontsize=10.5)
ax1.set_ylabel("获配（亿元）", fontsize=9.5, color="#5A6B7C")
ax1.set_ylim(0, 33)
ax1.spines[["top", "right"]].set_visible(False)
ax1.spines[["left", "bottom"]].set_color("#C9D2DB")
ax1.grid(axis="y", color="#E6EBF0", linewidth=0.8); ax1.set_axisbelow(True)
ax1.tick_params(labelsize=9, colors="#5A6B7C")
ax1.legend(frameon=False, fontsize=9, ncol=3, loc="upper right")

total3 = [float(r["三年合计(亿元)"]) for r in rows]
order = sorted(range(len(rows)), key=lambda i: total3[i])
names2 = [lines[i] for i in order]; v2 = [total3[i] for i in order]
bars2 = ax2.barh(range(len(order)), v2, color="#7A6AA8", height=0.55)
for b, v in zip(bars2, v2):
    ax2.text(v + 1.2, b.get_y() + b.get_height() / 2, f"{v:.1f}", va="center", fontsize=9, color="#3A4A5C")
ax2.set_yticks(range(len(order))); ax2.set_yticklabels(names2, fontsize=10)
ax2.set_xlim(0, max(v2) * 1.18)
ax2.set_title("三年累计", fontsize=12, color="#172D43", loc="left", pad=8)
ax2.spines[["top", "right"]].set_visible(False)
ax2.spines[["left", "bottom"]].set_color("#C9D2DB")
ax2.tick_params(axis="y", length=0); ax2.tick_params(axis="x", labelsize=8.5, colors="#6B7A8A")
ax2.grid(axis="x", color="#E6EBF0", linewidth=0.8); ax2.set_axisbelow(True)

fig.text(0.07, 0.93, "中信证券各条线投资京东 ABS 规模", fontsize=17, weight="bold", color="#172D43")
fig.text(0.07, 0.865, "三年合计 129.89 亿元；自营占 54.8%，投行随市场缩量，财富从零起步但增速最快。",
         fontsize=9.8, color="#607081")
fig.text(0.07, 0.025, "口径：只取“中信证券”五个条线，不含中信建投、中信银行；全资产、全场所，按认购份额累加；2026 年截至 12 月 11 日。",
         fontsize=8.2, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"中信证券各条线.{ext}", dpi=200)
print("ok")
