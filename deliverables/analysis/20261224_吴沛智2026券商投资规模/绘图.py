# -*- coding: utf-8 -*-
"""2026 全年：吴沛智在管券商投资规模图。"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
d = json.loads((BASE / '结果.json').read_text(encoding='utf-8'))
rows = d['券商汇总'][::-1]
names = [r['券商'] for r in rows]
vals = [r['2026获配(亿元)'] for r in rows]

font_path = Path('/System/Library/Fonts/STHeiti Medium.ttc')
if not font_path.exists():
    font_path = Path('/Library/Fonts/Arial Unicode.ttf')
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    'font.family': font_manager.FontProperties(fname=str(font_path)).get_name(),
    'axes.unicode_minus': False, 'svg.fonttype': 'path', 'pdf.fonttype': 42,
})

fig, ax = plt.subplots(figsize=(8.4, 4.8), facecolor='white')
fig.subplots_adjust(left=0.12, right=0.95, top=0.78, bottom=0.17)
y = list(range(len(names)))
colors = ['#2F5D8C' if v >= 10 else '#9DB4C9' for v in vals]
ax.barh(y, vals, height=0.58, color=colors, zorder=2)
for i, v in enumerate(vals):
    ax.text(v + 0.6, i, f'{v:.2f}' + (' 亿元' if v >= 1 else ''), va='center', ha='left',
            fontsize=9.5, color='#263448' if v >= 10 else '#3A4A5C',
            weight='bold' if v >= 10 else 'normal')
ax.set_yticks(y); ax.set_yticklabels(names, fontsize=10.5)
ax.set_xlim(0, 52)
ax.set_xlabel('2026 全年获配规模（亿元）', fontsize=9.5, color='#607081')
ax.spines[['top', 'right']].set_visible(False)
ax.spines[['left', 'bottom']].set_color('#C9D2DB')
ax.grid(axis='x', color='#E6EBF0', linewidth=0.8); ax.set_axisbelow(True)
ax.tick_params(axis='x', labelsize=8.5, colors='#7A8796')
ax.tick_params(axis='y', length=0)
fig.text(0.045, 0.92, '吴沛智在管券商 2026 全年获配 101.79 亿元，中信证券与中信建投占八成',
         fontsize=13, weight='bold', color='#172D43')
fig.text(0.045, 0.845, '其中券商投行条线 30.54 亿元，占券商类 30.0%；券商类占全市场获配 5.23%。',
         fontsize=9.2, color='#607081')
fig.text(0.045, 0.025,
         '口径：2026 全年（截至 12 月 17 日），全资产、全场所、全分层，按最终获配汇总；管理名单为 JoySpace「【最新】26机构分配表」。来源：2026年ABS发行台账-1218-定稿。',
         fontsize=7.0, color='#8A97A6')
for ext in ('png', 'svg'):
    fig.savefig(BASE / f'吴沛智2026券商投资规模.{ext}', dpi=200)
print('ok')
