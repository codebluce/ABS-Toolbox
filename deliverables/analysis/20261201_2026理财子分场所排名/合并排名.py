# -*- coding: utf-8 -*-
"""2026年三场所合并的理财子中标份额排名（含场所拆分）。"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(BASE / "结果.csv", encoding="utf-8-sig")))

amt = defaultdict(float)
byv = defaultdict(lambda: defaultdict(float))
for r in rows:
    if r["排名"]:
        n = r["理财子"]
        a = float(r["中标份额(亿元)"])
        amt[n] += a
        byv[n][r["场所"]] += a

total_all = 1466.53
total_wm = sum(amt.values())
ranked = sorted(amt.items(), key=lambda x: -x[1])

out = []
for i, (name, a) in enumerate(ranked, 1):
    out.append({
        "排名": i, "理财子": name, "中标份额(亿元)": round(a, 4),
        "占全部机构获配": round(a / total_all * 100, 2),
        "占理财子合计": round(a / total_wm * 100, 2),
        "银行间": round(byv[name].get("银行间", 0), 4),
        "上交所": round(byv[name].get("上交所", 0), 4),
        "深交所": round(byv[name].get("深交所", 0), 4),
    })
with open(BASE / "合并排名.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)

font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
if not font_path.exists():
    font_path = Path("/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=str(font_path)).get_name(),
    "axes.unicode_minus": False, "svg.fonttype": "path", "pdf.fonttype": 42,
})

names = [n for n, _ in ranked][::-1]
vals = [a for _, a in ranked][::-1]
colors = {"银行间": "#2F5D8C", "上交所": "#2E7D74", "深交所": "#B4642E"}

fig, ax = plt.subplots(figsize=(10.6, 8.4), facecolor="white")
fig.subplots_adjust(left=0.135, right=0.90, top=0.845, bottom=0.075)
left = [0.0] * len(names)
for v in ["银行间", "上交所", "深交所"]:
    seg = [byv[n].get(v, 0) for n in names]
    ax.barh(range(len(names)), seg, left=left, color=colors[v], height=0.68, label=v)
    left = [a + b for a, b in zip(left, seg)]
for i, v in enumerate(vals):
    ax.text(v + 1.2, i, f"{v:.1f}", va="center", fontsize=9.5, color="#3A4A5C")
ax.set_yticks(range(len(names)))
ax.set_yticklabels(names, fontsize=10.5)
ax.set_xlim(0, max(vals) * 1.10)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#C9D2DB")
ax.tick_params(axis="x", labelsize=9, colors="#6B7A8A")
ax.grid(axis="x", color="#E6EBF0", linewidth=0.8)
ax.set_axisbelow(True)

fig.text(0.135, 0.945, "2026年理财子中标份额合并排名", fontsize=21, weight="bold", color="#172D43")
fig.text(0.135, 0.905, f"银行间 + 上交所 + 深交所  |  理财子合计 {total_wm:.1f} 亿元，占全部获配 {total_wm/total_all*100:.1f}%  |  截至 2026-11-27",
         fontsize=10.5, color="#607081")
fig.legend(handles=[Patch(facecolor=colors[v], label=v) for v in ["银行间", "上交所", "深交所"]],
           loc="upper right", bbox_to_anchor=(0.90, 0.955), ncol=3, frameon=False,
           fontsize=10, handlelength=1.1, handleheight=0.8, columnspacing=1.4)
fig.text(0.135, 0.018, "口径：2026年发行台账，仅上交所/深交所/银行间，剔除中保登及非标；员工理财不计入。",
         fontsize=8.5, color="#8A97A6")

for ext in ("png", "svg"):
    fig.savefig(BASE / f"理财子合并排名.{ext}", dpi=200)
print("saved", len(out))
