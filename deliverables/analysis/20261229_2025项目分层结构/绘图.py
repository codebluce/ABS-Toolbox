# -*- coding: utf-8 -*-
"""2025 年交易所+银行间项目：主要分层结构发行规模。"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
data = json.loads((BASE / '结果.json').read_text(encoding='utf-8'))
rows = data['std_structures']

font_path = Path('/System/Library/Fonts/STHeiti Medium.ttc')
if not font_path.exists():
    font_path = Path('/Library/Fonts/Arial Unicode.ttf')
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    'font.family': font_manager.FontProperties(fname=str(font_path)).get_name(),
    'axes.unicode_minus': False,
    'svg.fonttype': 'path',
})

top_n = 7
top = rows[:top_n]
rest_scale = sum(Decimal(str(x['发行规模(亿元)'])) for x in rows[top_n:])
rest_n = sum(x['期数'] for x in rows[top_n:])
total = Decimal(str(data['std_issuance_scale(亿元)']))
items = [(x['分层结构'], x['发行规模(亿元)'], x['期数']) for x in top]
items.append(('其他结构', float(rest_scale), rest_n))

labels = [x[0] for x in items]
vals = [x[1] for x in items]
counts = [x[2] for x in items]
y = list(range(len(items)))[::-1]
colors = ['#2F5D8C'] + ['#8FA9C4'] * (len(items) - 1)

fig, ax = plt.subplots(figsize=(6.9, 2.95), facecolor='white')
fig.subplots_adjust(left=0.135, right=0.985, top=0.76, bottom=0.25)

ax.barh(y, vals, height=0.56, color=colors, zorder=2)
for yy, v, n in zip(y, vals, counts):
    shown = Decimal(str(v)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    ax.text(v + 9, yy, f'{shown:.2f}亿 · {n}期', ha='left', va='center',
            color='#35485B', fontsize=7.9, weight='bold' if yy == len(items) - 1 else 'normal', zorder=3)

ax.set_yticks(y)
ax.set_yticklabels(labels, fontsize=8.9, color='#23384C')
ax.set_xlim(0, 700)
ax.set_xticks([0, 200, 400, 600])
ax.tick_params(axis='x', labelsize=7.1, colors='#8491A0', length=2)
ax.tick_params(axis='y', length=0)
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.spines['bottom'].set_color('#CCD5DE')
ax.grid(axis='x', color='#E7ECF1', linewidth=0.7, zorder=0)
ax.set_axisbelow(True)

top_row = rows[0]
fig.text(0.035, 0.925,
         f"2025年交易所+银行间项目：{top_row['分层结构']}占{top_row['占比(%)']:.1f}%、{top_row['发行规模(亿元)']:.2f}亿元",
         fontsize=10.1, weight='bold', color='#172D43')
fig.text(0.035, 0.095,
         '口径：仅上交所、深交所、银行间，剔除中保登及平层非标；按项目发行规模去重，229期共2141.00亿元。',
         fontsize=5.8, color='#8A97A6')
fig.text(0.035, 0.025,
         f'注：其他结构含{len(rows)-top_n}种、{rest_n}期{rest_scale:.2f}亿元。来源：2025年ABS发行台账（全年）。',
         fontsize=5.5, color='#8A97A6')

for ext in ('png', 'svg'):
    fig.savefig(BASE / f'2025项目分层结构.{ext}', dpi=220)
print('ok')
