# -*- coding: utf-8 -*-
"""吴沛智在管机构 2026 全年：建设银行 vs 在管投行五家。"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
data = json.loads((BASE / '结果.json').read_text(encoding='utf-8'))

font_path = Path('/System/Library/Fonts/STHeiti Medium.ttc')
if not font_path.exists():
    font_path = Path('/Library/Fonts/Arial Unicode.ttf')
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    'font.family': font_manager.FontProperties(fname=str(font_path)).get_name(),
    'axes.unicode_minus': False,
    'svg.fonttype': 'path',
})

BLUE = '#3B67A8'
RED = '#C94545'

ib = data['in_managed_ib_five']['by_institution']
ib = [x for x in ib if x['机构'] != '合计']
rows = [('建设银行', data['ccb']['total(亿元)'], 'bank')]
rows += [(x['机构'], x['2026获配(亿元)'], 'ib') for x in ib]
rows.sort(key=lambda x: -x[1])

names = [x[0] for x in rows]
vals = [x[1] for x in rows]
colors = [BLUE if x[2] == 'bank' else RED for x in rows]
y = list(range(len(rows)))[::-1]

fig, ax = plt.subplots(figsize=(6.9, 2.75), facecolor='white')
fig.subplots_adjust(left=0.175, right=0.975, top=0.75, bottom=0.25)

ax.barh(y, vals, height=0.52, color=colors, zorder=2)
for yy, v in zip(y, vals):
    shown = Decimal(str(v)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    ax.text(v + 0.35, yy, f'{shown:.2f}', ha='left', va='center', color='#35485B',
            fontsize=8.7, weight='bold', zorder=3)

ax.set_yticks(y)
ax.set_yticklabels(names, fontsize=9.1, color='#23384C')
ax.set_xlim(0, 28.6)
ax.set_xticks([0, 10, 20])
ax.tick_params(axis='x', labelsize=7.2, colors='#8491A0', length=2)
ax.tick_params(axis='y', length=0)
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.spines['bottom'].set_color('#CCD5DE')
ax.grid(axis='x', color='#E7ECF1', linewidth=0.7, zorder=0)
ax.set_axisbelow(True)

ib_total = data['in_managed_ib_five']['total(亿元)']
ccb_total = data['ccb']['total(亿元)']
fig.text(0.035, 0.925,
         f'吴沛智在管机构 2026 全年：建设银行 {ccb_total:.2f} 亿元，投行五家合计 {ib_total:.2f} 亿元',
         fontsize=10.9, weight='bold', color='#172D43')
fig.legend(
    handles=[Patch(facecolor=BLUE, label='建设银行'), Patch(facecolor=RED, label='在管投行五家')],
    loc='upper right', bbox_to_anchor=(0.975, 0.845), ncol=2, frameon=False,
    handlelength=1.0, handleheight=0.75, columnspacing=1.25, fontsize=8.0,
)
fig.text(0.035, 0.085,
         '口径：2026年（截至12/25）；全资产、全场所、全分层，按最终获配汇总；投行五家=中信证券投行、兴业证券、华泰资管、华福证券、国开证券。',
         fontsize=5.9, color='#8A97A6')
fig.text(0.035, 0.018, '来源：2026年ABS发行台账-1225-定稿。',
         fontsize=6.0, color='#8A97A6')

for ext in ('png', 'svg'):
    fig.savefig(BASE / f'吴沛智2026投行与建设银行.{ext}', dpi=220)
print('ok')
