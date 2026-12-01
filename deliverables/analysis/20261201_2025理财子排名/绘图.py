# -*- coding: utf-8 -*-
"""2025年理财子三场所合并中标份额排名图（按场所堆叠）。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "合并排名.csv", encoding="utf-8-sig")))
rows.sort(key=lambda r: int(r["排名"]), reverse=True)

names = [r["理财子"] for r in rows]
vals = [float(r["中标份额(亿元)"]) for r in rows]
seg = {v: [float(r[v]) for r in rows] for v in ["银行间", "上交所", "深交所"]}
total_wm = sum(vals)
total_all = 2144.97

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

colors = {"银行间": "#2F5D8C", "上交所": "#2E7D74", "深交所": "#B4642E"}
fig, ax = plt.subplots(figsize=(10.6, 8.0), facecolor="white")
fig.subplots_adjust(left=0.135, right=0.90, top=0.845, bottom=0.075)
left = [0.0] * len(names)
for v in ["银行间", "上交所", "深交所"]:
    ax.barh(range(len(names)), seg[v], left=left, color=colors[v], height=0.68, label=v)
    left = [a + b for a, b in zip(left, seg[v])]
for i, v in enumerate(vals):
    ax.text(v + 1.6, i, f"{v:.1f}", va="center", fontsize=9.5, color="#3A4A5C")
ax.set_yticks(range(len(names)))
ax.set_yticklabels(names, fontsize=10.5)
ax.set_xlim(0, max(vals) * 1.10)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.tick_params(axis="x", labelsize=9, colors="#6B7A8A")
ax.grid(axis="x", color="#E6EBF0", linewidth=0.8)
ax.set_axisbelow(True)

fig.text(0.135, 0.945, "2025年理财子中标份额合并排名", fontsize=21, weight="bold", color="#172D43")
fig.text(0.135, 0.905, f"银行间 + 上交所 + 深交所  |  理财子合计 {total_wm:.1f} 亿元，占全部获配 {total_wm/total_all*100:.1f}%  |  全年",
         fontsize=10.5, color="#607081")
fig.legend(handles=[Patch(facecolor=colors[v], label=v) for v in ["银行间", "上交所", "深交所"]],
           loc="upper right", bbox_to_anchor=(0.90, 0.955), ncol=3, frameon=False,
           fontsize=10, handlelength=1.1, handleheight=0.8, columnspacing=1.4)
fig.text(0.135, 0.018, "口径：2025年发行台账，仅上交所/深交所/银行间，剔除中保登及非标；员工理财、理财定制不计入。",
         fontsize=8.5, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"理财子合并排名.{ext}", dpi=200)
print("saved")
