# -*- coding: utf-8 -*-
"""2026Q4 新增投资机构及新增角色。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
new = list(csv.DictReader(open(BASE / "新增机构.csv", encoding="utf-8-sig")))
roles = list(csv.DictReader(open(BASE / "老机构新角色.csv", encoding="utf-8-sig")))

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

items = [(f"{r['机构']}（新机构）", float(r["Q4获配(亿元)"]), "#2E7D74") for r in new]
items += [(f"{r['归属机构']}·{r['新增角色']}", float(r["Q4获配(亿元)"]), "#8FA8C8") for r in roles]
items.sort(key=lambda x: x[1])

fig, ax = plt.subplots(figsize=(9.4, 4.2), facecolor="white")
fig.subplots_adjust(left=0.30, right=0.93, top=0.76, bottom=0.14)
names = [i[0] for i in items]
vals = [i[1] for i in items]
bars = ax.barh(range(len(items)), vals, color=[i[2] for i in items], height=0.62)
for b, v in zip(bars, vals):
    ax.text(v + 0.05, b.get_y() + b.get_height() / 2, f"{v:.2f}", va="center", fontsize=9.5, color="#3A4A5C")
ax.set_yticks(range(len(items))); ax.set_yticklabels(names, fontsize=10)
ax.set_xlim(0, max(vals) * 1.16)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.tick_params(axis="y", length=0)
ax.tick_params(axis="x", labelsize=9, colors="#6B7A8A")
ax.grid(axis="x", color="#E6EBF0", linewidth=0.8); ax.set_axisbelow(True)

fig.text(0.30, 0.92, "2026Q4 新增投资机构与新增角色", fontsize=17, weight="bold", color="#172D43")
fig.text(0.30, 0.855, "全新机构 4 家合计 4.75 亿元；老机构新增角色 3 个合计 1.72 亿元。Q4 全部获配 383.90 亿元。",
         fontsize=9.5, color="#607081")
fig.text(0.30, 0.02, "口径：全品类资产、全部场所；机构按法人主体归并，角色后缀不拆分。",
         fontsize=8.5, color="#8A97A6")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"Q4新增机构.{ext}", dpi=200)
print("ok")
