# -*- coding: utf-8 -*-
"""2026 年度全年：吴沛智在管投行（中信证券投行、兴业证券、华泰资管、华福证券、国开证券）投资规模。"""
import csv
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

LEDGER = ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1218-定稿.xlsx'

# 机构 -> 匹配规则（台账标准化名称）
RULES = [
    ('中信证券投行', lambda n: n == '中信证券（投行）'),
    ('兴业证券', lambda n: n.startswith('兴业证券')),
    ('华泰资管', lambda n: n.startswith('华泰资管')),
    ('华福证券', lambda n: n.startswith('华福证券')),
    ('国开证券', lambda n: n.startswith('国开证券')),
]


def pct(a, b):
    if not b:
        return None
    return float((Decimal(a) / Decimal(b) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = next(it)
    by_inst = defaultdict(Decimal)
    cnt = defaultdict(int)
    by_line = defaultdict(lambda: defaultdict(Decimal))
    quarter = defaultdict(lambda: defaultdict(Decimal))
    total_mkt = Decimal(0)
    for v in it:
        r = dict(zip(h, v))
        d = r.get('簿记时间')
        a = r.get('认购份额')
        if not isinstance(d, datetime) or d.year != 2026:
            continue
        if not isinstance(a, (int, float)) or isinstance(a, bool):
            continue
        n = normalize_investor_name(r.get('认购机构'))
        amt = Decimal(str(a))
        total_mkt += amt
        for label, rule in RULES:
            if rule(n):
                by_inst[label] += amt
                cnt[label] += 1
                by_line[label][n] += amt
                quarter[label][(d.month - 1) // 3 + 1] += amt
                break

    total = sum(by_inst.values(), Decimal(0))
    rows = [{'在管投行': k, '2026获配(亿元)': float(v), '笔数': cnt[k], '占五家合计': pct(v, total)}
            for k, v in sorted(by_inst.items(), key=lambda kv: -kv[1])]
    rows.append({'在管投行': '合计', '2026获配(亿元)': float(total), '笔数': sum(cnt.values()), '占五家合计': 100.0})
    with open(OUT / '在管投行_汇总.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    lrows = []
    for label, _ in RULES:
        for inst, amt in sorted(by_line[label].items(), key=lambda kv: -kv[1]):
            lrows.append({'在管投行': label, '台账机构条线': inst, '2026获配(亿元)': float(amt)})
    with open(OUT / '在管投行_条线明细.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(lrows[0].keys()))
        w.writeheader(); w.writerows(lrows)

    qrows = []
    for q in (1, 2, 3, 4):
        row = {'季度': f'Q{q}'}
        for label, _ in RULES:
            row[label] = float(quarter[label][q])
        row['合计'] = float(sum(quarter[label][q] for label, _ in RULES))
        qrows.append(row)
    with open(OUT / '在管投行_分季度.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(qrows[0].keys()))
        w.writeheader(); w.writerows(qrows)

    res = {'合计(亿元)': float(total), '占全市场': pct(total, total_mkt), '全市场(亿元)': float(total_mkt),
           '汇总': rows, '条线明细': lrows, '分季度': qrows}
    (OUT / '在管投行_结果.json').write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"2026 全年（截至 12/17）吴沛智在管投行五家合计获配 {total:.4f} 亿元，占全市场 {pct(total, total_mkt):.2f}%")
    for r in rows:
        print(f"{r['在管投行']:<10}{r['2026获配(亿元)']:>9.4f}  {r['笔数']:>3}笔  {r['占五家合计']:>5.2f}%")
    print()
    for r in qrows:
        print(r)


if __name__ == '__main__':
    main()
