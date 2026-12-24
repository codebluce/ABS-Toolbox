# -*- coding: utf-8 -*-
"""2026 全年各负责人在管机构投资规模及季度占比走势。"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
res = json.loads((BASE / '结果.json').read_text(encoding='utf-8'))
rows = [r for r in res['汇总'] if r['机构负责人'] != '合计']
qrows = res['分季度']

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
COLORS = {'吴沛智': '#2F5D8C', '高雅': '#B4642E', '姜守园': '#2E7D6B', '李亦非': '#7A5C99'}

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.7), facecolor='white',
                               gridspec_kw={'width_ratios': [1.15, 1]})
fig.subplots_adjust(left=0.075, right=0.975, top=0.75, bottom=0.17, wspace=0.22)

# 左：2026 全年各负责人获配
names = [r['机构负责人'] for r in rows][::-1]
vals = [r['2026获配(亿元)'] for r in rows][::-1]
shares = [r['占全市场'] for r in rows][::-1]
colors = [BLUE if n == '吴沛智' else GRAY for n in names]
y = list(range(len(names)))
ax1.barh(y, vals, height=0.58, color=colors, zorder=2)
for i, (v, s) in enumerate(zip(vals, shares)):
    ax1.text(v + 12, i, f'{v:,.2f}（{s:.2f}%）', va='center', ha='left', fontsize=9.2,
             color=BLUE if names[i] == '吴沛智' else '#3A4A5C',
             weight='bold' if names[i] == '吴沛智' else 'normal')
ax1.set_yticks(y); ax1.set_yticklabels(names, fontsize=10.5)
ax1.set_xlim(0, 880)
ax1.set_xlabel('2026 全年获配规模（亿元）', fontsize=9.5, color='#607081')
ax1.set_title('2026 全年各负责人获配规模及占比', fontsize=11.5, color='#3A4A5C', pad=10, loc='left')
ax1.spines[['top', 'right']].set_visible(False)
ax1.spines[['left', 'bottom']].set_color('#C9D2DB')
ax1.grid(axis='x', color='#E6EBF0', linewidth=0.8); ax1.set_axisbelow(True)
ax1.tick_params(axis='x', labelsize=8.5, colors='#7A8796')
ax1.tick_params(axis='y', length=0)

# 右：各季度占比走势
qs = [r['季度'] for r in qrows]
x = list(range(len(qs)))
for owner in ['吴沛智', '高雅', '姜守园', '李亦非']:
    key = f'{owner}占比(%)'
    ys = [r.get(key, 0) for r in qrows]
    ax2.plot(x, ys, marker='o', markersize=4, linewidth=2.2, color=COLORS[owner], label=owner, zorder=3)
    if owner == '吴沛智':
        for xi, yi in zip(x, ys):
            ax2.text(xi, yi + 1.8, f'{yi:.1f}%', ha='center', fontsize=8.5, color=COLORS[owner], weight='bold')
ax2.set_xticks(x); ax2.set_xticklabels(qs, fontsize=10.5)
ax2.set_ylim(0, 55)
ax2.set_ylabel('占当季全市场获配比例', fontsize=9.5, color='#607081')
ax2.yaxis.set_major_formatter(lambda v, _: f'{v:.0f}%')
ax2.set_title('各季度占比走势', fontsize=11.5, color='#3A4A5C', pad=10, loc='left')
ax2.spines[['top', 'right']].set_visible(False)
ax2.spines[['left', 'bottom']].set_color('#C9D2DB')
ax2.grid(axis='y', color='#E6EBF0', linewidth=0.8); ax2.set_axisbelow(True)
ax2.tick_params(axis='y', labelsize=8.5, colors='#7A8796')
ax2.tick_params(axis='x', length=0, pad=6)
ax2.legend(loc='upper left', frameon=False, fontsize=9.5, ncol=2)

fig.text(0.075, 0.935, '2026 全年各负责人在管机构获配：吴沛智 673.75 亿元居首，占 34.58%',
         fontsize=15.0, weight='bold', color='#172D43')
fig.text(0.075, 0.862, '高雅 500.67 亿元（25.70%）、姜守园 414.57 亿元（21.28%）、李亦非 328.87 亿元（16.88%）、未映射 29.30 亿元（1.50%）、韩易阳 0.94 亿元（0.05%）。',
         fontsize=9.0, color='#607081')
fig.text(0.075, 0.025,
         '口径：2026 全年（截至 12 月 17 日），全资产、全场所、全分层，按最终获配（认购份额）汇总；管理名单为 JoySpace「【最新】26机构分配表」。来源：2026年ABS发行台账-1218-定稿。',
         fontsize=7.2, color='#8A97A6')

for ext in ('png', 'svg'):
    fig.savefig(BASE / f'2026各负责人投资规模对比.{ext}', dpi=200)
print('ok')
