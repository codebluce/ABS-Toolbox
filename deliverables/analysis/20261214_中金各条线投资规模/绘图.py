# -*- coding: utf-8 -*-
"""中金公司三个条线三年投资规模。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "分条线.csv", encoding="utf-8-sig")))
q = list(csv.DictReader(open(BASE / "分季度.csv", encoding="utf-8-sig")))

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

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.1), facecolor="white",
                               gridspec_kw={"width_ratios": [1, 1.5]})
fig.subplots_adjust(left=0.065, right=0.975, top=0.74, bottom=0.17, wspace=0.26)

w = 0.26
for i, y in enumerate(years):
    vals = [float(r[f"{y}(亿元)"]) for r in rows]
    bars = ax1.bar([j + (i - 1) * w for j in range(len(lines))], vals, width=w, color=COLORS[y], label=f"{y}年")
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.7, f"{v:.1f}", ha="center", fontsize=8, color="#3A4A5C")
ax1.set_xticks(range(len(lines))); ax1.set_xticklabels(lines, fontsize=11)
ax1.set_ylabel("获配（亿元）", fontsize=9.5, color="#5A6B7C")
ax1.set_ylim(0, 56)
ax1.spines[["top", "right"]].set_visible(False)
ax1.spines[["left", "bottom"]].set_color("#C9D2DB")
ax1.grid(axis="y", color="#E6EBF0", linewidth=0.8); ax1.set_axisbelow(True)
ax1.tick_params(labelsize=9, colors="#5A6B7C")
ax1.legend(frameon=False, fontsize=9, ncol=1, loc="upper right")

# 季度走势（合计）
qs = sorted({r["季度"] for r in q})
tot = {k: 0.0 for k in qs}
for r in q:
    tot[r["季度"]] += float(r["获配(亿元)"])
vals = [tot[k] for k in qs]
bars = ax2.bar(range(len(qs)), vals, color="#7A6AA8", width=0.62)
for b, v in zip(bars, vals):
    ax2.text(b.get_x() + b.get_width() / 2, v + 0.5, f"{v:.1f}", ha="center", fontsize=8.5, color="#3A4A5C")
ax2.set_xticks(range(len(qs)))
ax2.set_xticklabels([k.replace("20", "") for k in qs], fontsize=8.5)
ax2.set_ylabel("三个条线合计（亿元）", fontsize=9, color="#5A6B7C")
ax2.set_title("分季度合计", fontsize=12, color="#172D43", loc="left", pad=8)
ax2.spines[["top", "right"]].set_visible(False)
ax2.spines[["left", "bottom"]].set_color("#C9D2DB")
ax2.grid(axis="y", color="#E6EBF0", linewidth=0.8); ax2.set_axisbelow(True)
ax2.tick_params(labelsize=8.5, colors="#5A6B7C")

fig.text(0.065, 0.93, "中金公司三个条线投资京东 ABS", fontsize=17, weight="bold", color="#172D43")
fig.text(0.065, 0.865, "三年合计 141.47 亿元；2026 年 65.51 亿元，同比翻倍，自营贡献 74%。",
         fontsize=9.8, color="#607081")
fig.text(0.065, 0.025, "口径：只取“中金公司”自营/投顾/资管三条线，不含中金财富；全资产、全场所，按认购份额累加；2026 年截至 12 月 11 日。",
         fontsize=8.0, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"中金各条线.{ext}", dpi=200)
print("ok")
