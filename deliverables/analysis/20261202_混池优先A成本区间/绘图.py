# -*- coding: utf-8 -*-
"""2026年混池（金条&白取混发）优先A档票面成本走势。"""
import csv
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "明细.csv", encoding="utf-8-sig")))

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

colors = {"上交所": "#2E7D74", "银行间": "#2F5D8C"}

fig, ax = plt.subplots(figsize=(10.4, 5.0), facecolor="white")
fig.subplots_adjust(left=0.085, right=0.965, top=0.78, bottom=0.16)

for venue, color in colors.items():
    pts = [(datetime.strptime(r["簿记日"], "%Y-%m-%d"), float(r["票面成本"]) * 100)
           for r in rows if r["场所"] == venue]
    pts.sort()
    ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=70, color=color, label=venue, zorder=3, alpha=0.9)

ax.axhspan(1.60, 1.90, color="#EFF4F3", zorder=0)
ax.axhline(1.771, color="#B4642E", linestyle="--", linewidth=1.2, zorder=2)
ax.text(datetime(2026, 6, 3), 1.775, "规模加权 1.77%", fontsize=9.5, color="#B4642E")

ax.set_ylim(1.56, 1.93)
ax.set_yticks([1.60, 1.65, 1.70, 1.75, 1.80, 1.85, 1.90])
ax.set_yticklabels([f"{v:.2f}%" for v in [1.60, 1.65, 1.70, 1.75, 1.80, 1.85, 1.90]], fontsize=9.5)
ax.set_xlim(datetime(2026, 5, 25), datetime(2026, 12, 8))
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.grid(axis="y", color="#E6EBF0", linewidth=0.8)
ax.set_axisbelow(True)
ax.legend(loc="lower right", frameon=False, fontsize=10)

fig.text(0.085, 0.93, "2026年混池资产优先A档票面成本：1.60%–1.90%", fontsize=18, weight="bold", color="#172D43")
fig.text(0.085, 0.875, "金条&白取混发，23期，优先A发行额208.95亿元；6月低位后抬升，10月小幅回落，11月末回到1.90%。",
         fontsize=9.5, color="#607081")
fig.text(0.085, 0.025, "口径：2026年ABS发行台账（截至11月27日）；成本取票面利率，不含通道费。", fontsize=8.5, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"混池优先A成本走势.{ext}", dpi=200)
print("ok")
