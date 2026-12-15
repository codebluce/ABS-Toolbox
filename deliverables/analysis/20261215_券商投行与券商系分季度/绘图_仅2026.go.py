# -*- coding: utf-8 -*-
"""2026 年各季度券商投行与券商系中标规模（单栏版）。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
rows = [r for r in csv.DictReader(open(BASE / "分季度.csv", encoding="utf-8-sig"))
        if r["季度"].startswith("2026")]

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

qs = [r["季度"] for r in rows]
ib = [float(r["券商投行(亿元)"]) for r in rows]
sysm = [float(r["券商系合计(亿元)"]) for r in rows]
share = [float(r["投行占券商系"]) for r in rows]

fig, ax = plt.subplots(figsize=(8.2, 4.4), facecolor="white")
fig.subplots_adjust(left=0.10, right=0.975, top=0.755, bottom=0.155)

x = range(len(qs))
ax.bar(x, sysm, width=0.62, color="#BFD3D0", label="券商系合计", zorder=2)
ax.bar(x, ib, width=0.32, color="#2F5D8C", label="其中：券商投行", zorder=3)
for i, (a, b, s) in enumerate(zip(sysm, ib, share)):
    ax.text(i, a + 10.5, f"{a:.1f}", ha="center", fontsize=10.5, color="#4A5A6C")
    ax.text(i, a + 3.4, f"投行占 {s:.1f}%", ha="center", fontsize=8.6, color="#8A97A6")
    if b >= 9:
        ax.text(i, b / 2, f"{b:.1f}", ha="center", va="center", fontsize=9.5, color="white")
    else:
        ax.text(i + 0.17, b + 1.5, f"{b:.1f}", ha="left", va="bottom", fontsize=9.2, color="#2F5D8C")

ax.set_xticks(list(x))
ax.set_xticklabels(["2026Q1", "2026Q2", "2026Q3", "2026Q4"], fontsize=10.5)
ax.tick_params(axis="x", length=0, pad=6)
ax.set_ylabel("中标规模（亿元）", fontsize=9.8, color="#5A6B7C")
ax.set_ylim(0, 152)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.grid(axis="y", color="#E6EBF0", linewidth=0.8)
ax.set_axisbelow(True)
ax.tick_params(axis="y", labelsize=9, colors="#5A6B7C")
ax.legend(loc="upper left", frameon=False, fontsize=9.5)

fig.text(0.10, 0.93, "2026 年各季度券商系与券商投行中标规模", fontsize=16, weight="bold", color="#172D43")
fig.text(0.10, 0.868, "券商系全年 279.7 亿元；投行 51.3 亿元，Q4 单季 28.95 亿元占全年投行 56%。",
         fontsize=9.6, color="#607081")
fig.text(0.10, 0.022, "口径：全资产、全场所，按认购份额累加；券商投行含财通资管；2026Q4 截至 12 月 11 日。",
         fontsize=8.2, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"2026券商投行与券商系.{ext}", dpi=220, facecolor="white")
print("ok")
