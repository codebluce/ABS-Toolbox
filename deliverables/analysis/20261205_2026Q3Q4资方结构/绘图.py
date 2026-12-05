# -*- coding: utf-8 -*-
"""2026Q4 vs Q3 资方结构对比图。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "机构类型对比.csv", encoding="utf-8-sig")))

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

COLORS = {
    "理财子": "#2E7D74", "银行": "#2F5D8C", "公募基金": "#B4642E",
    "券商自营": "#7A6AA8", "券商资管/投顾/财富": "#8FA8C8", "保险类": "#C9A227",
    "信托自持": "#A8763E", "私募基金": "#6E8B74", "其他类": "#B9C2CC",
}
order = [r["机构类型"] for r in rows]

# 图1：100% 结构
fig, ax = plt.subplots(figsize=(10.6, 3.7), facecolor="white")
fig.subplots_adjust(left=0.115, right=0.985, top=0.70, bottom=0.21)
for i, q in enumerate(["Q3", "Q4"]):
    left = 0.0
    for typ in order:
        v = float(next(r for r in rows if r["机构类型"] == typ)[f"{q}占比"])
        if v <= 0:
            continue
        ax.barh(i, v, left=left, color=COLORS[typ], height=0.5, edgecolor="white", linewidth=0.8)
        if v >= 3.0:
            ax.text(left + v / 2, i, f"{v:.1f}%", ha="center", va="center", fontsize=9.5,
                    color="white" if typ not in ("保险类", "其他类") else "#2B3A4A")
        left += v
ax.set_yticks([0, 1])
ax.set_yticklabels(["2026Q3\n366.9亿", "2026Q4\n383.9亿"], fontsize=10.5)
ax.set_xlim(0, 100); ax.set_xticks([0, 20, 40, 60, 80, 100])
ax.set_xticklabels(["0", "20%", "40%", "60%", "80%", "100%"], fontsize=9, color="#6B7A8A")
ax.invert_yaxis()
ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
ax.tick_params(axis="y", length=0)

fig.legend(handles=[Patch(facecolor=COLORS[t], label=t) for t in order], loc="lower center",
           bbox_to_anchor=(0.5, 0.005), ncol=5, frameon=False, fontsize=9.5,
           handlelength=1.0, handleheight=0.8, columnspacing=1.4)
fig.text(0.115, 0.90, "资方结构：理财子让位，券商系接棒", fontsize=18, weight="bold", color="#172D43")
fig.text(0.115, 0.815, "理财子 59.4% → 31.4%（-28.1pp）；券商系 12.0% → 30.4%（+18.5pp）。Q4 为 10/1—12/4 部分季度。",
         fontsize=9.8, color="#607081")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"图1_Q3Q4结构对比.{ext}", dpi=200)
plt.close(fig)

# 图2：占比变化 pp
data = sorted(rows, key=lambda r: float(r["占比变化(pp)"]))
names = [r["机构类型"] for r in data]
vals = [float(r["占比变化(pp)"]) for r in data]
fig, ax = plt.subplots(figsize=(9.6, 4.4), facecolor="white")
fig.subplots_adjust(left=0.245, right=0.93, top=0.78, bottom=0.14)
bars = ax.barh(range(len(names)), vals, color=["#C0504D" if v < 0 else "#2E7D74" for v in vals], height=0.62)
for b, v in zip(bars, vals):
    ax.text(v + (0.5 if v >= 0 else -0.5), b.get_y() + b.get_height() / 2, f"{v:+.2f}pp",
            va="center", ha="left" if v >= 0 else "right", fontsize=9.8, color="#3A4A5C")
ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=10.5)
ax.axvline(0, color="#8A97A6", linewidth=1)
ax.set_xlim(min(vals) - 6, max(vals) + 6)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.spines["bottom"].set_color("#C9D2DB")
ax.tick_params(axis="y", length=0); ax.tick_params(axis="x", labelsize=9, colors="#6B7A8A")
ax.grid(axis="x", color="#E6EBF0", linewidth=0.8); ax.set_axisbelow(True)
fig.text(0.245, 0.92, "各类型获配占比变化（2026Q4 vs Q3）", fontsize=17, weight="bold", color="#172D43")
fig.text(0.245, 0.855, "理财子 -28.1pp 是唯一大幅收缩；券商资管 +10.9pp、券商自营 +7.6pp 承接了大部分份额。",
         fontsize=9.8, color="#607081")
fig.text(0.245, 0.02, "口径：上交所/深交所/银行间，不限资产类型；Q4 为 10/1—12/4。",
         fontsize=8.5, color="#8A97A6")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"图2_占比变化.{ext}", dpi=200)
print("ok")
