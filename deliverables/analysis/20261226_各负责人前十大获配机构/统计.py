# -*- coding: utf-8 -*-
"""2026 全年：各负责人在管机构前十大获配机构（按机构主体合并条线）。

口径：
- 台账：2026年ABS发行台账-1225-定稿（2026-01-08 ~ 2026-12-25）。
- 负责人映射：最新机构名单口径（沿用 20261224_吴沛智Q4投资规模_最新名单/统计.py 的 owner_of）。
- 机构按主体合并各条线：中信证券含自营/投行/投顾/资管/财富；中信建投含投行/投顾/机构部/衍生品/固收投顾；
  中金公司含自营/投顾/资管及中金财富；国泰海通含自营/投行/投顾；广发证券含自营/投顾/资管；
  申万宏源含自营/投顾/资管（含“中万宏源”）；国信证券含自营/投行/投行部；华泰证券含自营/资管/代销；
  财通证券含财通资管；国联民生含国联证券及资管。
- 全资产、全场所、全分层；按认购份额（最终获配，亿元）汇总。
"""
import csv
import importlib.util
import json
import re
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
OWNERS = ['吴沛智', '高雅', '姜守园', '李亦非']


def base_entity(n):
    if n in ('中金财富', '中金财富证券') or n.startswith('中金'):
        return '中金公司'
    if n.startswith('中信建投') or n.startswith('建投'):
        return '中信建投'
    if n.startswith(('中信证券', '中信自营', '中信投', '中信财', '中信资')):
        return '中信证券'
    if n.startswith(('国泰海通', '国泰君安', '海通证券')):
        return '国泰海通'
    if n.startswith(('广发证券', '广发资管')):
        return '广发证券'
    if n.startswith(('国联民生', '国联证券')):
        return '国联民生'
    if n.startswith('华泰'):
        return '华泰证券'
    if n.startswith(('申万', '中万')):
        return '申万宏源'
    if n.startswith('中泰'):
        return '中泰证券'
    if n.startswith(('财通资管', '财通证券', '财通（')):
        return '财通证券'
    if n.startswith('财达'):
        return '财达证券'
    if n.startswith('华宝证券'):
        return '华宝证券'
    if n.startswith(('西部资管', '西部证券')):
        return '西部证券'
    if n.startswith('国开证券'):
        return '国开证券'
    if n.startswith('银河证券'):
        return '银河证券'
    if n.startswith('国信证券'):
        return '国信证券'
    if n.startswith('东方财富证券'):
        return '东方财富证券'
    if n.startswith('国投'):
        return '国投证券'
    if n.startswith('华福证券'):
        return '华福证券'
    if n.startswith('信达'):
        return '信达证券'
    if n.startswith('华兴证券'):
        return '华兴证券'
    if n.startswith('首创证券'):
        return '首创证券'
    if n.startswith('天风'):
        return '天风证券'
    if n.startswith('东吴'):
        return '东吴证券'
    if n.startswith('招商证券'):
        return '招商证券'
    if n.startswith('平安证券'):
        return '平安证券'
    return re.sub(r'（[^）]*）', '', n).strip()


def pct(a, b):
    if not b:
        return 0.0
    return float((Decimal(a) / Decimal(b) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = next(it)
    per = defaultdict(lambda: defaultdict(Decimal))
    for v in it:
        r = dict(zip(h, v))
        d = r.get('簿记时间'); a = r.get('认购份额')
        if not isinstance(d, datetime) or d.year != 2026:
            continue
        if not isinstance(a, (int, float)) or isinstance(a, bool):
            continue
        n = normalize_investor_name(r.get('认购机构'))
        o, _ = owner_of(n)
        per[o][n] += Decimal(str(a))

    all_rows = []
    for o in OWNERS:
        ent = defaultdict(Decimal); parts = defaultdict(list)
        for n, v in per[o].items():
            e = base_entity(n)
            ent[e] += v; parts[e].append((n, v))
        total = sum(ent.values(), Decimal(0))
        ranked = sorted(ent.items(), key=lambda x: -x[1])
        for i, (e, v) in enumerate(ranked[:10], 1):
            lines = ' + '.join(f'{n}({float(x):.2f})' for n, x in sorted(parts[e], key=lambda t: -t[1]))
            all_rows.append({'负责人': o, '排名': i, '机构': e, '2026获配(亿元)': round(float(v), 3),
                             '占该负责人': pct(v, total), '条线明细': lines})
    with open(OUT / '各负责人前十大获配机构.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader(); w.writerows(all_rows)
    (OUT / '结果.json').write_text(json.dumps(all_rows, ensure_ascii=False, indent=2), encoding='utf-8')

    for o in OWNERS:
        rs = [r for r in all_rows if r['负责人'] == o]
        print('==', o)
        for r in rs:
            print(f"{r['排名']:>2}. {r['机构']:<12}{r['2026获配(亿元)']:>9.3f} ({r['占该负责人']:>5.2f}%)   {r['条线明细']}")


if __name__ == '__main__':
    main()
