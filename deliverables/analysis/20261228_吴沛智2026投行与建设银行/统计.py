# -*- coding: utf-8 -*-
"""吴沛智在管机构 2026 全年：在管投行五家与建设银行获配规模。

主口径（沿用用户 2026-12-24 明确口径）：
- 在管投行五家 = 中信证券投行、兴业证券、华泰资管、华福证券、国开证券。
- 建设银行 = 建设银行在台账中的最终获配记录。

补充口径：
- 吴沛智名下所有带“投行”字样的机构条线（含中信建投投行、光大投行、国联民生投行）。

通用口径：
- 台账：2026年ABS发行台账-1225-定稿（2026-01-08 ~ 2026-12-25）。
- 全资产、全场所、全分层；按“认购份额”（最终获配，亿元）汇总。
- 机构名称经 normalize_investor_name 标准化；同一机构多条线按五家主体归并。
"""
import csv
import importlib.util
import json
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import openpyxl

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from abs_common import normalize_investor_name  # noqa: E402

LEDGER = ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1225-定稿.xlsx'
OWNER_SCRIPT = ROOT / 'deliverables/analysis/20261224_吴沛智Q4投资规模_最新名单/统计.py'
_spec = importlib.util.spec_from_file_location('owner_stats', OWNER_SCRIPT)
_ms = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ms)
owner_of = _ms.owner_of

# 用户 2026-12-24 明确的在管投行五家
IB_RULES = [
    ('中信证券投行', lambda n: n == '中信证券（投行）'),
    ('兴业证券', lambda n: n.startswith('兴业证券')),
    ('华泰资管', lambda n: n.startswith('华泰资管')),
    ('华福证券', lambda n: n.startswith('华福证券')),
    ('国开证券', lambda n: n.startswith('国开证券')),
]


def num(v):
    return float(Decimal(v).quantize(Decimal('0.001'), rounding=ROUND_HALF_UP))


def pct(a, b):
    if not b:
        return None
    return float((Decimal(a) / Decimal(b) * Decimal(100)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = next(it)

    market = Decimal(0)
    wu_total = Decimal(0)
    ib_amt = defaultdict(Decimal)
    ib_rows = defaultdict(int)
    ib_proj = defaultdict(set)
    ib_q = defaultdict(lambda: defaultdict(Decimal))
    all_ib_proj = set()

    ccb_amt = Decimal(0)
    ccb_rows = 0
    ccb_proj = set()
    ccb_q = defaultdict(Decimal)

    all_ib_amt = defaultdict(Decimal)
    all_ib_rows = defaultdict(int)
    all_ib_q = defaultdict(lambda: defaultdict(Decimal))

    for v in it:
        r = dict(zip(h, v))
        d = r.get('簿记时间')
        a = r.get('认购份额')
        if not isinstance(d, datetime) or d.year != 2026:
            continue
        if not isinstance(a, (int, float)) or isinstance(a, bool):
            continue

        n = normalize_investor_name(str(r.get('认购机构') or '').strip())
        amt = Decimal(str(a))
        q = (d.month - 1) // 3 + 1
        pkey = (str(r.get('项目名称') or '').strip(), d.strftime('%Y-%m-%d'))
        owner, _ = owner_of(n)
        market += amt
        if owner == '吴沛智':
            wu_total += amt

        for label, rule in IB_RULES:
            if rule(n):
                ib_amt[label] += amt
                ib_rows[label] += 1
                ib_proj[label].add(pkey)
                ib_q[label][q] += amt
                all_ib_proj.add(pkey)
                break

        if n == '建设银行':
            ccb_amt += amt
            ccb_rows += 1
            ccb_proj.add(pkey)
            ccb_q[q] += amt

        if owner == '吴沛智' and '投行' in n:
            all_ib_amt[n] += amt
            all_ib_rows[n] += 1
            all_ib_q[n][q] += amt

    ib_total = sum(ib_amt.values(), Decimal(0))
    all_ib_total = sum(all_ib_amt.values(), Decimal(0))

    # 分机构汇总
    ib_summary = []
    for label, _ in IB_RULES:
        ib_summary.append({
            '机构': label,
            '2026获配(亿元)': num(ib_amt[label]),
            '占五家合计(%)': pct(ib_amt[label], ib_total),
            '获配笔数': ib_rows[label],
            '项目数': len(ib_proj[label]),
            'Q4获配(亿元)': num(ib_q[label][4]),
            'Q4占全年(%)': pct(ib_q[label][4], ib_amt[label]),
        })
    ib_summary.sort(key=lambda x: -x['2026获配(亿元)'])
    ib_summary.append({
        '机构': '合计',
        '2026获配(亿元)': num(ib_total),
        '占五家合计(%)': 100.0,
        '获配笔数': sum(ib_rows.values()),
        '项目数': len(all_ib_proj),
        'Q4获配(亿元)': num(sum(ib_q[label][4] for label, _ in IB_RULES)),
        'Q4占全年(%)': pct(sum(ib_q[label][4] for label, _ in IB_RULES), ib_total),
    })

    # 分季度对比
    q_rows = []
    for q in (1, 2, 3, 4):
        ib_q_amt = sum(ib_q[label][q] for label, _ in IB_RULES)
        q_rows.append({
            '季度': f'2026Q{q}',
            '在管投行五家(亿元)': num(ib_q_amt),
            '建设银行(亿元)': num(ccb_q[q]),
            '投行占全年(%)': pct(ib_q_amt, ib_total),
            '建行占全年(%)': pct(ccb_q[q], ccb_amt),
        })

    # 补充：所有带投行字样的条线
    all_ib_rows_out = []
    for n, v in sorted(all_ib_amt.items(), key=lambda kv: -kv[1]):
        all_ib_rows_out.append({
            '机构条线': n,
            '2026获配(亿元)': num(v),
            '占投行条线合计(%)': pct(v, all_ib_total),
            '笔数': all_ib_rows[n],
        })

    ib_q4 = sum(ib_q[label][4] for label, _ in IB_RULES)
    ib_q3 = sum(ib_q[label][3] for label, _ in IB_RULES)

    result = {
        'source': str(LEDGER.relative_to(ROOT)),
        'period': '2026-01-08~2026-12-25',
        'market_total(亿元)': num(market),
        'wu_total(亿元)': num(wu_total),
        'in_managed_ib_five': {
            'definition': [label for label, _ in IB_RULES],
            'total(亿元)': num(ib_total),
            'records': sum(ib_rows.values()),
            'unique_projects': len(all_ib_proj),
            'share_market(%)': pct(ib_total, market),
            'share_wu(%)': pct(ib_total, wu_total),
            'by_institution': ib_summary,
            'by_quarter': q_rows,
            'q4_vs_q3': {
                'Q3(亿元)': num(ib_q3), 'Q4(亿元)': num(ib_q4),
                '增量(亿元)': num(ib_q4 - ib_q3),
                '增幅(%)': pct(ib_q4 - ib_q3, ib_q3),
            },
        },
        'ccb': {
            'total(亿元)': num(ccb_amt),
            'records': ccb_rows,
            'unique_projects': len(ccb_proj),
            'share_market(%)': pct(ccb_amt, market),
            'share_wu(%)': pct(ccb_amt, wu_total),
            'by_quarter': q_rows,
            'q4_vs_q3': {
                'Q3(亿元)': num(ccb_q[3]), 'Q4(亿元)': num(ccb_q[4]),
                '增量(亿元)': num(ccb_q[4] - ccb_q[3]),
                '增幅(%)': pct(ccb_q[4] - ccb_q[3], ccb_q[3]),
            },
        },
        'comparison': {
            '建行较投行五家多(亿元)': num(ccb_amt - ib_total),
            '建行高于投行五家(%)': pct(ccb_amt - ib_total, ib_total),
            '建行/投行五家(倍)': round(float(ccb_amt / ib_total), 2),
            '合计(亿元)': num(ccb_amt + ib_total),
            '合计占全市场(%)': pct(ccb_amt + ib_total, market),
            '合计占吴沛智在管(%)': pct(ccb_amt + ib_total, wu_total),
            'Q4建行/投行五家(倍)': round(float(ccb_q[4] / ib_q4), 2),
        },
        'all_wu_ib_lines': {
            'total(亿元)': num(all_ib_total),
            'records': sum(all_ib_rows.values()),
            'share_market(%)': pct(all_ib_total, market),
            'share_wu(%)': pct(all_ib_total, wu_total),
            'Q4(亿元)': num(sum(all_ib_q[n][4] for n in all_ib_amt)),
            'by_line': all_ib_rows_out,
        },
        'notes': [
            '主口径“在管投行五家”沿用用户 2026-12-24 明确名单：中信证券投行、兴业证券、华泰资管、华福证券、国开证券。',
            '华泰资管按用户确认的在管投行口径纳入；其中台账“华泰资管”1.400亿元、“华泰资管（自营）”0.060亿元。',
            '补充口径“所有投行条线”按吴沛智名下且机构名含“投行”的记录统计，额外包含中信建投投行、光大投行、国联民生投行。',
            '全部资产、全部场所、全分层；按最终获配（认购份额，亿元）汇总。',
        ],
    }

    with open(OUT / '在管投行五家_分机构.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(ib_summary[0].keys()))
        w.writeheader(); w.writerows(ib_summary)
    with open(OUT / '季度对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(q_rows[0].keys()))
        w.writeheader(); w.writerows(q_rows)
    with open(OUT / '全部投行条线_补充.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(all_ib_rows_out[0].keys()))
        w.writeheader(); w.writerows(all_ib_rows_out)
    (OUT / '结果.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"2026 全市场 {num(market):.3f} 亿元；吴沛智在管机构合计 {num(wu_total):.3f} 亿元")
    print(f"在管投行五家合计 {ib_total:.3f} 亿元（占全市场 {pct(ib_total, market):.2f}%，占在管 {pct(ib_total, wu_total):.2f}%）")
    for r in ib_summary:
        print(f"  {r['机构']:<10}{r['2026获配(亿元)']:>8.3f}  占五家 {r['占五家合计(%)']:>5.2f}%  {r['获配笔数']:>2}笔  Q4={r['Q4获配(亿元)']:.3f}")
    print(f"建设银行 {ccb_amt:.3f} 亿元（占全市场 {pct(ccb_amt, market):.2f}%，占在管 {pct(ccb_amt, wu_total):.2f}%，{ccb_rows}笔）")
    print(f"建设银行较投行五家多 {ccb_amt - ib_total:.3f} 亿元（{pct(ccb_amt - ib_total, ib_total):+.2f}%，{float(ccb_amt / ib_total):.2f}倍）")
    print(f"补充：吴沛智名下所有投行条线合计 {all_ib_total:.3f} 亿元")
    print('\n分季度：')
    for r in q_rows:
        print(f"  {r['季度']}  投行五家={r['在管投行五家(亿元)']:.3f}  建设银行={r['建设银行(亿元)']:.3f}")


if __name__ == '__main__':
    main()
