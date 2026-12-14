# -*- coding: utf-8 -*-
"""中信证券（投行）中标规模：年度趋势 + 2026 资产结构。"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "明细_全量.csv", encoding="utf-8-sig")))

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

year_amt = defaultdict(float); year_n = defaultdict(int)
asset = defaultdict(float)
for r in rows:
    y = r["年份"]; a = float(r["获配(亿元)"])
    year_amt[y] += a; year_n[y] += 1
    if y == "2026":
        asset[r["资产类型"]] += a

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 3.9), facecolor="white",
                               gridspec_kw={"width_ratios": [1, 1.25]})
fig.subplots_adjust(left=0.07, right=0.975, top=0.74, bottom=0.20, wspace=0.42)

years = ["2024", "2025", "2026"]
vals = [year_amt[y] for y in years]
bars = ax1.bar(years, vals, color=["#B9C2CC", "#2E7D74", "#3B67A8"], width=0.55)
for b, y, v in zip(bars, years, vals):
    ax1.text(b.get_x() + b.get_width() / 2, v + 0.28, f"{v:.2f}", ha="center", fontsize=11, weight="bold", color="#172D43")
    ax1.text(b.get_x() + b.get_width() / 2, 0.35, f"{year_n[y]} 笔", ha="center", fontsize=9.5, color="white")
ax1.set_ylim(0, 14.5)
ax1.set_ylabel("获配（亿元）", fontsize=9.5, color="#5A6B7C")
ax1.set_title("年度中标规模", fontsize=12, color="#172D43", loc="left", pad=8)
ax1.spines[["top", "right"]].set_visible(False)
ax1.spines[["left", "bottom"]].set_color("#C9D2DB")
ax1.grid(axis="y", color="#E6EBF0", linewidth=0.8); ax1.set_axisbelow(True)
ax1.tick_params(labelsize=9.5, colors="#5A6B7C")

items = sorted(asset.items(), key=lambda x: x[1])
names = [k for k, _ in items]; v2 = [v for _, v in items]
bars2 = ax2.barh(range(len(items)), v2, color="#2E7D74", height=0.6)
for b, v in zip(bars2, v2):
    ax2.text(v + 0.05, b.get_y() + b.get_height() / 2, f"{v:.2f}", va="center", fontsize=9.5, color="#3A4A5C")
ax2.set_yticks(range(len(items))); ax2.set_yticklabels(names, fontsize=9.5)
ax2.set_xlim(0, max(v2) * 1.2)
ax2.set_title("2026 年按资产类型", fontsize=12, color="#172D43", loc="left", pad=8)
ax2.spines[["top", "right"]].set_visible(False)
ax2.spines[["left", "bottom"]].set_color("#C9D2DB")
ax2.tick_params(axis="y", length=0); ax2.tick_params(axis="x", labelsize=9, colors="#6B7A8A")
ax2.grid(axis="x", color="#E6EBF0", linewidth=0.8); ax2.set_axisbelow(True)

fig.text(0.07, 0.93, "中信证券（投行）中标项目与规模", fontsize=17, weight="bold", color="#172D43")
fig.text(0.07, 0.865, "2026 年 17 笔 / 17 个项目、合计 6.18 亿元，较 2025 年的 11.83 亿元下降 47.8%。",
         fontsize=9.8, color="#607081")
fig.text(0.07, 0.025, "口径：认购机构“中信证券（投行）”，不含自营、投顾、资管、财富；全资产、全场所，按认购份额累加；2026 年截至 12 月 11 日。",
         fontsize=8.2, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"中信证券投行中标规模.{ext}", dpi=200)
print("ok")
