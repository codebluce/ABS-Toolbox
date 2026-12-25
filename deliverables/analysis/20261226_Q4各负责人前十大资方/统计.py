# -*- coding: utf-8 -*-
"""2026Q4 各负责人前十大资方及其 Q3→Q4 增减。

口径：
- 台账：2026年ABS发行台账-1225-定稿（Q3 = 7-1~9-30，Q4 = 10-1~12-25）。
- 负责人映射：最新机构名单口径（owner_of，韩易阳不计入、已按用户确认归属）。
- 资方按机构主体合并条线（同 20261226_各负责人前十大获配机构 的 base_entity）。
- 各负责人 Q4 Top10 按 Q4 获配金额排序；Q3 为同一机构主体在 Q3 的获配金额。
- 全资产、全场所、全分层；按认购份额（最终获配，亿元）汇总。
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
TOP_SCRIPT = ROOT / 'deliverables/analysis/20261226_各负责人前十大获配机构/统计.py'
_s1 = importlib.util.spec_from_file_location('owner_stats', OWNER_SCRIPT)
_m1 = importlib.util.module_from_spec(_s1); _s1.loader.exec_module(_m1); owner_of = _m1.owner_of
_s2 = importlib.util.spec_from_file_location('top_stats', TOP_SCRIPT)
_m2 = importlib.util.module_from_spec(_s2); _s2.loader.exec_module(_m2); base_entity = _m2.base_entity

OWNERS = ['吴沛智', '高雅', '姜守园', '李亦非']


def pct(a, b):
    if not b:
        return None
    return float((Decimal(a) / Decimal(b) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = next(it)
    q3 = defaultdict(lambda: defaultdict(Decimal))
    q4 = defaultdict(lambda: defaultdict(Decimal))
    for v in it:
        r = dict(zip(h, v))
        d = r.get('簿记时间'); a = r.get('认购份额')
        if not isinstance(d, datetime) or d.year != 2026:
            continue
        if not isinstance(a, (int, float)) or isinstance(a, bool):
            continue
        n = normalize_investor_name(r.get('认购机构'))
        o, _ = owner_of(n)
        e = base_entity(n)
        amt = Decimal(str(a))
        if datetime(2026, 7, 1) <= d < datetime(2026, 10, 1):
            q3[o][e] += amt
        elif datetime(2026, 10, 1) <= d < datetime(2027, 1, 1):
            q4[o][e] += amt

    rows = []
    summary = []
    for o in OWNERS:
        total4 = sum(q4[o].values(), Decimal(0))
        top = sorted(q4[o].items(), key=lambda x: -x[1])[:10]
        top10 = sum(v for _, v in top)
        summary.append({'负责人': o, 'Q4合计(亿元)': round(float(total4), 3),
                        'Top10合计(亿元)': round(float(top10), 3), 'Top10集中度(%)': pct(top10, total4)})
        for i, (e, v4) in enumerate(top, 1):
            v3 = q3[o].get(e, Decimal(0))
            d = v4 - v3
            rows.append({'负责人': o, '排名': i, '资方': e,
                         'Q3获配(亿元)': round(float(v3), 3), 'Q4获配(亿元)': round(float(v4), 3),
                         '增量(亿元)': round(float(d), 3),
                         '增幅(%)': pct(d, v3) if v3 > 0 else None,
                         '增幅说明': '新增' if v3 == 0 else '',
                         '占该负责人Q4': pct(v4, total4)})

    with open(OUT / 'Q4前十大资方及Q3对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    with open(OUT / 'Top10集中度.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader(); w.writerows(summary)
    (OUT / '结果.json').write_text(json.dumps({'汇总': summary, '明细': rows}, ensure_ascii=False, indent=2), encoding='utf-8')

    for s in summary:
        print(s)
    for o in OWNERS:
        print('==', o)
        for r in [x for x in rows if x['负责人'] == o]:
            inc = f"{r['增幅(%)']:+.2f}%" if r['增幅(%)'] is not None else '新增'
            print(f"{r['排名']:>2}. {r['资方']:<10} Q3={r['Q3获配(亿元)']:>7.3f} Q4={r['Q4获配(亿元)']:>7.3f} 增量={r['增量(亿元)']:>+7.3f} 增幅={inc:>9}")


if __name__ == '__main__':
    main()
