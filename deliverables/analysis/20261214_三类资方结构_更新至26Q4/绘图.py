# -*- coding: utf-8 -*-
"""沿用原图样式，更新为 25Q3、26Q2、26Q3、26Q4 四根柱。"""
import json
from decimal import Decimal
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter

BASE = Path(__file__).resolve().parent
data = json.loads((BASE / "统计结果.json").read_text(encoding="utf-8"))["汇总"]
for row in data:
    assert sum((Decimal(str(row[k])) for k in ["银行获配（亿元）", "理财公司获配（亿元）", "非银获配（亿元）"]), Decimal(0)) == Decimal(str(row["全部获配（亿元）"]))

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42, "font.size": 12,
})

fig, ax = plt.subplots(figsize=(6.7, 2.6), facecolor="white")
fig.subplots_adjust(left=.1, right=.985, bottom=.24, top=.78)
fig.text(.1, .93, "银行、理财子、非银获配结构占比", fontsize=12, weight="bold", color="#172D43")
fig.text(.1, .837, "白条 · 金条 · 白取 · 混池  |  交易所及银行间", fontsize=8, color="#607081")

series = [
    ("银行", "银行获配（亿元）", "#3B67A8"),
    ("理财子", "理财公司获配（亿元）", "#258B83"),
    ("非银", "非银获配（亿元）", "#C94545"),
]
fig.legend(handles=[Patch(facecolor=c, label=l) for l, _, c in series],
           loc="upper right", bbox_to_anchor=(.99, .977), ncol=3, frameon=False,
           handlelength=.85, handleheight=.75, columnspacing=.8, fontsize=8, borderaxespad=0)

x = [0, 1.15, 2.3, 3.45]
bottom = [0.0] * len(data)
for label, field, color in series:
    pct = [float(Decimal(str(row[field])) / Decimal(str(row["全部获配（亿元）"])) * 100) for row in data]
    ax.bar(x, pct, bottom=bottom, width=.64, color=color, linewidth=0, zorder=3)
    for i, p in enumerate(pct):
        ax.text(x[i], bottom[i] + p / 2, f"{p:.2f}%", ha="center", va="center", color="white",
                fontsize=7 if p < 10 else 9.5, weight="bold", zorder=4)
    bottom = [b + p for b, p in zip(bottom, pct)]
assert all(abs(b - 100) < 1e-9 for b in bottom)

ax.set_xticks(x, [r["季度"] for r in data], fontsize=10, weight="bold", color="#263448")
ax.tick_params(axis="x", length=0, pad=4)
ax.set_ylim(0, 100)
ax.set_xlim(-.5, 3.95)
ax.set_yticks([0, 20, 40, 60, 80, 100])
ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
ax.tick_params(axis="y", length=0, pad=5, labelsize=8, colors="#738194")
ax.grid(axis="y", color="#E8EDF2", linewidth=.8, zorder=0)
for side in ["top", "left", "right"]:
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color("#CFD8E1")

fig.text(.1, .082, "按最终获配金额计算；全部分层，保留关联方，剔除明确自持；理财子含理财公司。",
         fontsize=6.5, color="#607081")
fig.text(.1, .027, "非银为其余资方。来源：ABS发行台账；26Q3数据截至9月30日，26Q4截至2026年12月11日（部分季度）。",
         fontsize=6.5, color="#607081")

for ext in ["png", "svg", "pdf"]:
    path = BASE / f"三类资方结构占比_25Q3-26Q4.{ext}"
    fig.savefig(path, dpi=240, facecolor="white")
    print(path)
plt.close(fig)
