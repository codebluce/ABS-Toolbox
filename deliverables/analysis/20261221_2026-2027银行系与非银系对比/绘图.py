# -*- coding: utf-8 -*-
"""2026 实际 vs 2027 预计：发行规模与银行系/非银系结构的单图对比（堆叠柱状图）。

展示要求（2026-12-21 用户）：所有数字保留整数；柱内只保留规模，占比写在柱状图右侧。
"""
import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "对比数据.csv", encoding="utf-8-sig")))
r26, r27 = rows[0], rows[1]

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


def i0(v):
    d = Decimal(str(v)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return f"{d:,}"


def i0_num(v):
    return int(Decimal(str(v)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


fig, ax = plt.subplots(figsize=(9.8, 5.4), facecolor="white")
fig.subplots_adjust(left=0.075, right=0.975, top=0.77, bottom=0.22)

labels = ["2026年", "2027年E"]
x = [0, 1]
bank_amt = [float(r26["银行系金额(亿元)"]), float(r27["银行系金额(亿元)"])]
nonbank_amt = [float(r26["非银系金额(亿元)"]), float(r27["非银系金额(亿元)"])]
bank_pct = [i0_num(r26["银行系占比(%)"]), i0_num(r27["银行系占比(%)"])]
nonbank_pct = [i0_num(r26["非银系占比(%)"]), i0_num(r27["非银系占比(%)"])]
issue_scale = [float(r26["发行规模(亿元)"]), float(r27["发行规模(亿元)"])]

ax.bar(x, bank_amt, width=0.46, color=BLUE, label="银行系（含理财子）", zorder=2)
ax.bar(x, nonbank_amt, bottom=bank_amt, width=0.46, color=RED, label="非银系", zorder=2)

for i in range(2):
    b, n = bank_amt[i], nonbank_amt[i]
    ax.text(x[i], b / 2, f"{i0(b)} 亿元", ha="center", va="center",
            color="white", fontsize=13, weight="bold", zorder=3)
    ax.text(x[i], b + n / 2, f"{i0(n)} 亿元", ha="center", va="center",
            color="white", fontsize=13, weight="bold", zorder=3)
    ax.text(x[i], b + n + 45, f"{i0(issue_scale[i])} 亿元", ha="center", va="bottom",
            fontsize=13.5, weight="bold", color="#263448", zorder=3)

    # 柱右侧占比注释：与对应颜色柱段垂直居中对齐，并用短引线连接柱边
    edge = x[i] + 0.23
    text_x = x[i] + 0.30
    bank_y = b / 2
    nonbank_y = b + n / 2
    ax.plot([edge, edge + 0.055], [bank_y, bank_y], color=BLUE, lw=1.1, alpha=0.75, zorder=3)
    ax.plot([edge, edge + 0.055], [nonbank_y, nonbank_y], color=RED, lw=1.1, alpha=0.75, zorder=3)
    ax.text(text_x, bank_y, f"银行系 {bank_pct[i]}%", ha="left", va="center",
            fontsize=11, weight="bold", color=BLUE, zorder=3)
    ax.text(text_x, nonbank_y, f"非银系 {nonbank_pct[i]}%", ha="left", va="center",
            fontsize=11, weight="bold", color=RED, zorder=3)

ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=12.5, color="#263448")
ax.set_ylim(0, 1900)
ax.set_xlim(-0.55, 1.86)
ax.set_yticks([0, 300, 600, 900, 1200, 1500, 1800])
ax.set_ylabel("规模（亿元）", fontsize=10.5, color="#5A6B7C")
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.grid(axis="y", color="#E6EBF0", linewidth=0.8)
ax.set_axisbelow(True)
ax.tick_params(axis="y", labelsize=9, colors="#7A8796")
ax.tick_params(axis="x", length=0, pad=8)

ax.legend(handles=[Patch(facecolor=BLUE, label="银行系（含理财子）"), Patch(facecolor=RED, label="非银系")],
          loc="upper left", bbox_to_anchor=(0.0, 1.045), ncol=2, frameon=False,
          handlelength=1.1, handleheight=0.85, columnspacing=1.6, fontsize=10)

fig.text(0.075, 0.935, "2026 年 vs 2027年E：发行规模与资方结构",
         fontsize=16, weight="bold", color="#172D43")
fig.text(0.075, 0.865,
         "交易所及银行间 · 全资产类型 · 2026 年截至 12 月 17 日 · 2027 年为预计值",
         fontsize=9.8, color="#607081")
fig.text(0.075, 0.060,
         "口径：交易所=上交所+深交所，排除中保登及非标；银行系=银行+理财子（含理财公司），其余归非银系。",
         fontsize=7.6, color="#8A97A6")
fig.text(0.075, 0.028,
         "柱内为获配金额（亿元，四舍五入取整），柱顶数字为发行规模；柱右侧注释与对应颜色柱段居中对齐。来源：2026年ABS发行台账-1218-定稿。",
         fontsize=7.6, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"2026-2027银行系与非银系对比.{ext}", dpi=200)
print("ok")
