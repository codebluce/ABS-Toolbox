# -*- coding: utf-8 -*-
"""吴沛智在管特定机构 2026Q4 获配规模。"""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent

font_path = Path('/System/Library/Fonts/STHeiti Medium.ttc')
if not font_path.exists():
    font_path = Path('/Library/Fonts/Arial Unicode.ttf')
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    'font.family': font_manager.FontProperties(fname=str(font_path)).get_name(),
    'axes.unicode_minus': False, 'svg.fonttype': 'path', 'pdf.fonttype': 42,
})

items = [('建设银行', 14.90), ('中信证券（投行）', 4.20), ('国开证券（投行）', 1.00), ('华福证券（投行）', 0.00)]
names = [x[0] for x in items][::-1]
vals = [x[1] for x in items][::-1]
colors = ['#2F5D8C' if v > 0 else '#C9D2DB' for v in vals]

y = list(range(len(names)))
fig, ax = plt.subplots(figsize=(7.8, 3.4), facecolor='white')
fig.subplots_adjust(left=0.23, right=0.95, top=0.72, bottom=0.22)
ax.barh(y, vals, height=0.55, color=colors, zorder=2)
for i, v in enumerate(vals):
    ax.text(v + 0.2, i, f'{v:.2f}' + (' 亿元' if v > 0 else '（Q4 未获配）'), va='center', ha='left',
            fontsize=10, color='#263448' if v > 0 else '#8A97A6')
ax.set_yticks(y); ax.set_yticklabels(names, fontsize=10.5)
ax.set_xlim(0, 19)
ax.set_xlabel('2026Q4 获配规模（亿元）', fontsize=9.5, color='#607081')
ax.spines[['top', 'right']].set_visible(False)
ax.spines[['left', 'bottom']].set_color('#C9D2DB')
ax.grid(axis='x', color='#E6EBF0', linewidth=0.8); ax.set_axisbelow(True)
ax.tick_params(axis='x', labelsize=8.5, colors='#7A8796')
ax.tick_params(axis='y', length=0)
fig.text(0.055, 0.91, '吴沛智在管特定机构：2026Q4 获配规模', fontsize=14, weight='bold', color='#172D43')
fig.text(0.055, 0.025,
         '口径：全资产、全场所、全分层，按最终获配汇总；Q4 截至 2026-12-17；管理名单为 JoySpace「【最新】26机构分配表」。',
         fontsize=7.0, color='#8A97A6')
for ext in ('png', 'svg'):
    fig.savefig(BASE / f'吴沛智Q4特定机构获配.{ext}', dpi=200)
print('ok')
