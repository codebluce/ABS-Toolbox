# -*- coding: utf-8 -*-
"""建信理财、建信信托 2025 vs 2026 全年获配规模。"""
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
summary = {x['机构']: x for x in data['summary']}

font_path = Path('/System/Library/Fonts/STHeiti Medium.ttc')
if not font_path.exists():
    font_path = Path('/Library/Fonts/Arial Unicode.ttf')
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    'font.family': font_manager.FontProperties(fname=str(font_path)).get_name(),
    'axes.unicode_minus': False,
    'svg.fonttype': 'path',
})

LIGHT = '#A9BCD0'
BLUE = '#3B67A8'
names = ['建信理财', '建信信托']
v25 = [summary[n]['2025获配(亿元)'] for n in names]
v26 = [summary[n]['2026获配(亿元)'] for n in names]
g26 = [summary[n]['增幅(%)'] for n in names]


def fmt(v, nd=2):
    return Decimal(str(v)).quantize(Decimal('0.01') if nd == 2 else Decimal('0.1'), rounding=ROUND_HALF_UP)


fig, ax = plt.subplots(figsize=(6.2, 2.45), facecolor='white')
fig.subplots_adjust(left=0.09, right=0.975, top=0.73, bottom=0.27)

x = [0, 1]
w = 0.32
b1 = ax.bar([i - w / 2 for i in x], v25, width=w, color=LIGHT, zorder=2, label='2025全年')
b2 = ax.bar([i + w / 2 for i in x], v26, width=w, color=BLUE, zorder=2, label='2026年（截至12/25）')

for i in x:
    ax.text(i - w / 2, v25[i] + 0.9, f'{fmt(v25[i]):.2f}亿', ha='center', va='bottom',
            fontsize=8.4, color='#5D6F80', zorder=3)
    ax.text(i + w / 2, v26[i] + 0.9, f'{fmt(v26[i]):.2f}亿', ha='center', va='bottom',
            fontsize=8.7, color='#294866', weight='bold', zorder=3)
    ax.text(i + w / 2, v26[i] / 2, f'+{fmt(g26[i], 1):.1f}%', ha='center', va='center',
            fontsize=8.1, color='white', weight='bold', zorder=3)

ax.set_xticks(x)
ax.set_xticklabels(names, fontsize=9.8, color='#23384C')
ax.set_ylim(0, 52)
ax.set_yticks([0, 10, 20, 30, 40, 50])
ax.tick_params(axis='y', labelsize=7.2, colors='#8491A0', length=2)
ax.tick_params(axis='x', length=0)
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.spines['bottom'].set_color('#CCD5DE')
ax.grid(axis='y', color='#E7ECF1', linewidth=0.7, zorder=0)
ax.set_axisbelow(True)

fig.text(0.04, 0.925, '建信理财、建信信托 2026 年获配同比 +80.1%、+70.1%',
         fontsize=11.3, weight='bold', color='#172D43')
fig.legend(handles=[Patch(facecolor=LIGHT, label='2025全年'), Patch(facecolor=BLUE, label='2026年（截至12/25）')],
           loc='upper right', bbox_to_anchor=(0.975, 0.845), ncol=2, frameon=False,
           handlelength=1.0, handleheight=0.75, columnspacing=1.3, fontsize=7.9)
fig.text(0.04, 0.09,
         '口径：2025年全年 vs 2026年截至12/25；仅上交所、深交所、银行间，全资产、全分层，按最终获配（认购份额）汇总。',
         fontsize=6.0, color='#8A97A6')
fig.text(0.04, 0.02, '来源：2025年ABS发行台账、2026年ABS发行台账-1225-定稿。',
         fontsize=6.0, color='#8A97A6')

for ext in ('png', 'svg'):
    fig.savefig(BASE / f'建信理财建信信托2026同比.{ext}', dpi=220)
print('ok')
