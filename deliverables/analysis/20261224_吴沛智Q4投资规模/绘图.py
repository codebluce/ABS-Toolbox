# -*- coding: utf-8 -*-
"""吴沛智 Q4 投资规模及 Q3 对比图。"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
d = json.loads((BASE / '结果.json').read_text(encoding='utf-8'))
rows = [r for r in d['汇总'] if r['机构负责人'] != '合计']

font_path = Path('/System/Library/Fonts/STHeiti Medium.ttc')
if not font_path.exists():
    font_path = Path('/Library/Fonts/Arial Unicode.ttf')
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    'font.family': font_manager.FontProperties(fname=str(font_path)).get_name(),
    'axes.unicode_minus': False, 'svg.fonttype': 'path', 'pdf.fonttype': 42,
})

BLUE = '#2F5D8C'
GRAY = '#B7C5D3'
ORANGE = '#B4642E'

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.6), facecolor='white',
                               gridspec_kw={'width_ratios': [1.45, 1]})
fig.subplots_adjust(left=0.075, right=0.975, top=0.755, bottom=0.16, wspace=0.24)

# 左：各负责人 Q4 获配
names = [r['机构负责人'] for r in rows][::-1]
vals = [r['Q4获配(亿元)'] for r in rows][::-1]
colors = [BLUE if n == '吴沛智' else GRAY for n in names]
y = list(range(len(names)))
ax1.barh(y, vals, height=0.58, color=colors, zorder=2)
for i, (n, v) in enumerate(zip(names, vals)):
    ax1.text(v + 5, i, f'{v:,.2f}', va='center', ha='left', fontsize=9.5,
             color=BLUE if n == '吴沛智' else '#3A4A5C',
             weight='bold' if n == '吴沛智' else 'normal')
ax1.set_yticks(y); ax1.set_yticklabels(names, fontsize=10.5)
ax1.set_xlim(0, 250)
ax1.set_xlabel('Q4 获配规模（亿元）', fontsize=9.5, color='#607081')
ax1.set_title('2026Q4 各负责人获配规模', fontsize=11.5, color='#3A4A5C', pad=10, loc='left')
ax1.spines[['top', 'right']].set_visible(False)
ax1.spines[['left', 'bottom']].set_color('#C9D2DB')
ax1.grid(axis='x', color='#E6EBF0', linewidth=0.8); ax1.set_axisbelow(True)
ax1.tick_params(axis='x', labelsize=8.5, colors='#7A8796')
ax1.tick_params(axis='y', length=0)

# 右：吴沛智 Q3 vs Q4
w = next(r for r in rows if r['机构负责人'] == '吴沛智')
q3, q4 = w['Q3获配(亿元)'], w['Q4获配(亿元)']
x = [0, 1]
bars = ax2.bar(x, [q3, q4], width=0.5, color=[GRAY, BLUE], zorder=2)
for i, v in enumerate([q3, q4]):
    ax2.text(i, v + 4, f'{v:,.2f}', ha='center', va='bottom', fontsize=11.5, weight='bold',
             color=BLUE if i == 1 else '#3A4A5C')
ax2.set_xticks(x); ax2.set_xticklabels(['2026Q3', '2026Q4'], fontsize=10.5)
ax2.set_ylim(0, 260)
ax2.set_ylabel('吴沛智获配（亿元）', fontsize=9.5, color='#607081')
ax2.set_title('吴沛智：Q3 → Q4', fontsize=11.5, color='#3A4A5C', pad=10, loc='left')
ax2.spines[['top', 'right']].set_visible(False)
ax2.spines[['left', 'bottom']].set_color('#C9D2DB')
ax2.grid(axis='y', color='#E6EBF0', linewidth=0.8); ax2.set_axisbelow(True)
ax2.tick_params(axis='y', labelsize=8.5, colors='#7A8796')
ax2.tick_params(axis='x', length=0, pad=6)
ax2.text(0.5, 236, f'增量 +{q4-q3:,.2f} 亿元（+{w["Q4较Q3增速(%)"]:.1f}%）',
         ha='center', va='center', fontsize=10, color=ORANGE, weight='bold')

fig.text(0.075, 0.935, '吴沛智在管机构：2026Q4 获配 206.77 亿元，占全市场 45.06%',
         fontsize=15.5, weight='bold', color='#172D43')
fig.text(0.075, 0.865, 'Q4 较 Q3 增加 80.03 亿元（+63.1%）；Q3 占比 33.36% → Q4 45.06%。',
         fontsize=9.8, color='#607081')
fig.text(0.075, 0.025,
         '口径：全资产、全场所、全部分层，按最终获配（认购份额）汇总；负责人映射以 JoySpace「26年机构分配表」为准。来源：2026年ABS发行台账-1218-定稿（Q4 截至 12 月 17 日）。',
         fontsize=7.4, color='#8A97A6')

for ext in ('png', 'svg'):
    fig.savefig(BASE / f'吴沛智Q4投资规模.{ext}', dpi=200)
print('ok')
