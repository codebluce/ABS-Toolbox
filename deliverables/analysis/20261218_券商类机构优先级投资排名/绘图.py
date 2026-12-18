# -*- coding: utf-8 -*-
"""2026 年、2024—2026 年券商类机构优先级获配规模 Top 10 排名图。"""
import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "优先级券商机构排名.csv", encoding="utf-8-sig")))

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})


def fmt2(v):
    return str(Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def top(period_col, n=10):
    data = sorted(rows, key=lambda r: -float(r[period_col]))[:n]
    return [(r["券商机构"], float(r[period_col])) for r in data]


d26 = top("2026(亿元)")
d3y = top("2024-2026合计(亿元)")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.2), facecolor="white")
fig.subplots_adjust(left=0.075, right=0.975, top=0.76, bottom=0.145, wspace=0.30)

for ax, data, color, title, unit_max in (
    (ax1, d26, "#2F5D8C", "2026 年（截至 12 月 11 日）", 58),
    (ax2, d3y, "#2E7D6B", "2024—2026 年合计", 122),
):
    names = [x[0] for x in data][::-1]
    vals = [x[1] for x in data][::-1]
    y = range(len(names))
    ax.barh(list(y), vals, height=0.62, color=color, zorder=2)
    for i, v in enumerate(vals):
        ax.text(v + unit_max * 0.012, i, fmt2(v), va="center", fontsize=9.2, color="#2B3A4A")
    ax.set_yticks(list(y))
    ax.set_yticklabels(names, fontsize=10)
    ax.set_xlim(0, unit_max)
    ax.set_title(title, fontsize=11.5, color="#3A4A5C", pad=10, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#C9D2DB")
    ax.grid(axis="x", color="#E6EBF0", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", labelsize=8.5, colors="#7A8796")
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("获配规模（亿元）", fontsize=9, color="#7A8796")

fig.text(0.075, 0.925, "券商类机构优先级获配排名：中金公司、中信证券、申万宏源居前",
         fontsize=16.0, weight="bold", color="#172D43")
fig.text(0.075, 0.865, "2026 年券商类机构优先级获配 165.81 亿元；2024—2026 年合计 484.85 亿元。",
         fontsize=9.8, color="#607081")
fig.text(0.075, 0.025,
         "口径：优先级取分层为 优先A/优先级/优先A1/优先A2（不含优先B、中间级、次级、受益权、平层）；全资产、全场所；券商按法人主体合并各条线（中金公司含中金财富，财通证券含财通资管）。来源：2024—2026 年 ABS 发行台账。",
         fontsize=7.3, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"券商机构优先级排名.{ext}", dpi=200)
print("ok")
