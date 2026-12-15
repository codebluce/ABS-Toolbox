# -*- coding: utf-8 -*-
"""中行承销项目中银理财获配。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "明细.csv", encoding="utf-8-sig")))
rows = rows[::-1]

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

labels = [r["项目名称"].replace("（续发）", "（续）") for r in rows]
vals = [float(r["中银理财获配(亿元)"]) for r in rows]

fig, ax = plt.subplots(figsize=(9.2, 3.9), facecolor="white")
fig.subplots_adjust(left=0.30, right=0.90, top=0.72, bottom=0.17)
bars = ax.barh(range(len(vals)), vals, color="#2F5D8C", height=0.58)
for b, v, r in zip(bars, vals, rows):
    if v > 0:
        ax.text(v + 0.04, b.get_y() + b.get_height() / 2, f"{v:.2f}", va="center", fontsize=9.5, color="#3A4A5C")
    else:
        ax.text(0.04, b.get_y() + b.get_height() / 2, "未参与", va="center", fontsize=9, color="#A0AAB6")
ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=9.5)
ax.set_xlim(0, 2.45)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.grid(axis="x", color="#E6EBF0", linewidth=0.8); ax.set_axisbelow(True)
ax.tick_params(axis="y", length=0)
ax.tick_params(axis="x", labelsize=8.5, colors="#6B7A8A")

fig.text(0.30, 0.93, "中国银行承销项目中中银理财获配：2026 年合计 8.00 亿元", fontsize=13.5, weight="bold", color="#172D43")
fig.text(0.30, 0.845, "中国银行任联席承销商的 7 个银行间项目，中银理财参与 6 个。",
         fontsize=9.3, color="#607081")
fig.text(0.30, 0.02, "口径：联席承销商字段含“中行”，按认购份额累加；2026 年截至 12 月 11 日。",
         fontsize=8.0, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"中行承销项目中银理财.{ext}", dpi=220, facecolor="white")
print("ok")
