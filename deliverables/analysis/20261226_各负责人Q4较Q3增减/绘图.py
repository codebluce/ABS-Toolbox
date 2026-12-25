# -*- coding: utf-8 -*-
"""各负责人 2026Q4 较 Q3 获配增量与增幅。"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
rows = json.loads((BASE / '结果.json').read_text(encoding='utf-8'))
rows = [r for r in rows if r['机构负责人'] != '合计'][::-1]

font_path = Path('/System/Library/Fonts/STHeiti Medium.ttc')
if not font_path.exists():
    font_path = Path('/Library/Fonts/Arial Unicode.ttf')
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    'font.family': font_manager.FontProperties(fname=str(font_path)).get_name(),
    'axes.unicode_minus': False, 'svg.fonttype': 'path', 'pdf.fonttype': 42,
})

POS = '#2F5D8C'
NEG = '#C0504D'
names = [r['机构负责人'] for r in rows]
inc = [r['增量(亿元)'] for r in rows]
pct = [r['增幅(%)'] for r in rows]
y = list(range(len(names)))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.0), facecolor='white', sharey=True)
fig.subplots_adjust(left=0.10, right=0.975, top=0.74, bottom=0.20, wspace=0.18)

ax1.barh(y, inc, height=0.56, color=[POS if v >= 0 else NEG for v in inc], zorder=2)
ax1.axvline(0, color='#9AA7B5', linewidth=1)
for i, v in enumerate(inc):
    ax1.text(v + (1.5 if v >= 0 else -1.5), i, f'{v:+.2f}', va='center', ha='left' if v >= 0 else 'right',
             fontsize=10, color=POS if v >= 0 else NEG, weight='bold')
ax1.set_yticks(y); ax1.set_yticklabels(names, fontsize=10.5)
ax1.set_xlim(-30, 110)
ax1.set_xlabel('增量（亿元）', fontsize=9.5, color='#607081')
ax1.set_title('Q4 较 Q3 增量（亿元）', fontsize=11.5, color='#3A4A5C', pad=10, loc='left')
ax1.spines[['top', 'right', 'left']].set_visible(False)
ax1.spines['bottom'].set_color('#C9D2DB')
ax1.grid(axis='x', color='#E6EBF0', linewidth=0.8); ax1.set_axisbelow(True)
ax1.tick_params(axis='x', labelsize=8.5, colors='#7A8796')
ax1.tick_params(axis='y', length=0)

ax2.barh(y, pct, height=0.56, color=[POS if v >= 0 else NEG for v in pct], zorder=2)
ax2.axvline(0, color='#9AA7B5', linewidth=1)
for i, v in enumerate(pct):
    ax2.text(v + (1.2 if v >= 0 else -1.2), i, f'{v:+.1f}%', va='center', ha='left' if v >= 0 else 'right',
             fontsize=10, color=POS if v >= 0 else NEG, weight='bold')
ax2.set_xlim(-25, 85)
ax2.set_xlabel('增幅（%）', fontsize=9.5, color='#607081')
ax2.set_title('Q4 较 Q3 增幅（%）', fontsize=11.5, color='#3A4A5C', pad=10, loc='left')
ax2.spines[['top', 'right', 'left']].set_visible(False)
ax2.spines['bottom'].set_color('#C9D2DB')
ax2.grid(axis='x', color='#E6EBF0', linewidth=0.8); ax2.set_axisbelow(True)
ax2.tick_params(axis='x', labelsize=8.5, colors='#7A8796')
ax2.tick_params(axis='y', length=0)

fig.text(0.06, 0.92, '各负责人 2026Q4 较 Q3：吴沛智增量 +91.59 亿元、增幅 +68.9% 居首',
         fontsize=13.5, weight='bold', color='#172D43')
fig.text(0.06, 0.025,
         '口径：全资产、全场所、全分层，按最终获配（认购份额）汇总；Q3 与 Q4 均按最新机构名单口径重算；Q4 截至 2026-12-25。来源：2026年ABS发行台账-1225-定稿。',
         fontsize=7.2, color='#8A97A6')
for ext in ('png', 'svg'):
    fig.savefig(BASE / f'各负责人Q4较Q3增减.{ext}', dpi=200)
print('ok')
