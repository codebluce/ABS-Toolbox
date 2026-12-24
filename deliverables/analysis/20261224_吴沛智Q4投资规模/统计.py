# -*- coding: utf-8 -*-
"""吴沛智管理的机构 2026Q4 投资规模及较 Q3 增量。

口径（沿用 20261026_负责人获配 脚本）：
- 数据源：2026年ABS发行台账-1218-定稿。
- Q4：2026-10-01 至 2026-12-17（台账最大簿记日）。
- Q3 对照：2026-07-01 至 2026-09-30，直接取 20261026_负责人获配/结果.json 的 Q3 结果。
- 全部资产、全部场所、全部分层；按认购机构、认购份额（最终获配，亿元）汇总。
- 负责人映射：以 JoySpace「2026年ABS管理人与投资人进展表」第一 sheet「26年机构分配表」本地快照
  （data/joyspace_profile_sync/26年机构分配表.json）为准，沿用 20261026 脚本的别名与条线归属，
  仅保留吴沛智、高雅、姜守园、邓殷洁、李亦非五位负责人。
"""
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

LEDGER = ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1218-定稿.xlsx'
MAP_SNAPSHOT = ROOT / 'data/joyspace_profile_sync/26年机构分配表.json'
Q3_RESULT = ROOT / 'deliverables/analysis/20261026_负责人获配/结果.json'
OWNERS = ['吴沛智', '高雅', '姜守园', '邓殷洁', '李亦非']


def load_owner_map():
    cells = json.loads(MAP_SNAPSHOT.read_text(encoding='utf-8'))
    rows = {}
    for cell in cells:
        rows.setdefault(cell['rowFrom'], {})[cell['colFrom']] = cell.get('cellText')
    header = rows[0]
    owner_cols = {col: header[col] for col in range(2, 9) if header.get(col) in OWNERS}
    assert set(owner_cols.values()) == set(OWNERS)
    owner_map = {}
    for row in rows.values():
        for col, owner in owner_cols.items():
            text = row.get(col)
            if not text or text.strip() in ('·', '-'):
                continue
            owner_map[text.strip()] = owner
            for part in re.split(r'[/&：、\n]', text):
                part = part.strip()
                if part and part not in ('·', '-'):
                    owner_map.setdefault(part, owner)
    for alias, canonical in {
        '建投': '中信建投', '中金': '中金公司', '宝武财务': '宝物财务',
        '重庆农': '重庆农商银行', '华泰证券': '华泰资管',
        '华泰证券资管': '华泰资管', '华泰宝兴基金': '华泰保兴基金',
        '徵商银行': '徽商银行',
    }.items():
        if canonical in owner_map:
            owner_map[alias] = owner_map[canonical]
    owner_map.update({
        '中信建投': '邓殷洁', '国泰海通': '邓殷洁', '招商证券': '李亦非',
        '中信证券': '吴沛智', '中金公司': '高雅', '申万宏源': '李亦非',
        '国信证券': '李亦非', '华泰资管': '邓殷洁', '西部证券': '高雅',
        '财通资管': '姜守园', '兴业证券': '吴沛智', '中泰': '邓殷洁',
        '德邦证券': '邓殷洁', '国联证券': '吴沛智', '国联民生': '吴沛智',
        '光大证券': '吴沛智', '东方财富证券': '邓殷洁', '华兴证券': '高雅',
        '国元证券': '姜守园', '华宝证券': '姜守园', '国新证券': '姜守园',
        '浙商证券': '李亦非', '广发证券': '吴沛智', '广发资管': '吴沛智',
        '华泰代销': '邓殷洁', '建设银行': '吴沛智', '首创证券': '高雅',
        '平安证券': '邓殷洁', '宝物财务': '李亦非',
    })
    return owner_map


def find_owner(name, owner_map):
    if name in owner_map:
        return owner_map[name], name
    base = re.sub(r'（[^）]*）', '', name).strip()
    if base in owner_map:
        return owner_map[base], base
    candidates = [(key, owner) for key, owner in owner_map.items()
                  if len(key) >= 2 and (key in name or name in key)]
    if candidates:
        key, owner = max(candidates, key=lambda item: len(item[0]))
        return owner, key
    return '未映射', ''


def collect(start, end):
    owner_map = load_owner_map()
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    headers = next(it)
    amounts = defaultdict(Decimal)
    counts = defaultdict(int)
    for values in it:
        rec = dict(zip(headers, values))
        d = rec.get('簿记时间')
        amt = rec.get('认购份额')
        if not isinstance(d, datetime) or not (start <= d < end):
            continue
        if not isinstance(amt, (int, float)) or isinstance(amt, bool):
            continue
        inst = normalize_investor_name(rec.get('认购机构'))
        amounts[inst] += Decimal(str(amt))
        counts[inst] += 1
    by_owner = defaultdict(Decimal)
    by_owner_count = defaultdict(int)
    detail = []
    for inst, amt in amounts.items():
        owner, matched = find_owner(inst, owner_map)
        by_owner[owner] += amt
        by_owner_count[owner] += 1
        detail.append({'机构负责人': owner, '机构名称': inst, '匹配依据': matched,
                       '获配金额（亿元）': amt, '获配记录数': counts[inst]})
    return by_owner, by_owner_count, detail


def pct(a, b):
    if not b:
        return None
    return float((Decimal(a) / Decimal(b) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    by_owner, by_owner_count, detail = collect(datetime(2026, 10, 1), datetime(2027, 1, 1))
    total = sum(by_owner.values(), Decimal(0))
    q3 = json.loads(Q3_RESULT.read_text(encoding='utf-8'))
    q3_summary = {r['机构负责人']: r for r in q3['汇总']}
    q3_total = Decimal(q3_summary['合计']['获配金额（亿元）'])

    rows = []
    for owner in OWNERS + ['未映射']:
        if owner not in by_owner:
            continue
        amt = by_owner[owner]
        q3_amt = Decimal(q3_summary.get(owner, {}).get('获配金额（亿元）', '0'))
        rows.append({
            '机构负责人': owner, '机构家数': by_owner_count[owner],
            'Q4获配(亿元)': float(amt), '占Q4总获配': pct(amt, total),
            'Q3获配(亿元)': float(q3_amt), 'Q4较Q3增量(亿元)': float(amt - q3_amt),
            'Q4较Q3增速(%)': pct(amt - q3_amt, q3_amt),
        })
    rows.append({'机构负责人': '合计', '机构家数': sum(by_owner_count.values()),
                 'Q4获配(亿元)': float(total), '占Q4总获配': 100.0,
                 'Q3获配(亿元)': float(q3_total), 'Q4较Q3增量(亿元)': float(total - q3_total),
                 'Q4较Q3增速(%)': pct(total - q3_total, q3_total)})

    w = by_owner['吴沛智']
    q3_w = Decimal(q3_summary['吴沛智']['获配金额（亿元）'])
    print(f"Q4 全市场（全资产全场所）获配合计: {total:.4f} 亿元")
    print(f"吴沛智 Q4 获配: {w:.4f} 亿元，占 Q4 总额: {pct(w, total):.2f}%")
    print(f"吴沛智 Q3 获配: {q3_w:.4f} 亿元（占 Q3 {q3_summary['吴沛智']['占Q3获配总额']}）")
    print(f"吴沛智 Q4 较 Q3 增量: {w - q3_w:+.4f} 亿元")
    print(f"吴沛智 Q3→Q4 增速: {pct(w - q3_w, q3_w):+.2f}%")
    print()
    for r in rows:
        print(f"{r['机构负责人']:<6}{r['机构家数']:>3}家  Q4={r['Q4获配(亿元)']:>9.4f}  ({r['占Q4总获配']:>5.2f}%)  "
              f"Q3={r['Q3获配(亿元)']:>9.4f}  增量={r['Q4较Q3增量(亿元)']:>+8.4f} 增速={r['Q4较Q3增速(%)']:>+7.2f}%")

    (OUT / '结果.json').write_text(json.dumps({
        '汇总': rows, '吴沛智机构明细': sorted([d for d in detail if d['机构负责人'] == '吴沛智'],
                                        key=lambda x: -x['获配金额（亿元）']),
        '全部机构明细': sorted(detail, key=lambda x: (x['机构负责人'] == '未映射', x['机构负责人'], -x['获配金额（亿元）'])),
    }, ensure_ascii=False, indent=2, default=str), encoding='utf-8')


if __name__ == '__main__':
    main()
