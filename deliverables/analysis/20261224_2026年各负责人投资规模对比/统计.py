# -*- coding: utf-8 -*-
"""2026 年度全年：各负责人在管机构投资规模、占比与对比（按最新机构名单）。

口径：
- 台账：2026年ABS发行台账-1218-定稿（2026-01-08 ~ 2026-12-17）。
- 负责人映射：JoySpace「【最新】26机构分配表」（2026-12-24 读取）；沿用 20261224_吴沛智Q4投资规模_最新名单 的映射逻辑。
- 全部资产、全部场所、全部分层；按认购份额（最终获配，亿元）汇总。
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

LEDGER = ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1218-定稿.xlsx'
OWNER_SCRIPT = ROOT / 'deliverables/analysis/20261224_吴沛智Q4投资规模_最新名单/统计.py'
_spec = importlib.util.spec_from_file_location('owner_stats', OWNER_SCRIPT)
_ms = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ms)
owner_of = _ms.owner_of

OWNERS = ['吴沛智', '高雅', '姜守园', '李亦非', '韩易阳', '未映射']


def pct(a, b):
    if not b:
        return 0.0
    return float((Decimal(a) / Decimal(b) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = next(it)
    by_owner = defaultdict(Decimal)
    by_q = defaultdict(lambda: defaultdict(Decimal))
    inst = defaultdict(lambda: defaultdict(Decimal))
    rec = defaultdict(int)
    total = Decimal(0)
    for v in it:
        r = dict(zip(h, v))
        d = r.get('簿记时间')
        a = r.get('认购份额')
        if not isinstance(d, datetime) or d.year != 2026:
            continue
        if not isinstance(a, (int, float)) or isinstance(a, bool):
            continue
        name = normalize_investor_name(r.get('认购机构'))
        o, _ = owner_of(name)
        amt = Decimal(str(a))
        by_owner[o] += amt
        total += amt
        by_q[(d.month - 1) // 3 + 1][o] += amt
        inst[o][name] += amt
        rec[o] += 1

    rows = []
    for o in OWNERS:
        if o not in by_owner:
            continue
        v = by_owner[o]
        top = sorted(inst[o].values(), reverse=True)[:3]
        rows.append({
            '机构负责人': o, '机构家数': len(inst[o]), '获配笔数': rec[o],
            '2026获配(亿元)': float(v), '占全市场': pct(v, total),
            '单机构均值(亿元)': round(float(v / len(inst[o])), 2),
            '笔均(亿元)': round(float(v / rec[o]), 3),
            '前3机构集中度(%)': pct(sum(top, Decimal(0)), v),
        })
    rows.append({'机构负责人': '合计', '机构家数': sum(len(inst[o]) for o in by_owner), '获配笔数': sum(rec.values()),
                 '2026获配(亿元)': float(total), '占全市场': 100.0,
                 '单机构均值(亿元)': None, '笔均(亿元)': None, '前3机构集中度(%)': None})
    with open(OUT / '按负责人汇总.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    qrows = []
    for q in (1, 2, 3, 4):
        qt = sum(by_q[q].values(), Decimal(0))
        row = {'季度': f'Q{q}', '全市场(亿元)': float(qt)}
        for o in OWNERS:
            if o in by_q[q]:
                row[f'{o}(亿元)'] = float(by_q[q][o])
                row[f'{o}占比(%)'] = pct(by_q[q][o], qt)
        qrows.append(row)
    with open(OUT / '分季度.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(qrows[0].keys()))
        w.writeheader(); w.writerows(qrows)

    res = {'全市场(亿元)': float(total), '汇总': rows, '分季度': qrows}
    (OUT / '结果.json').write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding='utf-8')

    for r in rows:
        print(f"{r['机构负责人']:<5}{r['机构家数']:>3}家 {r['获配笔数']:>4}笔 {r['2026获配(亿元)']:>10.4f}  {r['占全市场']:>5.2f}%  均值 {r['单机构均值(亿元)']}  Top3 {r['前3机构集中度(%)']}")
    print()
    for r in qrows:
        print(r)


if __name__ == '__main__':
    main()
