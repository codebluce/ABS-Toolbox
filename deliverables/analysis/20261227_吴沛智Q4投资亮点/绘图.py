# -*- coding: utf-8 -*-
"""吴沛智在管机构 Q3→Q4 获配结构（银行系含理财子 vs 非银系）。"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parent
data = json.loads((BASE / '结果.json').read_text(encoding='utf-8'))
rows = {x['类别']: x for x in data['summary']}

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

# 上行 Q4、下行 Q3
labels = ['2026Q4', '2026Q3']
y = [1, 0]
bank = [rows['银行系合计']['Q4获配(亿元)'], rows['银行系合计']['Q3获配(亿元)']]
nonbank = [rows['非银系']['Q4获配(亿元)'], rows['非银系']['Q3获配(亿元)']]
bank_pct = [rows['银行系合计']['Q4占比(%)'], rows['银行系合计']['Q3占比(%)']]
nonbank_pct = [rows['非银系']['Q4占比(%)'], rows['非银系']['Q3占比(%)']]
totals = [rows['合计']['Q4获配(亿元)'], rows['合计']['Q3获配(亿元)']]

fig, ax = plt.subplots(figsize=(6.8, 2.45), facecolor='white')
fig.subplots_adjust(left=0.115, right=0.985, top=0.72, bottom=0.28)

ax.barh(y, bank, height=0.46, color=BLUE, zorder=2)
ax.barh(y, nonbank, left=bank, height=0.46, color=RED, zorder=2)

for i in range(2):
    ax.text(bank[i] / 2, y[i], f'{bank[i]:.2f}亿 · {bank_pct[i]:.1f}%',
            ha='center', va='center', color='white', fontsize=8.4, weight='bold', zorder=3)
    ax.text(bank[i] + nonbank[i] / 2, y[i], f'{nonbank[i]:.2f}亿 · {nonbank_pct[i]:.1f}%',
            ha='center', va='center', color='white', fontsize=8.4, weight='bold', zorder=3)

delta = rows['合计']['增量(亿元)']
ax.text(totals[0] + 5, y[0], f'{totals[0]:.2f}亿（+{delta:.2f}亿）',
        ha='left', va='center', color='#35485B', fontsize=8.4, weight='bold', zorder=3)
ax.text(totals[1] + 5, y[1], f'{totals[1]:.2f}亿',
        ha='left', va='center', color='#5F6F80', fontsize=8.4, zorder=3)

ax.set_yticks(y)
ax.set_yticklabels(labels, fontsize=9.6, color='#23384C')
ax.set_xlim(0, 338)
ax.set_xticks([0, 100, 200, 300])
ax.tick_params(axis='x', labelsize=7.3, colors='#8491A0', length=2)
ax.tick_params(axis='y', length=0)
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.spines['bottom'].set_color('#CCD5DE')
ax.grid(axis='x', color='#E7ECF1', linewidth=0.7, zorder=0)
ax.set_axisbelow(True)

fig.legend(
    handles=[Patch(facecolor=BLUE, label='银行系（含理财子）'), Patch(facecolor=RED, label='非银系')],
    loc='upper right', bbox_to_anchor=(0.985, 0.86), ncol=2, frameon=False,
    handlelength=1.0, handleheight=0.75, columnspacing=1.4, fontsize=8.3,
)
fig.text(0.04, 0.925, '吴沛智在管机构获配结构：Q4 非银占比升至 64.5%',
         fontsize=11.8, weight='bold', color='#172D43')
fig.text(0.04, 0.105,
         '口径：全资产、全场所、全分层，按最终获配（认购份额）汇总；银行系=银行+理财子；Q4为10/1–12/25。',
         fontsize=6.4, color='#8A97A6')
fig.text(0.04, 0.025, '来源：2026年ABS发行台账-1225-定稿。',
         fontsize=6.4, color='#8A97A6')

for ext in ('png', 'svg'):
    fig.savefig(BASE / f'吴沛智Q4资方结构.{ext}', dpi=220)
print('ok')
