# -*- coding: utf-8 -*-
"""三场所理财子中标份额排名横向柱状图（各取前10）。"""
import csv
import os
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "结果.csv", encoding="utf-8-sig")))

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False,
    "svg.fonttype": "path",
    "pdf.fonttype": 42,
})

venues = ["银行间", "上交所", "深交所"]
data = defaultdict(list)
summary = {}
for r in rows:
    v = r["场所"]
    if r["理财子"] == "理财子合计":
        summary[v] = (float(r["中标份额(亿元)"]), float(r["占该场所全部获配"]))
    elif r["理财子"] == "该场所全部机构合计":
        summary[v] = summary.get(v, (0, 0)) + (float(r["中标份额(亿元)"]),)
    elif r["排名"]:
        data[v].append((r["理财子"], float(r["中标份额(亿元)"])))

fig, axes = plt.subplots(1, 3, figsize=(13.8, 5.6), facecolor="white")
fig.subplots_adjust(left=0.082, right=0.985, top=0.795, bottom=0.10, wspace=0.60)
fig.text(0.082, 0.925, "2026年各理财子中标份额排名", fontsize=21, weight="bold", color="#172D43")
fig.text(0.082, 0.868, "上交所 · 深交所 · 银行间  |  按最终认购份额，单位亿元  |  截至 2026-11-27",
         fontsize=11, color="#607081")

colors = {"银行间": "#2F5D8C", "上交所": "#2E7D74", "深交所": "#B4642E"}
for ax, v in zip(axes, venues):
    items = data[v][:10][::-1]
    names = [x[0] for x in items]
    vals = [x[1] for x in items]
    bars = ax.barh(range(len(vals)), vals, color=colors[v], height=0.68)
    ax.set_yticks(range(len(vals)))
    ax.set_yticklabels(names, fontsize=10.5)
    ax.set_title(f"{v}  理财子合计 {summary[v][0]:.1f} 亿（占 {summary[v][1]:.0f}%）",
                 fontsize=12.5, color="#172D43", pad=10, loc="left")
    for b, val in zip(bars, vals):
        ax.text(b.get_width() + max(vals) * 0.015, b.get_y() + b.get_height() / 2,
                f"{val:.1f}", va="center", fontsize=9.5, color="#3A4A5C")
    ax.set_xlim(0, max(vals) * 1.18)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#C9D2DB")
    ax.tick_params(axis="x", labelsize=9, colors="#6B7A8A")
    ax.grid(axis="x", color="#E6EBF0", linewidth=0.8)
    ax.set_axisbelow(True)

fig.text(0.082, 0.022, "口径：2026年发行台账，仅上交所/深交所/银行间，剔除中保登及非标；理财子按机构名识别，员工理财不计入。",
         fontsize=8.5, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"理财子分场所排名.{ext}", dpi=200)
print("saved")
