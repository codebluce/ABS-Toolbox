# -*- coding: utf-8 -*-
"""2026 实际 vs 2027 预计：发行规模变化与银行系/非银系结构变化。"""
import csv
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "对比数据.csv", encoding="utf-8-sig")))
res = json.loads((BASE / "对比结果.json").read_text(encoding="utf-8"))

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
NEUTRAL = "#4A5F78"


def f2(v):
    return str(Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.5), facecolor="white",
                               gridspec_kw={"width_ratios": [0.78, 1.45]})
fig.subplots_adjust(left=0.062, right=0.975, top=0.70, bottom=0.155, wspace=0.24)

# ── 左：发行规模 ──
labels = ["2026年", "2027年E"]
scale = [float(r26["发行规模(亿元)"]), float(r27["发行规模(亿元)"])]
x = [0, 1]
bars = ax1.bar(x, scale, width=0.52, color=[NEUTRAL, "#8FA5BA"], zorder=2)
for i, v in enumerate(scale):
    ax1.text(i, v + 45, f"{v:,.2f}", ha="center", va="bottom", fontsize=11.5,
             weight="bold", color="#263448", zorder=3)
ax1.set_xticks(x)
ax1.set_xticklabels(labels, fontsize=11, color="#263448")
ax1.set_ylim(0, 1980)
ax1.set_xlim(-0.55, 1.55)
ax1.set_ylabel("发行规模（亿元）", fontsize=10, color="#5A6B7C")
ax1.set_title("发行规模", fontsize=11.5, color="#3A4A5C", pad=10, loc="left")
ax1.spines[["top", "right"]].set_visible(False)
ax1.spines[["left", "bottom"]].set_color("#C9D2DB")
ax1.grid(axis="y", color="#E6EBF0", linewidth=0.8)
ax1.set_axisbelow(True)
ax1.tick_params(axis="y", labelsize=8.5, colors="#7A8796")
ax1.tick_params(axis="x", length=0, pad=6)

# 变化标注
ax1.text(0.5, 1850, f"规模变化 {res['scale_change']:,.2f} 亿元（{res['scale_change_pct']:.1f}%）",
         ha="center", va="bottom", fontsize=10.2, color="#B4563A", weight="bold")

# ── 右：资方结构占比 ──
ypos = [1, 0]
bank_pct = [float(r26["银行系占比(%)"]), float(r27["银行系占比(%)"])]
nonbank_pct = [float(r26["非银系占比(%)"]), float(r27["非银系占比(%)"])]
bank_amt = [float(r26["银行系金额(亿元)"]), float(r27["银行系金额(亿元)"])]
nonbank_amt = [float(r26["非银系金额(亿元)"]), float(r27["非银系金额(亿元)"])]

ax2.barh(ypos, bank_pct, height=0.58, color=BLUE, zorder=2)
ax2.barh(ypos, nonbank_pct, left=bank_pct, height=0.58, color=RED, zorder=2)
for i in range(2):
    ax2.text(bank_pct[i] / 2, ypos[i] + 0.08, f"银行系 {bank_pct[i]:.2f}%",
             ha="center", va="center", color="white", fontsize=10.5, weight="bold", zorder=3)
    ax2.text(bank_pct[i] / 2, ypos[i] - 0.14, f"{bank_amt[i]:,.2f} 亿元",
             ha="center", va="center", color="white", fontsize=9.2, zorder=3)
    ax2.text(bank_pct[i] + nonbank_pct[i] / 2, ypos[i] + 0.08, f"非银系 {nonbank_pct[i]:.2f}%",
             ha="center", va="center", color="white", fontsize=10.5, weight="bold", zorder=3)
    ax2.text(bank_pct[i] + nonbank_pct[i] / 2, ypos[i] - 0.14, f"{nonbank_amt[i]:,.2f} 亿元",
             ha="center", va="center", color="white", fontsize=9.2, zorder=3)

ax2.set_yticks(ypos)
ax2.set_yticklabels(["2026年", "2027年E"], fontsize=11, color="#263448")
ax2.set_xlim(0, 136)
ax2.set_ylim(-0.62, 1.62)
ax2.set_xticks([0, 20, 40, 60, 80, 100])
ax2.set_xticklabels(["0%", "20%", "40%", "60%", "80%", "100%"])
ax2.set_xlabel("占获配金额比例", fontsize=10, color="#5A6B7C")
ax2.set_title("资方结构", fontsize=11.5, color="#3A4A5C", pad=10, loc="left")
ax2.spines[["top", "right", "left"]].set_visible(False)
ax2.spines["bottom"].set_color("#C9D2DB")
ax2.grid(axis="x", color="#E6EBF0", linewidth=0.8)
ax2.set_axisbelow(True)
ax2.tick_params(axis="x", labelsize=8.5, colors="#7A8796")
ax2.tick_params(axis="y", length=0, pad=6)

# 变化标注（右侧空白区）
delta = bank_pct[0] - bank_pct[1]  # 34.41
ax2.text(104, 1.18, "变化（2026→2027E）", ha="left", va="center", color="#5A6B7C", fontsize=9.2)
ax2.text(104, 0.94, f"银行系 −{delta:.2f}pp", ha="left", va="center", color=BLUE, fontsize=9.8, weight="bold")
ax2.text(104, 0.62, f"非银系 +{delta:.2f}pp", ha="left", va="center", color=RED, fontsize=9.8, weight="bold")

fig.legend(handles=[Patch(facecolor=BLUE, label="银行系（含理财子）"), Patch(facecolor=RED, label="非银系")],
           loc="upper left", bbox_to_anchor=(0.435, 0.86), ncol=2, frameon=False,
           handlelength=1.1, handleheight=0.85, columnspacing=1.6, fontsize=9.5)

fig.text(0.062, 0.935, "2026→2027E：发行规模降 26.4%，非银系获配占比升至 70%",
         fontsize=15.5, weight="bold", color="#172D43")
fig.text(0.062, 0.862,
         "2026 年交易所及银行间全资产发行规模 1,603.11 亿元（截至 12 月 17 日）；2027 年预计 1,180 亿元。",
         fontsize=9.8, color="#607081")
fig.text(0.062, 0.028,
         "口径：交易所=上交所+深交所，排除中保登及非标；银行系=银行+理财子（含理财公司），其余归非银系。2026 年结构按最终获配 1,602.86 亿元计（剔除京东自持 0.25 亿元）；2027 年为预计值。来源：2026年ABS发行台账-1218-定稿。",
         fontsize=7.3, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"2026-2027银行系与非银系对比.{ext}", dpi=200)
print("ok")
