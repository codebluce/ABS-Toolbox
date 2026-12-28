# -*- coding: utf-8 -*-
"""吴沛智在管非银机构 2026 年获配规模与占发行规模比例（按场所）。"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
data = json.loads((BASE / '结果.json').read_text(encoding='utf-8'))
rows = {x['场所']: x for x in data['summary']}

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
TEAL = '#258B83'

items = [
    ('交易所', rows['交易所（上交所+深交所）'], BLUE),
    ('银行间', rows['银行间'], TEAL),
]
labels = [x[0] for x in items]
vals = [x[1]['在管非银获配(亿元)'] for x in items]
shares = [x[1]['占发行规模(%)'] for x in items]
colors = [x[2] for x in items]
y = [1, 0]

fig, ax = plt.subplots(figsize=(6.9, 2.25), facecolor='white')
fig.subplots_adjust(left=0.125, right=0.985, top=0.72, bottom=0.27)

ax.barh(y, vals, height=0.48, color=colors, zorder=2)
for yy, v, s in zip(y, vals, shares):
    shown = Decimal(str(v)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    ax.text(v + 3.5, yy, f'{shown:.2f}亿 · 占发行规模 {s:.2f}%', ha='left', va='center',
            color='#35485B', fontsize=8.4, weight='bold', zorder=3)

ax.set_yticks(y)
ax.set_yticklabels(labels, fontsize=8.8, color='#23384C')
ax.set_xlim(0, 345)
ax.set_xticks([0, 100, 200, 300])
ax.tick_params(axis='x', labelsize=7.2, colors='#8491A0', length=2)
ax.tick_params(axis='y', length=0)
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.spines['bottom'].set_color('#CCD5DE')
ax.grid(axis='x', color='#E7ECF1', linewidth=0.7, zorder=0)
ax.set_axisbelow(True)

total = data['wu_nonbank_total_three_venues(亿元)']
total_row = rows['合计（银行间+交易所）']
fig.text(0.035, 0.925,
         f'吴沛智在管非银机构 2026 年获配 {total:.2f} 亿元，占三场所发行规模 {total_row["占发行规模(%)"]:.2f}%',
         fontsize=10.2, weight='bold', color='#172D43')
fig.text(0.035, 0.10,
         '口径：2026年（截至12/25）；交易所=上交所+深交所；全资产、全分层；非银=剔除银行和理财子；按最终获配汇总。',
         fontsize=5.8, color='#8A97A6')
fig.text(0.035, 0.025, '来源：2026年ABS发行台账-1225-定稿。',
         fontsize=6.0, color='#8A97A6')

for ext in ('png', 'svg'):
    fig.savefig(BASE / f'吴沛智2026在管非银获配.{ext}', dpi=220)
print('ok')
