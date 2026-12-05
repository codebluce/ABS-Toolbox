# -*- coding: utf-8 -*-
"""四家机构在信托原始权益人项目中的次级/受益权获配（Q3 vs Q4）。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "汇总.csv", encoding="utf-8-sig")))
rows = [r for r in rows if r["机构"] != "合计"]

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

names = [r["机构"] for r in rows]
q3 = [float(r["Q3(亿元)"]) for r in rows]
q4 = [float(r["Q4(亿元)"]) for r in rows]

fig, ax = plt.subplots(figsize=(8.6, 4.2), facecolor="white")
fig.subplots_adjust(left=0.10, right=0.97, top=0.78, bottom=0.16)
x = range(len(names))
b1 = ax.bar([i - 0.19 for i in x], q3, width=0.36, color="#9DB3C8", label="2026Q3")
b2 = ax.bar([i + 0.19 for i in x], q4, width=0.36, color="#2E7D74", label="2026Q4")
for bars in (b1, b2):
    for b in bars:
        v = b.get_height()
        if v > 0:
            ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.2f}", ha="center", fontsize=9, color="#3A4A5C")
ax.set_xticks(list(x)); ax.set_xticklabels(names, fontsize=10.5)
ax.set_ylabel("获配（亿元）", fontsize=9.5, color="#5A6B7C")
ax.set_ylim(0, 1.6)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.grid(axis="y", color="#E6EBF0", linewidth=0.8); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=9.5)
fig.text(0.10, 0.92, "信托原始权益人项目：次级/受益权获配", fontsize=16, weight="bold", color="#172D43")
fig.text(0.10, 0.855, "仅计分层为“次级”“受益权”；剔除东裕、金采、尚乘等非信托原始权益人项目。", fontsize=9.2, color="#607081")
fig.text(0.10, 0.025, "口径：2026年ABS发行台账（截至12月4日）；单位亿元。", fontsize=8.5, color="#8A97A6")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"信托项目次级受益权_Q3Q4.{ext}", dpi=200)
print("ok")
