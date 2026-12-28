# -*- coding: utf-8 -*-
"""建设银行、建信理财、建信信托 2026 vs 2025 同期获配规模。"""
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
names = ['建设银行', '建信理财', '建信信托']
y = [2, 1, 0]


def fmt(v, nd=2):
    return Decimal(str(v)).quantize(Decimal('0.01') if nd == 2 else Decimal('0.1'), rounding=ROUND_HALF_UP)


fig, ax = plt.subplots(figsize=(6.9, 2.65), facecolor='white')
fig.subplots_adjust(left=0.135, right=0.985, top=0.74, bottom=0.27)

for i, name in enumerate(names):
    yy = y[i]
    v25 = summary[name]['2025同期获配(亿元)']
    v26 = summary[name]['2026年获配(亿元)']
    d = summary[name]['同比增量(亿元)']
    ax.barh(yy + 0.17, v25, height=0.29, color=LIGHT, zorder=2)
    ax.barh(yy - 0.17, v26, height=0.29, color=BLUE, zorder=2)
    ax.text(v25 + 0.6, yy + 0.17, f'{fmt(v25):.2f}', ha='left', va='center',
            fontsize=7.9, color='#5D6F80', zorder=3)
    ax.text(v26 + 0.6, yy - 0.17, f'{fmt(v26):.2f}（+{fmt(d):.2f}亿）', ha='left', va='center',
            fontsize=7.9, color='#294866', weight='bold', zorder=3)

ax.set_yticks(y)
ax.set_yticklabels(names, fontsize=9.5, color='#23384C')
ax.set_xlim(0, 64)
ax.set_xticks([0, 20, 40, 60])
ax.tick_params(axis='x', labelsize=7.2, colors='#8491A0', length=2)
ax.tick_params(axis='y', length=0)
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.spines['bottom'].set_color('#CCD5DE')
ax.grid(axis='x', color='#E7ECF1', linewidth=0.7, zorder=0)
ax.set_axisbelow(True)

total_delta = summary['合计']['同比增量(亿元)']
fig.text(0.035, 0.925,
         f'建设银行、建信理财、建信信托 2026 年较 2025 年同期合计增配 {total_delta:.2f} 亿元',
         fontsize=10.6, weight='bold', color='#172D43')
fig.legend(
    handles=[Patch(facecolor=LIGHT, label='2025同期（1/1–12/25）'), Patch(facecolor=BLUE, label='2026年（截至12/25）')],
    loc='upper right', bbox_to_anchor=(0.985, 0.845), ncol=2, frameon=False,
    handlelength=1.0, handleheight=0.75, columnspacing=1.2, fontsize=7.7,
)
fig.text(0.035, 0.105,
         '口径：仅上交所、深交所、银行间，全资产、全分层，按最终获配汇总；三家 2025-12-25 后无新增，2025同期与全年一致。',
         fontsize=5.9, color='#8A97A6')
fig.text(0.035, 0.03, '来源：2025年ABS发行台账、2026年ABS发行台账-1225-定稿。',
         fontsize=6.0, color='#8A97A6')

for ext in ('png', 'svg'):
    fig.savefig(BASE / f'建设银行建信理财建信信托2026同比.{ext}', dpi=220)
print('ok')
