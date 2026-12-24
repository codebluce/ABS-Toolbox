# -*- coding: utf-8 -*-
"""2026 年度全年：吴沛智在管券商类机构投资规模（按最新机构名单口径）。

口径：
- 台账：2026年ABS发行台账-1218-定稿（2026-01-08 ~ 2026-12-17）。
- 负责人映射：JoySpace「【最新】26机构分配表」（2026-12-24 读取）；沿用 20261224_吴沛智Q4投资规模_最新名单 的映射逻辑。
- 券商类机构 = 吴沛智名下名称属于证券公司/投行/投顾/自营/资管/财富/衍生品/固收/机构部的投资记录；
  不含银行、理财、信托、基金、保险等非券商主体。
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

BROKER_KW = ('证券', '投行', '投顾', '自营', '资管', '财富', '衍生品', '固收', '机构部')
NON_BROKER_KW = ('理财', '银行', '信托', '基金', '资产', '农商')
GROUP_RULES = [
    ('中信证券', lambda k: k.startswith(('中信证券', '中信自营', '中信投', '中信财', '中信资'))),
    ('中信建投', lambda k: k.startswith(('中信建投', '建投'))),
    ('光大证券', lambda k: k.startswith('光大证券')),
    ('兴业证券', lambda k: k.startswith('兴业证券')),
    ('广发证券', lambda k: k.startswith('广发')),
    ('国联民生', lambda k: k.startswith(('国联证券', '国联民生'))),
    ('国开证券', lambda k: k.startswith('国开证券')),
    ('华福证券', lambda k: k.startswith('华福证券')),
]


def group_of(name):
    for g, rule in GROUP_RULES:
        if rule(name):
            return g
    return name


def pct(a, b):
    if not b:
        return None
    return float((Decimal(a) / Decimal(b) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = next(it)
    agg = defaultdict(Decimal)
    cnt = defaultdict(int)
    quarter = defaultdict(lambda: defaultdict(Decimal))
    total_mkt = Decimal(0)
    wu_total = Decimal(0)
    for v in it:
        r = dict(zip(h, v))
        d = r.get('簿记时间')
        a = r.get('认购份额')
        if not isinstance(d, datetime) or d.year != 2026:
            continue
        if not isinstance(a, (int, float)) or isinstance(a, bool):
            continue
        inst = normalize_investor_name(r.get('认购机构'))
        amt = Decimal(str(a))
        total_mkt += amt
        if owner_of(inst)[0] != '吴沛智':
            continue
        wu_total += amt
        is_broker = any(t in inst for t in BROKER_KW) and not any(t in inst for t in NON_BROKER_KW)
        if not is_broker:
            continue
        agg[inst] += amt
        cnt[inst] += 1
        quarter[(d.month - 1) // 3 + 1][inst] += amt

    broker_total = sum(agg.values(), Decimal(0))
    rows = []
    for name, amt in sorted(agg.items(), key=lambda kv: -kv[1]):
        rows.append({'机构': name, '所属券商': group_of(name), '2026获配(亿元)': float(amt), '笔数': cnt[name]})
    with open(OUT / '券商投行明细.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    grp = defaultdict(Decimal)
    for name, amt in agg.items():
        grp[group_of(name)] += amt
    grow = [{'券商': k, '2026获配(亿元)': float(v), '占券商类': pct(v, broker_total)}
            for k, v in sorted(grp.items(), key=lambda kv: -kv[1])]
    with open(OUT / '券商汇总.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(grow[0].keys()))
        w.writeheader(); w.writerows(grow)

    qrow = [{'季度': f'Q{q}', '券商获配(亿元)': float(sum(quarter[q].values()))}
            for q in sorted(quarter)]
    with open(OUT / '分季度.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(qrow[0].keys()))
        w.writeheader(); w.writerows(qrow)

    ib = {k: v for k, v in agg.items() if '投行' in k}
    out = {
        '券商类合计(亿元)': float(broker_total),
        '券商机构数': len(agg),
        '占全市场': pct(broker_total, total_mkt),
        '占吴沛智全部': pct(broker_total, wu_total),
        '全市场(亿元)': float(total_mkt),
        '吴沛智全部(亿元)': float(wu_total),
        '券商汇总': grow,
        '券商投行明细': rows,
        '分季度': qrow,
        '投行条线合计(亿元)': float(sum(ib.values(), Decimal(0))),
        '投行条线': {k: float(v) for k, v in ib.items()},
    }
    (OUT / '结果.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"2026 全市场获配 {total_mkt:.4f} 亿元；吴沛智在管机构合计 {wu_total:.4f} 亿元")
    print(f"吴沛智在管券商类 {len(agg)} 家，2026 合计 {broker_total:.4f} 亿元，"
          f"占全市场 {pct(broker_total, total_mkt):.2f}%，占吴沛智在管合计 {pct(broker_total, wu_total):.2f}%")
    print(f"其中投行条线 {sum(ib.values(), Decimal(0)):.4f} 亿元")
    print()
    for r in grow:
        print(f"{r['券商']:<8}{r['2026获配(亿元)']:>10.4f}  {r['占券商类']:>5.2f}%")
    print()
    for r in qrow:
        print(r)


if __name__ == '__main__':
    main()
