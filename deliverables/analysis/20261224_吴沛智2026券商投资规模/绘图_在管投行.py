# -*- coding: utf-8 -*-
"""吴沛智在管投行 2026 全年投资规模。"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
d = json.loads((BASE / '在管投行_结果.json').read_text(encoding='utf-8'))
rows = [r for r in d['汇总'] if r['在管投行'] != '合计'][::-1]
names = [r['在管投行'] for r in rows]
vals = [r['2026获配(亿元)'] for r in rows]

font_path = Path('/System/Library/Fonts/STHeiti Medium.ttc')
if not font_path.exists():
    font_path = Path('/Library/Fonts/Arial Unicode.ttf')
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({
    'font.family': font_manager.FontProperties(fname=str(font_path)).get_name(),
    'axes.unicode_minus': False, 'svg.fonttype': 'path', 'pdf.fonttype': 42,
})

fig, ax = plt.subplots(figsize=(8.2, 3.9), facecolor='white')
fig.subplots_adjust(left=0.16, right=0.95, top=0.76, bottom=0.19)
y = list(range(len(names)))
ax.barh(y, vals, height=0.56, color='#2F5D8C', zorder=2)
for i, v in enumerate(vals):
    txt = str(Decimal(str(v)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
    ax.text(v + 0.12, i, f'{txt} 亿元', va='center', ha='left', fontsize=10, color='#263448')
ax.set_yticks(y); ax.set_yticklabels(names, fontsize=10.5)
ax.set_xlim(0, 9.5)
ax.set_xlabel('2026 全年获配规模（亿元）', fontsize=9.5, color='#607081')
ax.spines[['top', 'right']].set_visible(False)
ax.spines[['left', 'bottom']].set_color('#C9D2DB')
ax.grid(axis='x', color='#E6EBF0', linewidth=0.8); ax.set_axisbelow(True)
ax.tick_params(axis='x', labelsize=8.5, colors='#7A8796')
ax.tick_params(axis='y', length=0)
fig.text(0.055, 0.92, '吴沛智在管投行 2026 全年获配 16.69 亿元', fontsize=14, weight='bold', color='#172D43')
fig.text(0.055, 0.845, '中信证券投行 7.68 亿占 46%，兴业证券 4.27 亿、国开证券 2.00 亿、华泰资管 1.46 亿、华福证券 1.29 亿。',
         fontsize=9.0, color='#607081')
fig.text(0.055, 0.03,
         '口径：2026 全年（截至 12 月 17 日），全资产、全场所、全分层，按最终获配汇总；来源：2026年ABS发行台账-1218-定稿。',
         fontsize=7.2, color='#8A97A6')
for ext in ('png', 'svg'):
    fig.savefig(BASE / f'吴沛智2026在管投行获配.{ext}', dpi=200)
print('ok')
