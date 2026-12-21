# -*- coding: utf-8 -*-
"""2026 年交易所及银行间：银行系（含理财子）与非银系获配规模及占比。"""
import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "按场所汇总.csv", encoding="utf-8-sig")))
by_name = {r["范围"]: r for r in rows}
items = [
    ("交易所", by_name["交易所合计"]),
    ("银行间", by_name["银行间"]),
    ("合计", by_name["合计（交易所+银行间）"]),
]

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

BLUE = "#3B67A8"
RED = "#C94545"


def f3(v):
    return str(Decimal(str(v)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.4), facecolor="white",
                               gridspec_kw={"width_ratios": [1.15, 1]})
fig.subplots_adjust(left=0.075, right=0.975, top=0.68, bottom=0.20, wspace=0.22)

labels = [x[0] for x in items]
y = list(range(len(items)))[::-1]

# 左：规模（亿元）
bg_vals = [float(x[1]["银行系合计(亿元)"]) for x in items]
nb_vals = [float(x[1]["非银系(亿元)"]) for x in items]
ax1.barh(y, bg_vals, height=0.56, color=BLUE, label="银行系（含理财子）", zorder=2)
ax1.barh(y, nb_vals, left=bg_vals, height=0.56, color=RED, label="非银系", zorder=2)
for i, (b, n) in enumerate(zip(bg_vals, nb_vals)):
    ax1.text(b / 2, y[i], f"{f3(b)}", ha="center", va="center", color="white", fontsize=10, weight="bold", zorder=3)
    ax1.text(b + n / 2, y[i], f"{f3(n)}", ha="center", va="center", color="white", fontsize=10, weight="bold", zorder=3)
    ax1.text(b + n + 12, y[i], f"{f3(b + n)}", ha="left", va="center", color="#3A4A5C", fontsize=9, zorder=3)
ax1.set_yticks(y); ax1.set_yticklabels(labels, fontsize=10.5)
ax1.set_xlim(0, 1850)
ax1.set_xlabel("获配规模（亿元）", fontsize=9.5, color="#607081")
ax1.set_title("获配规模（亿元）", fontsize=11.5, color="#3A4A5C", pad=10, loc="left")
ax1.spines[["top", "right"]].set_visible(False)
ax1.spines[["left", "bottom"]].set_color("#C9D2DB")
ax1.grid(axis="x", color="#E6EBF0", linewidth=0.8); ax1.set_axisbelow(True)
ax1.tick_params(axis="x", labelsize=8.5, colors="#7A8796")
ax1.tick_params(axis="y", length=0)

# 右：占比（%）
bg_pct = [float(x[1]["银行系占比(%)"]) for x in items]
nb_pct = [float(x[1]["非银系占比(%)"]) for x in items]
ax2.barh(y, bg_pct, height=0.56, color=BLUE, zorder=2)
ax2.barh(y, nb_pct, left=bg_pct, height=0.56, color=RED, zorder=2)
for i, (b, n) in enumerate(zip(bg_pct, nb_pct)):
    ax2.text(b / 2, y[i], f"{b:.2f}%", ha="center", va="center", color="white", fontsize=10, weight="bold", zorder=3)
    ax2.text(b + n / 2, y[i], f"{n:.2f}%", ha="center", va="center", color="white", fontsize=10, weight="bold", zorder=3)
ax2.set_yticks(y); ax2.set_yticklabels(labels, fontsize=10.5)
ax2.set_xlim(0, 100)
ax2.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
ax2.set_xlabel("占比", fontsize=9.5, color="#607081")
ax2.set_title("结构占比", fontsize=11.5, color="#3A4A5C", pad=10, loc="left")
ax2.spines[["top", "right"]].set_visible(False)
ax2.spines[["left", "bottom"]].set_color("#C9D2DB")
ax2.grid(axis="x", color="#E6EBF0", linewidth=0.8); ax2.set_axisbelow(True)
ax2.tick_params(axis="x", labelsize=8.5, colors="#7A8796")
ax2.tick_params(axis="y", length=0)

fig.legend(handles=[Patch(facecolor=BLUE, label="银行系（含理财子）"), Patch(facecolor=RED, label="非银系")],
           loc="upper left", bbox_to_anchor=(0.07, 0.81), ncol=2, frameon=False,
           handlelength=1.1, handleheight=0.85, columnspacing=1.6, fontsize=9.5)

fig.text(0.075, 0.935, "2026 年银行系与非银系获配：银行系占 64.41%，非银系占 35.59%",
         fontsize=15.5, weight="bold", color="#172D43")
fig.text(0.075, 0.875, "交易所及银行间 · 全资产类型 · 截至 2026-12-17（1218 定稿台账，全年 1602.86 亿元）",
         fontsize=9.8, color="#607081")
fig.text(0.075, 0.025,
         "口径：交易所=上交所+深交所；按最终获配金额（认购份额）计算；银行系=银行+理财子（含理财公司），其余归非银系；全部分层，保留关联方，剔除明确自持/不出表；排除中保登及非标。来源：2026年ABS发行台账-1218-定稿（截至12月17日）。",
         fontsize=7.3, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"2026银行系与非银系获配.{ext}", dpi=200)
print("ok")
