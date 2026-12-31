"""生成资产大盘全景分析图表（PNG + SVG）。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

OUT = Path(__file__).resolve().parent
DATA = json.loads((OUT / '结果.json').read_text(encoding='utf-8'))

for name in ['PingFang SC', 'Hiragino Sans GB', 'STHeiti', 'Arial Unicode MS']:
    if any(f.name == name for f in font_manager.fontManager.ttflist):
        plt.rcParams['font.sans-serif'] = [name]
        break
plt.rcParams['axes.unicode_minus'] = False

INK = '#152B43'
MUTED = '#6C7C8D'
GRID = '#E1E8EF'
BG = '#FFFFFF'
BLUE = '#2F5D8A'
TEAL = '#2A8C8C'
GREEN = '#1A8B6A'
RED = '#C74B4B'
ORANGE = '#D28A3A'
PURPLE = '#7567A5'
SLATE = '#8C9AA8'
LIGHT_BLUE = '#BFD4E8'


def save(fig, stem):
    fig.savefig(OUT / f'{stem}.png', dpi=170, bbox_inches='tight', facecolor=BG)
    fig.savefig(OUT / f'{stem}.svg', bbox_inches='tight', facecolor=BG)
    plt.close(fig)


def style_ax(ax, grid_axis='x'):
    ax.set_facecolor(BG)
    for side in ['top', 'right']:
        ax.spines[side].set_visible(False)
    for side in ['left', 'bottom']:
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9.5)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8, alpha=0.9)
    ax.set_axisbelow(True)


def footer(fig, text, y=0.015):
    fig.text(0.01, y, text, ha='left', va='bottom', fontsize=7.8, color=MUTED)


def chart_1():
    fig = plt.figure(figsize=(13.6, 5.4), facecolor=BG)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1], wspace=0.28,
                          left=0.08, right=0.985, top=0.80, bottom=0.19)
    # 左：资产存量
    ax = fig.add_subplot(gs[0, 0])
    u = DATA['underlying']['latest']
    total_all = DATA['total_asset_pool_2026_06']['total']
    items = [
        ('金条', u['assets']['金条']['total'], '消费金融'),
        ('白条', u['assets']['白条']['total'], '消费金融'),
        ('白条取现', u['assets']['白条取现']['total'], '消费金融'),
        ('企业主贷', 335.0, '企业金融'),
        ('金采', 129.0, '企业金融'),
        ('京保贝', 85.0, '企业金融'),
        ('京企贷', 23.0, '企业金融'),
        ('动产质押', 21.0, '企业金融'),
    ]
    items = list(reversed(items))
    labels = [x[0] for x in items]
    vals = [x[1] for x in items]
    colors = [BLUE if x[2] == '消费金融' else TEAL for x in items]
    bars = ax.barh(labels, vals, color=colors, height=0.68)
    for bar, val in zip(bars, vals):
        ax.text(val + max(vals) * 0.012, bar.get_y() + bar.get_height() / 2,
                f'{val:,.0f}（{val / total_all * 100:.1f}%）', va='center', fontsize=8.8, color=INK)
    ax.set_xlim(0, max(vals) * 1.26)
    ax.set_title('资产存量：金条占近六成，消费金融占全盘九成', loc='left', fontsize=12.4, color=INK, pad=12, fontweight='bold')
    ax.text(0, 1.015, '2026年6月末 · 底部资产余额（亿元）', transform=ax.transAxes, fontsize=8.6, color=MUTED)
    style_ax(ax)
    ax.set_xlabel('余额（亿元）', fontsize=8.8, color=MUTED)

    # 右：渠道结构
    ax2 = fig.add_subplot(gs[0, 1])
    channels = DATA['underlying']['latest']['channel_shares']
    order = ['助贷/联合贷', '信托', '赊销', '小贷', '京东消金']
    cmap = {'助贷/联合贷': BLUE, '信托': TEAL, '赊销': ORANGE, '小贷': SLATE, '京东消金': PURPLE}
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 6.2)
    left = 0
    for ch in order:
        v = channels[ch]
        ax2.barh([5.35], [v], left=left, color=cmap[ch], height=0.62, edgecolor='white', linewidth=1)
        if v >= 6:
            ax2.text(left + v / 2, 5.35, f'{v:.1f}%', ha='center', va='center', color='white', fontsize=10, fontweight='bold')
        left += v
    # legend rows below the bar (axes data coordinates)
    for idx, ch in enumerate(order):
        y = 4.15 - idx * 0.78
        v = channels[ch]
        amt = DATA['underlying']['latest']['channels'][ch]
        ax2.add_patch(plt.Rectangle((0, y - 0.20), 3.2, 0.40, color=cmap[ch]))
        ax2.text(4.6, y, ch, va='center', fontsize=9.8, color=INK)
        ax2.text(99, y, f'{amt:,.0f}亿元 · {v:.1f}%', va='center', ha='right', fontsize=9.6, color=INK)
    ax2.axis('off')
    ax2.set_title('资金渠道：助贷+信托合计78.9%', loc='left', fontsize=12.4, color=INK, pad=12, fontweight='bold')
    ax2.text(0, 1.015, '2026年6月末 · 全盘5,685亿元资金结构', transform=ax2.transAxes, fontsize=8.6, color=MUTED)

    fig.suptitle('京东资产大盘全景：6,278亿元存量，金条为压舱石，助贷与信托主导资金供给',
                 x=0.01, y=1.02, ha='left', fontsize=14.2, color=INK, fontweight='bold')
    footer(fig, '口径：2026-06-30；消费金融余额来自资产余额快照，企业金融余额来自交银理财《京东各类资产基本情况-20260630》；混发不摊分。来源：ABS综合看板、交银理财资产表。')
    save(fig, '图1_资产大盘与资金渠道')


def chart_2():
    fig, ax = plt.subplots(figsize=(11.8, 4.9), facecolor=BG)
    fig.subplots_adjust(left=0.08, right=0.985, top=0.78, bottom=0.22)
    selected = DATA['underlying']['selected']
    periods = ['2023-12', '2024-12', '2025-06', '2025-12', '2026-06']
    labels = ['2023年末', '2024年末', '2025年6月', '2025年末', '2026年6月']
    order = ['赊销', '信托', '助贷/联合贷', '小贷', '京东消金']
    cmap = {'赊销': ORANGE, '信托': TEAL, '助贷/联合贷': BLUE, '小贷': SLATE, '京东消金': PURPLE}
    bottoms = [0.0] * len(periods)
    for ch in order:
        vals = [selected[p]['channel_shares'][ch] for p in periods]
        bars = ax.bar(labels, vals, bottom=bottoms, color=cmap[ch], width=0.56, label=ch, edgecolor='white', linewidth=1.2)
        for i, (bar, v) in enumerate(zip(bars, vals)):
            if v >= 8:
                ax.text(bar.get_x() + bar.get_width() / 2, bottoms[i] + v / 2, f'{v:.1f}%',
                        ha='center', va='center', color='white', fontsize=9.2, fontweight='bold')
        bottoms = [b + v for b, v in zip(bottoms, vals)]
    totals = [selected[p]['total'] for p in periods]
    for i, total in enumerate(totals):
        ax.text(i, 102.5, f'{total:,.0f}亿元', ha='center', va='bottom', fontsize=9.2, color=INK)
    ax.set_ylim(0, 113)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(['0%', '25%', '50%', '75%', '100%'])
    ax.set_title('资金渠道演变：信托+助贷由72.5%升至78.9%，赊销占比由20.9%降至13.1%',
                 loc='left', fontsize=12.6, color=INK, pad=16, fontweight='bold')
    style_ax(ax, 'y')
    ax.legend(ncol=5, frameon=False, loc='upper center', bbox_to_anchor=(0.5, -0.09), fontsize=9, labelcolor=INK)
    footer(fig, '口径：2023-12至2026-06底层资产余额，单位亿元；京东消金自2025年下半年开始列示。来源：ABS综合看板-消金资产余额。')
    save(fig, '图2_资金渠道结构演变')


def chart_3():
    fig = plt.figure(figsize=(13.6, 5.5), facecolor=BG)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.08, 1], wspace=0.30,
                          left=0.11, right=0.975, top=0.79, bottom=0.20)
    # 左：2026 vs 2025同期发行变化
    ax = fig.add_subplot(gs[0, 0])
    yoy = DATA['issuance']['yoy_same_period']['by_group']
    labels_map = {'混发': '混发', '企业主贷': '企业主贷', '融资租赁': '融资租赁', '京保贝保理': '京保贝（保理）',
                  '金采': '金采', '白条': '白条', '金条': '金条', '白条取现': '白条取现', '动产质押': '动产质押',
                  '京企贷': '京企贷', '外部保理': '外部保理'}
    items = [(labels_map[g], v['delta']) for g, v in yoy.items() if abs(v['delta']) >= 3]
    items.sort(key=lambda x: x[1])
    names = [x[0] for x in items]
    vals = [x[1] for x in items]
    colors = [RED if v < 0 else GREEN for v in vals]
    bars = ax.barh(names, vals, color=colors, height=0.62)
    for bar, v in zip(bars, vals):
        x = v + (12 if v >= 0 else -12)
        ha = 'left' if v >= 0 else 'right'
        ax.text(x, bar.get_y() + bar.get_height() / 2, f'{v:+.0f}', ha=ha, va='center', fontsize=8.8, color=INK)
    ax.axvline(0, color='#6C7C8D', linewidth=0.8)
    ax.set_xlim(min(vals) * 1.28, max(vals) * 1.26)
    ax.set_title('2026发行：总量-28.3%，金条/白取收缩，混发与企业主贷承接', loc='left', fontsize=11.8, color=INK, pad=12, fontweight='bold')
    ax.text(0, 1.015, '2026年截至12/25 对比 2025年同期 · 规模变化（亿元）', transform=ax.transAxes, fontsize=8.5, color=MUTED)
    style_ax(ax)
    ax.set_xlabel('发行规模变化（亿元）', fontsize=8.7, color=MUTED)

    # 右：ABS余额与证券化率
    ax2 = fig.add_subplot(gs[0, 1])
    periods = ['2023-12', '2024-06', '2024-12', '2025-06', '2025-12', '2026-06']
    plabels = ['23/12', '24/06', '24/12', '25/06', '25/12', '26/06']
    abs_map = {p['date'][:7]: p['total'] for p in DATA['abs_balance']['periods']}
    abs_vals = [abs_map[p] for p in periods]
    # underlying matching from snapshot periods
    u = DATA['underlying']
    under_map = {p: u['selected'][p]['total'] for p in ['2023-12', '2024-12', '2025-06', '2025-12', '2026-06']}
    # 2024-06 underlying from raw compute is not in selected; use values from records
    under_map['2024-06'] = 3623.0
    rates = [abs_vals[i] / under_map[p] * 100 for i, p in enumerate(periods)]
    bars = ax2.bar(plabels, abs_vals, color=LIGHT_BLUE, width=0.58, label='ABS存量余额（亿元）')
    for bar, v in zip(bars, abs_vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, 125, f'{v:,.0f}', ha='center', va='center', fontsize=8.3, color='#27415B')
    ax2.set_ylim(0, 3300)
    ax2.set_ylabel('ABS存量余额（亿元）', fontsize=8.8, color=MUTED)
    style_ax(ax2, 'y')
    ax2b = ax2.twinx()
    ax2b.plot(plabels, rates, color=BLUE, marker='o', markersize=4.5, linewidth=2, label='存量/底层余额')
    for i, r in enumerate(rates):
        ax2b.text(i, r + 1.2, f'{r:.1f}%', ha='center', fontsize=8.4, color=BLUE)
    ax2b.set_ylim(25, 58)
    ax2b.set_ylabel('证券化率（%）', fontsize=8.8, color=BLUE)
    ax2b.tick_params(colors=BLUE, labelsize=9)
    ax2b.spines['top'].set_visible(False)
    ax2b.spines['right'].set_color(GRID)
    ax2.set_title('ABS存量较峰值回落，证券化率由48.5%降至39.4%', loc='left', fontsize=11.8, color=INK, pad=12, fontweight='bold')
    ax2.text(0, 1.015, '消金ABS存量余额与底层资产覆盖率', transform=ax2.transAxes, fontsize=8.5, color=MUTED)
    footer(fig, '口径：2026年发行截至12/25；ABS存量余额来自消金ABS余额快照，证券化率=ABS存量/同期末底层资产余额（近似口径，混发不摊分）；2024-06底层余额取自同表。来源：发行台账、ABS综合看板。')
    save(fig, '图3_发行变化与证券化率')


def chart_4():
    fig = plt.figure(figsize=(13.2, 4.9), facecolor=BG)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.2, 1], wspace=0.24,
                          left=0.07, right=0.98, top=0.79, bottom=0.21)
    ax = fig.add_subplot(gs[0, 0])
    v25 = DATA['issuance']['2025_same']['by_venue']
    v26 = DATA['issuance']['2026']['by_venue']
    order = [('上交所', BLUE), ('深交所', PURPLE), ('银行间', TEAL), ('中保登及非标', ORANGE)]
    def buckets(v):
        std = v.get('上交所', {}).get('scale', 0) + v.get('深交所', {}).get('scale', 0) + v.get('银行间', {}).get('scale', 0)
        total = sum(x['scale'] for x in v.values())
        nonstd = total - std
        return {'上交所': v.get('上交所', {}).get('scale', 0) / total * 100,
                '深交所': v.get('深交所', {}).get('scale', 0) / total * 100,
                '银行间': v.get('银行间', {}).get('scale', 0) / total * 100,
                '中保登及非标': nonstd / total * 100}
    b25, b26 = buckets(v25), buckets(v26)
    ys = [0.68, 0.28]
    for y, b, label in [(ys[0], b25, '2025同期'), (ys[1], b26, '2026')]:
        left = 0
        for name, color in order:
            val = b[name]
            ax.barh([y], [val], left=left, color=color, height=0.28, edgecolor='white', linewidth=1.1)
            if val >= 7:
                ax.text(left + val / 2, y, f'{val:.1f}%', ha='center', va='center', color='white', fontsize=9.3, fontweight='bold')
            left += val
    ax.set_yticks(ys)
    ax.set_yticklabels(['2025同期', '2026'])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 0.98)
    ax.set_title('发行场所：上交所占比由33.1%升至48.5%，深交所降至7.0%', loc='left', fontsize=12, color=INK, pad=14, fontweight='bold')
    style_ax(ax, 'x')
    # legend
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, c in order]
    ax.legend(handles, [n for n, _ in order], ncol=4, frameon=False, loc='upper center', bbox_to_anchor=(0.45, -0.10), fontsize=8.8)

    ax2 = fig.add_subplot(gs[0, 1])
    labels = ['标准三场所', '中保登及非标']
    s25, n25 = DATA['issuance']['pricing']['2025_same']['standard']['weighted_avg'], DATA['issuance']['pricing']['2025_same']['nonstandard']['weighted_avg']
    s26, n26 = DATA['issuance']['pricing']['2026']['standard']['weighted_avg'], DATA['issuance']['pricing']['2026']['nonstandard']['weighted_avg']
    x = [0, 1]
    w = 0.32
    b1 = ax2.bar([i - w / 2 for i in x], [s25, n25], w, color=LIGHT_BLUE, label='2025同期')
    b2 = ax2.bar([i + w / 2 for i in x], [s26, n26], w, color=BLUE, label='2026')
    for bars in [b1, b2]:
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.05, f'{h:.2f}%', ha='center', va='bottom', fontsize=8.6, color=INK)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_ylim(0, 3.15)
    ax2.set_ylabel('规模加权ALL-IN成本（%）', fontsize=8.8, color=MUTED)
    ax2.set_title('标准成本2.09%，较非标低58bp', loc='left', fontsize=12, color=INK, pad=14, fontweight='bold')
    ax2.legend(frameon=False, fontsize=8.8, loc='upper left')
    style_ax(ax2, 'y')
    footer(fig, '口径：2025年同期=截至12/25，2026年=截至12/25；标准三场所=上交所+深交所+银行间；ALL-IN成本按项目规模加权，2026年标准三场所成本覆盖97.2%。来源：2025/2026发行台账。')
    save(fig, '图4_发行场所与标准非标')


def chart_5():
    fig = plt.figure(figsize=(13.4, 5.1), facecolor=BG)
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.08], wspace=0.24,
                          left=0.065, right=0.985, top=0.79, bottom=0.22)
    # 动态池
    ax = fig.add_subplot(gs[0, 0])
    latest = DATA['risk']['dynamic']['latest']['assets']
    prev = DATA['risk']['dynamic']['2025-12']['assets']
    assets = ['白条', '金条', '白取', '现金贷']
    overdue = [latest[a]['overdue'] * 100 for a in assets]
    bad = [latest[a]['bad'] * 100 for a in assets]
    x = range(len(assets))
    w = 0.34
    b1 = ax.bar([i - w / 2 for i in x], overdue, w, color=BLUE, label='逾期率')
    b2 = ax.bar([i + w / 2 for i in x], bad, w, color=LIGHT_BLUE, label='不良率')
    for a, i in zip(assets, x):
        d_over = (latest[a]['overdue'] - prev[a]['overdue']) * 100
        ax.text(i, overdue[i] + 0.06, f'{overdue[i]:.2f}%', ha='center', va='bottom', fontsize=8.6, color=INK)
        ax.text(i + 0.03, bad[i] + 0.06, f'{bad[i]:.2f}%', ha='left', va='bottom', fontsize=7.8, color=MUTED)
        ax.text(i, -0.38, f'较25年末 {d_over:+.2f}pp', ha='center', va='top', fontsize=7.8,
                color=RED if d_over > 0 else GREEN)
    ax.set_xticks(list(x))
    ax.set_xticklabels(assets)
    ax.set_ylim(0, 2.65)
    ax.set_ylabel('比率（%）', fontsize=8.8, color=MUTED)
    ax.set_title('动态池：整体改善，白取逾期率逆势升至1.97%', loc='left', fontsize=12, color=INK, pad=14, fontweight='bold')
    ax.legend(frameon=False, fontsize=8.8, loc='upper left', ncol=2)
    style_ax(ax, 'y')

    # 静态池
    ax2 = fig.add_subplot(gs[0, 1])
    sl = DATA['risk']['static']['by_date']['2025-12-31']
    s56 = DATA['risk']['static']['by_date']['2025-06-30']
    static_names = ['赊销白条', '信托白条', '金条', '现金贷整体', '白条取现(25/06)']
    records = {r['name']: r for r in sl}
    records['白条取现(25/06)'] = next(r for r in s56 if r['name'] == '取现')
    over = [records[n]['overdue'] * 100 for n in static_names]
    bad2 = [records[n]['bad'] * 100 for n in static_names]
    annual = [records[n]['annualBad'] * 100 for n in static_names]
    x2 = range(len(static_names))
    b1 = ax2.bar([i - w / 2 for i in x2], over, w, color=TEAL, label='逾期率')
    b2 = ax2.bar([i + w / 2 for i in x2], bad2, w, color=LIGHT_BLUE, label='不良率')
    for i, a in enumerate(annual):
        ax2.text(i, max(over[i], bad2[i]) + 0.12, f'年化不良\n{a:.2f}%', ha='center', va='bottom', fontsize=7.6, color=INK)
    ax2.set_xticks(list(x2))
    ax2.set_xticklabels(static_names, fontsize=8.4)
    ax2.set_ylim(0, 9.3)
    ax2.set_ylabel('比率（%）', fontsize=8.8, color=MUTED)
    ax2.set_title('静态池：金条/现金贷累计指标高于白条，白取历史披露最高', loc='left', fontsize=11.6, color=INK, pad=14, fontweight='bold')
    ax2.legend(frameon=False, fontsize=8.6, loc='upper left', ncol=2)
    style_ax(ax2, 'y')
    footer(fig, '口径：动态池为2026-06时点、核销后余额口径（现金贷=金条+白取）；静态池主口径为2025-12，白条取现2025-12未披露、采用2025-06；各时点账龄规则不同，曲线仅作同期对照。来源：ABS综合看板-风险表现。')
    save(fig, '图5_最新风险表现')


if __name__ == '__main__':
    chart_1()
    chart_2()
    chart_3()
    chart_4()
    chart_5()
    print('已生成 5 张图表（PNG/SVG）')
