# -*- coding: utf-8 -*-
"""平安银行、平安资产、平安理财、平安养老 2026 vs 2025 同期获配规模。"""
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
names = ['平安银行', '平安资产', '平安理财', '平安养老']
y = [3, 2, 1, 0]


def fmt(v):
    return Decimal(str(v)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


fig, ax = plt.subplots(figsize=(6.9, 2.85), facecolor='white')
fig.subplots_adjust(left=0.13, right=0.985, top=0.75, bottom=0.25)

for i, name in enumerate(names):
    yy = y[i]
    v25 = summary[name]['2025同期获配(亿元)']
    v26 = summary[name]['2026年获配(亿元)']
    d = summary[name]['同比增量(亿元)']
    new = summary[name].get('增幅说明') == '新增'
    ax.barh(yy + 0.17, v25, height=0.29, color=LIGHT, zorder=2)
    ax.barh(yy - 0.17, v26, height=0.29, color=BLUE, zorder=2)
    ax.text(v25 + 0.7, yy + 0.17, f'{fmt(v25):.2f}', ha='left', va='center',
            fontsize=7.9, color='#5D6F80', zorder=3)
    dlabel = '（新增）' if new else f'（{d:+.2f}亿）'
    ax.text(v26 + 0.7, yy - 0.17, f'{fmt(v26):.2f}{dlabel}', ha='left', va='center',
            fontsize=7.8, color='#294866', weight='bold', zorder=3)

ax.set_yticks(y)
ax.set_yticklabels(names, fontsize=9.3, color='#23384C')
ax.set_xlim(0, 96)
ax.set_xticks([0, 20, 40, 60, 80])
ax.tick_params(axis='x', labelsize=7.2, colors='#8491A0', length=2)
ax.tick_params(axis='y', length=0)
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.spines['bottom'].set_color('#CCD5DE')
ax.grid(axis='x', color='#E7ECF1', linewidth=0.7, zorder=0)
ax.set_axisbelow(True)

total26 = summary['合计']['2026年获配(亿元)']
total_delta = summary['合计']['同比增量(亿元)']
fig.text(0.035, 0.925,
         f'平安系四机构 2026 年同期合计获配 {total26:.2f} 亿元，同比增 {total_delta:.2f} 亿元',
         fontsize=10.4, weight='bold', color='#172D43')
fig.legend(
    handles=[Patch(facecolor=LIGHT, label='2025同期（1/1–12/25）'), Patch(facecolor=BLUE, label='2026年（截至12/25）')],
    loc='upper right', bbox_to_anchor=(0.985, 0.845), ncol=2, frameon=False,
    handlelength=1.0, handleheight=0.75, columnspacing=1.2, fontsize=7.5,
)
fig.text(0.035, 0.10,
         '口径：仅上交所、深交所、银行间，全资产、全分层，按最终获配汇总；平安理财2025另有12.50亿元平层非标及12/25后2.32亿元，未计入主口径。',
         fontsize=5.5, color='#8A97A6')
fig.text(0.035, 0.025, '来源：2025年ABS发行台账、2026年ABS发行台账-1225-定稿。',
         fontsize=6.0, color='#8A97A6')

for ext in ('png', 'svg'):
    fig.savefig(BASE / f'平安系四机构2026同比.{ext}', dpi=220)
print('ok')
