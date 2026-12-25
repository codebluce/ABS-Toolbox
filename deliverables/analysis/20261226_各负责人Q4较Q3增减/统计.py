# -*- coding: utf-8 -*-
"""各机构负责人 2026Q4 较 Q3 获配增量与增幅（按最新 1225 定稿台账）。

- 台账：2026年ABS发行台账-1225-定稿（含 2026-12-25 金采9-5，较 1218 定稿新增 8.74 亿元）。
- 负责人映射：最新机构名单口径（20261224_吴沛智Q4投资规模_最新名单/统计.py 的 owner_of）。
- Q3 = 2026-07-01 至 09-30；Q4 = 2026-10-01 至 12-25。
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
_spec = importlib.util.spec_from_file_location('owner_stats', OWNER_SCRIPT)
_ms = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ms)
owner_of = _ms.owner_of
OWNERS = ['吴沛智', '高雅', '姜守园', '李亦非', '未映射']


def pct(a, b):
    if not b:
        return None
    return float((Decimal(a) / Decimal(b) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = next(it)
    q3 = defaultdict(Decimal); q4 = defaultdict(Decimal)
    i3 = defaultdict(set); i4 = defaultdict(set)
    t3 = Decimal(0); t4 = Decimal(0)
    for v in it:
        r = dict(zip(h, v))
        d = r.get('簿记时间'); a = r.get('认购份额')
        if not isinstance(d, datetime) or d.year != 2026:
            continue
        if not isinstance(a, (int, float)) or isinstance(a, bool):
            continue
        n = normalize_investor_name(r.get('认购机构'))
        o, _ = owner_of(n)
        amt = Decimal(str(a))
        if datetime(2026, 7, 1) <= d < datetime(2026, 10, 1):
            q3[o] += amt; t3 += amt; i3[o].add(n)
        elif datetime(2026, 10, 1) <= d < datetime(2027, 1, 1):
            q4[o] += amt; t4 += amt; i4[o].add(n)

    rows = []
    for o in OWNERS:
        d = q4[o] - q3[o]
        rows.append({'机构负责人': o, 'Q3机构数': len(i3[o]), 'Q4机构数': len(i4[o]),
                     'Q3获配(亿元)': round(float(q3[o]), 3), 'Q4获配(亿元)': round(float(q4[o]), 3),
                     '增量(亿元)': round(float(d), 3), '增幅(%)': pct(d, q3[o])})
    rows.append({'机构负责人': '合计', 'Q3机构数': len(set().union(*i3.values())), 'Q4机构数': len(set().union(*i4.values())),
                 'Q3获配(亿元)': round(float(t3), 3), 'Q4获配(亿元)': round(float(t4), 3),
                 '增量(亿元)': round(float(t4 - t3), 3), '增幅(%)': pct(t4 - t3, t3)})

    with open(OUT / 'Q4较Q3增减.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    (OUT / '结果.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"Q3 合计 {t3} / Q4 合计 {t4}；增量 {t4 - t3}（{pct(t4 - t3, t3)}%）")
    for r in rows:
        print(f"{r['机构负责人']:<5}Q3 {r['Q3获配(亿元)']:>8.3f} → Q4 {r['Q4获配(亿元)']:>8.3f}  增量 {r['增量(亿元)']:>+8.3f}  增幅 {r['增幅(%)']:>+7.2f}%  机构数 {r['Q3机构数']}→{r['Q4机构数']}")


if __name__ == '__main__':
    main()
