# -*- coding: utf-8 -*-
"""耘睿四期投资者中标排名（按项目堆叠）。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "四期合并排名.csv", encoding="utf-8-sig")))
PROJECTS = ["耘睿26-1", "耘睿26-2", "耘睿29-1", "耘睿30-3"]
COLORS = {"耘睿26-1": "#2F5D8C", "耘睿26-2": "#2E7D74", "耘睿29-1": "#B4642E", "耘睿30-3": "#7A6AA8"}

top = rows[:12][::-1]
names = [r["投资者"] for r in top]
vals = [float(r["合计(亿元)"]) for r in top]
seg = {p: [float(r[p]) for r in top] for p in PROJECTS}

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

fig, ax = plt.subplots(figsize=(10.4, 6.2), facecolor="white")
fig.subplots_adjust(left=0.235, right=0.93, top=0.79, bottom=0.10)
left = [0.0] * len(names)
for p in PROJECTS:
    ax.barh(range(len(names)), seg[p], left=left, color=COLORS[p], height=0.66, label=p)
    left = [a + b for a, b in zip(left, seg[p])]
for i, v in enumerate(vals):
    ax.text(v + 0.12, i, f"{v:.2f}", va="center", fontsize=9.5, color="#3A4A5C")
ax.set_yticks(range(len(names)))
ax.set_yticklabels(names, fontsize=10.5)
ax.set_xlim(0, max(vals) * 1.12)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.tick_params(axis="x", labelsize=9, colors="#6B7A8A")
ax.grid(axis="x", color="#E6EBF0", linewidth=0.8)
ax.set_axisbelow(True)

fig.text(0.235, 0.945, "耘睿四期投资者中标排名（12月3日簿记）", fontsize=19, weight="bold", color="#172D43")
fig.text(0.235, 0.895, "耘睿26-1、26-2、29-1、30-3，每期10亿元，合计40亿元；28家投资者，前五大占59.9%",
         fontsize=9.8, color="#607081")
fig.legend(handles=[Patch(facecolor=COLORS[p], label=p) for p in PROJECTS],
           loc="upper right", bbox_to_anchor=(0.93, 0.955), ncol=4, frameon=False,
           fontsize=9.5, handlelength=1.1, handleheight=0.8, columnspacing=1.2)
fig.text(0.235, 0.02, "口径：2026年ABS发行台账-1204定稿；按认购份额累加，含优先A/优先B/中间级/受益权。",
         fontsize=8.5, color="#8A97A6")
for ext in ("png", "svg"):
    fig.savefig(BASE / f"耘睿四期投资者排名.{ext}", dpi=200)
print("ok")
