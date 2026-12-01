# -*- coding: utf-8 -*-
"""平安理财深度分析配图。"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
d = json.loads((BASE / "汇总.json").read_text(encoding="utf-8"))

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

BLUE, TEAL, ORANGE, GREY = "#2F5D8C", "#2E7D74", "#B4642E", "#8A97A6"

# 图1：三年获配规模
years = ["2024", "2025", "2026"]
amts = [d[y]["全口径获配"] for y in years]
ranks = [13, d["2025"]["理财子排名"], d["2026"]["理财子排名"]]  # 2024为全口径排名

fig, ax = plt.subplots(figsize=(10.2, 5.6), facecolor="white")
fig.subplots_adjust(left=0.085, right=0.965, top=0.80, bottom=0.14)
bars = ax.bar(range(3), amts, color=[GREY, BLUE, TEAL], width=0.52)
for b, v in zip(bars, amts):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.1f}", ha="center", fontsize=14, weight="bold", color="#172D43")
ax.set_xticks(range(3))
ax.set_xticklabels([f"{y}年" for y in years], fontsize=12)
ax.set_ylabel("获配规模（亿元）", fontsize=10.5, color="#5A6B7C")
ax.set_ylim(0, 78)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.grid(axis="y", color="#E6EBF0", linewidth=0.8)
ax.set_axisbelow(True)

for i, r in enumerate(ranks):
    ax.text(i, 2.2, f"理财子第{r}名", ha="center", fontsize=10, color="white")

ax.annotate("", xy=(0.74, 26.4), xytext=(0.26, 39.7), arrowprops=dict(arrowstyle="->", color="#A9B4C0", lw=1.4))
ax.text(0.5, 34.5, "-33.4%", ha="center", fontsize=10.5, color="#7A8797")
ax.annotate("", xy=(1.74, 61.1), xytext=(1.26, 26.4), arrowprops=dict(arrowstyle="->", color="#A9B4C0", lw=1.4))
ax.text(1.36, 47.5, "+131.5%", ha="center", fontsize=10.5, color="#7A8797")

ax.text(0.02, 0.96, "占全部机构获配：2025年 0.65% → 2026年 4.17%\n标准口径同比：13.9亿 → 61.2亿，+340%",
        transform=ax.transAxes, fontsize=10.5, color="#2E7D74", va="top",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#F2F7F6", edgecolor="#CFE0DD"))

fig.text(0.085, 0.93, "平安理财投资京东ABS：三年获配规模", fontsize=19, weight="bold", color="#172D43")
fig.text(0.085, 0.875, "全口径含非标；2026年为1-11月（截至11月27日）。2024年排名为全口径，2025/2026为三场所标准口径。",
         fontsize=9.5, color="#607081")
fig.text(0.085, 0.022, "数据：2024-2026年ABS发行台账。", fontsize=8.5, color="#8A97A6")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"图1_三年规模.{ext}", dpi=200)
plt.close(fig)

# 图2：品种结构 2025 vs 2026（标准口径）
a25 = d["资产类型_标准"]["2025"]
a26 = d["资产类型_标准"]["2026"]
cats = ["保理", "赊销白条", "信托金条", "信托白取", "金条&白取混发"]
v25 = [a25.get(c, 0) for c in cats]
v26 = [a26.get(c, 0) for c in cats]

fig, ax = plt.subplots(figsize=(9.6, 5.2), facecolor="white")
fig.subplots_adjust(left=0.20, right=0.93, top=0.80, bottom=0.13)
y = range(len(cats))
h = 0.34
b1 = ax.barh([i + h / 2 for i in y], v25, height=h, color="#9DB3C8", label="2025年（标准口径）")
b2 = ax.barh([i - h / 2 for i in y], v26, height=h, color=TEAL, label="2026年1-11月")
for bars, vals in ((b1, v25), (b2, v26)):
    for b, v in zip(bars, vals):
        if v > 0:
            ax.text(v + 0.4, b.get_y() + b.get_height() / 2, f"{v:.1f}", va="center", fontsize=9.5, color="#3A4A5C")
ax.set_yticks(list(y))
ax.set_yticklabels(cats, fontsize=11)
ax.set_xlim(0, 27)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.grid(axis="x", color="#E6EBF0", linewidth=0.8)
ax.set_axisbelow(True)
ax.legend(loc="upper right", bbox_to_anchor=(0.99, 0.99), frameon=False, fontsize=10)
fig.text(0.20, 0.93, "平安理财投资品种结构：从单一金条转向保理+白条双主力", fontsize=17, weight="bold", color="#172D43")
fig.text(0.20, 0.875, "仅上交所/深交所/银行间，剔除中保登及非标；单位亿元。", fontsize=9.5, color="#607081")
fig.text(0.20, 0.022, "数据：2025年、2026年ABS发行台账。", fontsize=8.5, color="#8A97A6")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"图2_品种结构.{ext}", dpi=200)
plt.close(fig)

# 图3：2026月度节奏
m = d["月度"]["2026"]
months = [str(i) for i in range(1, 12)]
vals = [m.get(k, 0) for k in months]
fig, ax = plt.subplots(figsize=(9.6, 4.2), facecolor="white")
fig.subplots_adjust(left=0.085, right=0.97, top=0.80, bottom=0.16)
bars = ax.bar(months, vals, color=TEAL, width=0.6)
for b, v in zip(bars, vals):
    if v > 0:
        ax.text(b.get_x() + b.get_width() / 2, v + 0.2, f"{v:.1f}", ha="center", fontsize=9, color="#3A4A5C")
ax.set_xticks(range(len(months)))
ax.set_xticklabels([f"{i}月" for i in range(1, 12)], fontsize=9.5)
ax.set_ylabel("获配（亿元）", fontsize=9.5, color="#5A6B7C")
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.grid(axis="y", color="#E6EBF0", linewidth=0.8)
ax.set_axisbelow(True)
fig.text(0.085, 0.93, "2026年平安理财月度获配节奏", fontsize=16, weight="bold", color="#172D43")
fig.text(0.085, 0.875, "5月单月13.2亿元为全年峰值；7月后节奏放缓。", fontsize=9.5, color="#607081")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"图3_月度节奏.{ext}", dpi=200)
plt.close(fig)

# 图4：场所结构
v25 = d["分场所"]["2025"]; v26 = d["分场所"]["2026"]
venues = ["上交所", "深交所", "银行间"]
fig, ax = plt.subplots(figsize=(8.4, 3.8), facecolor="white")
fig.subplots_adjust(left=0.10, right=0.97, top=0.78, bottom=0.16)
x = range(3)
b1 = ax.bar([i - 0.19 for i in x], [v25[v] for v in venues], width=0.36, color="#9DB3C8", label="2025年")
b2 = ax.bar([i + 0.19 for i in x], [v26[v] for v in venues], width=0.36, color=TEAL, label="2026年1-11月")
for bars in (b1, b2):
    for b in bars:
        v = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, v + 0.5, f"{v:.1f}", ha="center", fontsize=9, color="#3A4A5C")
ax.set_xticks(list(x)); ax.set_xticklabels(venues, fontsize=11)
ax.set_ylabel("获配（亿元）", fontsize=9.5, color="#5A6B7C")
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.grid(axis="y", color="#E6EBF0", linewidth=0.8); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=9.5)
fig.text(0.10, 0.93, "场所结构：2026年转向以上交所为主", fontsize=16, weight="bold", color="#172D43")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"图4_场所结构.{ext}", dpi=200)
plt.close(fig)
print("done")
