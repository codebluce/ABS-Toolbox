# -*- coding: utf-8 -*-
"""2025 vs 2026 资方结构对比图。"""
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

# 图1：100% 结构对比
order = [r["机构类型"] for r in rows]
fig, ax = plt.subplots(figsize=(10.6, 3.9), facecolor="white")
fig.subplots_adjust(left=0.155, right=0.985, top=0.70, bottom=0.20)
labels = ["2025年同期", "2026年\n（截至12月4日）"]
for i, p in enumerate(["2025同期", "2026"]):
    left = 0.0
    for typ in order:
        v = float(next(r for r in rows if r["机构类型"] == typ)[f"{p}占比"])
        if v <= 0:
            continue
        ax.barh(i, v, left=left, color=COLORS[typ], height=0.52, edgecolor="white", linewidth=0.8)
        if v >= 3.2:
            ax.text(left + v / 2, i, f"{v:.1f}%", ha="center", va="center", fontsize=9.5,
                    color="white" if typ not in ("保险类", "其他类") else "#2B3A4A")
        left += v
ax.set_yticks([0, 1]); ax.set_yticklabels(labels, fontsize=11)
ax.set_xlim(0, 100); ax.set_xticks([0, 20, 40, 60, 80, 100])
ax.set_xticklabels(["0", "20%", "40%", "60%", "80%", "100%"], fontsize=9, color="#6B7A8A")
ax.invert_yaxis()
ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
ax.tick_params(axis="y", length=0)

handles = [Patch(facecolor=COLORS[t], label=t) for t in order]
fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.005), ncol=5, frameon=False,
           fontsize=9.5, handlelength=1.0, handleheight=0.8, columnspacing=1.4)
fig.text(0.155, 0.90, "资方结构：理财子与公募抬升，银行大幅退出", fontsize=18, weight="bold", color="#172D43")
fig.text(0.155, 0.815, "三场所合计，2025年同期1,987亿元 → 2026年1,527亿元（-23.2%）；按认购份额计算。",
         fontsize=9.8, color="#607081")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"图1_资方结构对比.{ext}", dpi=200)
plt.close(fig)

# 图2：占比变化 pp
data = sorted(rows, key=lambda r: float(r["占比变化(pp)"]))
names = [r["机构类型"] for r in data]
vals = [float(r["占比变化(pp)"]) for r in data]
fig, ax = plt.subplots(figsize=(9.6, 4.6), facecolor="white")
fig.subplots_adjust(left=0.24, right=0.93, top=0.78, bottom=0.14)
colors = ["#C0504D" if v < 0 else "#2E7D74" for v in vals]
bars = ax.barh(range(len(names)), vals, color=colors, height=0.62)
for i, (b, v) in enumerate(zip(bars, vals)):
    off = 0.35 if v >= 0 else -0.35
    ax.text(v + off, i, f"{v:+.2f}pp", va="center", ha="left" if v >= 0 else "right",
            fontsize=9.8, color="#3A4A5C")
ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=10.5)
ax.axvline(0, color="#8A97A6", linewidth=1)
ax.set_xlim(min(vals) - 4, max(vals) + 4)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.spines["bottom"].set_color("#C9D2DB")
ax.tick_params(axis="y", length=0)
ax.tick_params(axis="x", labelsize=9, colors="#6B7A8A")
ax.grid(axis="x", color="#E6EBF0", linewidth=0.8); ax.set_axisbelow(True)
fig.text(0.24, 0.92, "各类型获配占比变化（2026 vs 2025同期）", fontsize=17, weight="bold", color="#172D43")
fig.text(0.24, 0.855, "银行 -21.3pp 是唯一大幅收缩的类型；理财子 +10.5pp、公募 +3.6pp 承接了份额。",
         fontsize=9.8, color="#607081")
fig.text(0.24, 0.02, "口径：上交所/深交所/银行间，不限资产类型；占比为该类型获配/当年三场所全部获配。",
         fontsize=8.5, color="#8A97A6")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"图2_占比变化.{ext}", dpi=200)
print("ok")
