# -*- coding: utf-8 -*-
"""2025—2026 分季度：券商投行与券商系资方中标规模。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "分季度.csv", encoding="utf-8-sig")))
qs = [r["季度"] for r in rows]
ib = [float(r["券商投行(亿元)"]) for r in rows]
sysm = [float(r["券商系合计(亿元)"]) for r in rows]
share = [float(r["投行占券商系"]) for r in rows]

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.3), facecolor="white",
                               gridspec_kw={"width_ratios": [1.55, 1]})
fig.subplots_adjust(left=0.062, right=0.975, top=0.735, bottom=0.17, wspace=0.20)

x = range(len(qs))
# 外柱=券商系合计，内柱=其中的券商投行
ax1.bar(x, sysm, width=0.66, color="#BFD3D0", label="券商系合计", zorder=2)
ax1.bar(x, ib, width=0.34, color="#2F5D8C", label="其中：券商投行", zorder=3)
for i, (a, b) in enumerate(zip(sysm, ib)):
    ax1.text(i, a + 3.2, f"{a:.0f}", ha="center", fontsize=8.6, color="#5A6B7C")
    if b >= 9:
        ax1.text(i, b / 2, f"{b:.1f}", ha="center", va="center", fontsize=7.8, color="white")
    else:
        ax1.text(i + 0.19, b + 1.6, f"{b:.1f}", ha="left", va="bottom", fontsize=7.6, color="#2F5D8C")
ax1.set_xticks(list(x)); ax1.set_xticklabels(qs, fontsize=9.2)
ax1.set_ylabel("中标规模（亿元）", fontsize=9.5, color="#5A6B7C")
ax1.set_ylim(0, 148)
ax1.spines[["top", "right"]].set_visible(False)
ax1.spines[["left", "bottom"]].set_color("#C9D2DB")
ax1.grid(axis="y", color="#E6EBF0", linewidth=0.8); ax1.set_axisbelow(True)
ax1.tick_params(labelsize=9, colors="#5A6B7C")
ax1.legend(loc="upper left", frameon=False, fontsize=9)
ax1.axvline(3.5, color="#C9D2DB", linewidth=1, linestyle="--")
ax1.text(1.5, 138, "2025年", ha="center", fontsize=9, color="#8A97A6")
ax1.text(5.5, 138, "2026年", ha="center", fontsize=9, color="#8A97A6")

bars = ax2.bar(x, share, width=0.58, color="#B4642E", zorder=2)
for i, v in enumerate(share):
    ax2.text(i, v + 0.9, f"{v:.1f}%", ha="center", fontsize=8.6, color="#3A4A5C")
ax2.set_xticks(list(x)); ax2.set_xticklabels(qs, fontsize=9.2)
ax2.set_ylabel("投行占券商系比重", fontsize=9.5, color="#5A6B7C")
ax2.set_ylim(0, 42)
ax2.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax2.spines[["top", "right"]].set_visible(False)
ax2.spines[["left", "bottom"]].set_color("#C9D2DB")
ax2.grid(axis="y", color="#E6EBF0", linewidth=0.8); ax2.set_axisbelow(True)
ax2.tick_params(labelsize=9, colors="#5A6B7C")
ax2.axvline(3.5, color="#C9D2DB", linewidth=1, linestyle="--")

fig.text(0.062, 0.93, "券商投行与券商系资方中标规模：2026Q4 集中放量", fontsize=17, weight="bold", color="#172D43")
fig.text(0.062, 0.862, "2025 全年投行 62.2 亿 / 券商系 262.9 亿；2026 全年投行 51.3 亿 / 券商系 279.7 亿。",
         fontsize=9.8, color="#607081")
fig.text(0.062, 0.025, "口径：全资产、全场所，按认购份额累加；券商投行含“财通资管”；券商系含投行/自营/投顾/资管/机构部/财富/FICC/衍生品；2026Q4 截至 12 月 11 日。",
         fontsize=8.0, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"券商投行与券商系分季度.{ext}", dpi=200)
print("ok")
