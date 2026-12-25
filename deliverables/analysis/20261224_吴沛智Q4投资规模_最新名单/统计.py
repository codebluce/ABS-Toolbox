# -*- coding: utf-8 -*-
"""按 JoySpace「【最新】26机构分配表」重新统计：吴沛智在管机构 2026Q4 投资规模及较 Q3 增量。

口径：
- 管理名单：JoySpace「2026年ABS管理人与投资人进展表」第一 sheet「【最新】26机构分配表」
  （2026-12-24 实时读取，负责人列为 李亦非、姜守园、吴沛智、高雅；邓殷洁已离职，韩易阳非员工不计入，其名下机构还原给原负责人）。
  仅取「投资机构」部分（行 21-96）的机构归属。
- 台账：2026年ABS发行台账-1218-定稿；Q4 = 2026-10-01 至 2026-12-17，Q3 = 2026-07-01 至 2026-09-30。
- 全部资产、全部场所、全部分层；按认购机构 + 认购份额（最终获配，亿元）汇总。
"""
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
LIST_FILE = OUT / '最新分配表_投资名单.txt'
OWNERS = ['吴沛智', '高雅', '姜守园', '李亦非']

GENERIC = {'自营', '资管', '投顾', '财富', '机构部', '衍生品', '期货', '汇智', '固收', 'FICC', '金融产品部'}

# 「【最新】26机构分配表」承做机构部分（行 1-19）的快照：仅在投资机构栏未覆盖时兜底
# （如国开证券、财通资管、平安证券等只在承做栏出现）
ORIG_FALLBACK = {
    '李亦非': '中信建投 国信证券 光大证券 国投资管 浙商证券 中泰证券 国金资管 国金 江苏银行 南京银行 泰康资产 华泰资产 工银安盛',
    '姜守园': '招商证券 财通资管 平安证券 世纪证券 兴业银行 上海银行 徽商银行 财通投行 民生通惠 百年资产',
    '吴沛智': '中信证券 兴业证券 国联证券 国开证券 华福证券 建设银行 珠海华润银行 宁波银行 浙商银行 招商信诺 平安资产',
    '高雅': '国泰海通 首创证券 东方证券 德邦资管 中国银行 中信银行 邮储银行 人保资产 大家资产 太保资管 国寿投',
}

# 台账标准机构名 -> 分配表词条；仅用于分配表未直接列出全称的券商/银行别名
ALIAS = {
    '中信证券': '中信自营', '中信建投': '建投衍生品自营', '中信建投衍生品': '建投衍生品自营',
    '广发证券': '广发自营', '广发资管': '广发资管', '国联证券': '国联自营', '国联民生': '国联自营',
    '国联证券资管': '国联资管', '光大证券': '光大自营', '兴业证券': '兴业自营',
    '国都证券': '国都自营',
    '中金公司': '中金', '中金财富': '中金', '中金财富证券': '中金',
    '华泰证券': '华泰证券', '华泰资管': '华泰证券', '华泰代销': '华泰证券',
    '招商证券': '招商证券', '申万宏源': '申万宏源', '申万证券': '申万宏源', '中万宏源': '申万宏源',
    '国信证券': '国信证券', '国信证券投行部': '国信证券', '中泰': '中泰证券',
    '浙商证券': '浙商证券', '天风证券': '天风自营', '东方财富证券': '东方财富证券自营',
    '东吴证券': '东吴固收', '国泰海通': '国泰海通', '西部证券': '西部证券', '信达证券': '信达证券',
    '华兴证券': '华兴证券', '德邦证券': '德邦证券', '银河证券': '银河证券',
    '财通证券': '财通证券', '财通资管': '财通资管', '财通投行': '财通资管', '国投证券': '国投证券', '国投资管': '国投证券',
    '华宝证券': '华宝证券', '国元证券': '国元证券', '平安证券': '平安证券', '野村东方': '野村东方证券', '国开证券': '国开证券', '建投固收': '建投投顾',
    '建设银行': '建行', '交通银行': '交行', '农业银行': '农业银行', '中国银行': '中国银行',
    '工商银行': '工商银行', '邮储银行': '邮储银行', '中信银行': '中信银行',
    '兴业银行': '兴业银行', '兴银理财': '兴业银行',
    '广发银行': '广发银行', '广发理财': '广发银行', '广银理财': '广发银行',
    '百瑞信托': '百瑞信托', '中建投信托': '中建投信托', '国通信托': '国通信托',
    '中证信用': '中证信用', '中证云': '中证信用', '宝武财务': '宝武财务', '宝物财务': '宝武财务',
    '京东租赁': '京东租赁',  # 分配表未列，见 UNMAPPED
}

# 分配表“投资机构”部分未单列、需要人工确认归属的机构
# 1) 兴银理财：最新分配表投资机构栏未列出；姜守园明细表仍列“兴业银行/兴银理财”，且旧快照归姜守园 -> 归姜守园
# 2) 广银理财：分配表写“广发银行/广发理财”，按广发银行理财子归李亦非
# 3) 首创证券：投资栏未单列，最新分配表承做栏出现在高雅列（旧快照亦为高雅）-> 归高雅
EXTRA = {
    '兴银理财': '姜守园',
    '广银理财': '李亦非',
    '首创证券（自营）': '高雅',
    '首创证券（投行）': '高雅',
    # 用户 2026-12-26 确认：以下名单未列的机构按人工确认归属
    '东莞农商行': '吴沛智', '东莞农金市': '吴沛智', '东莞农资管': '吴沛智',
    '前海开源基金': '吴沛智', '华泰保兴基金': '吴沛智',
    '财通（投行）': '姜守园', '财通投行': '姜守园',
    '财达资管': '高雅', '财达证券': '高雅',
}


def load_token_maps():
    by_owner = defaultdict(list)
    for line in LIST_FILE.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        owner, _, cell = line.split('|', 2)
        by_owner[owner].append(cell)
    inv = {}
    for owner, cells in by_owner.items():
        for cell in cells:
            parts = {cell}
            for seg in re.split(r'[&/、：]', cell):
                seg = seg.strip()
                if seg:
                    parts.add(seg)
            for p in parts:
                if p in GENERIC:
                    continue
                inv.setdefault(p, owner)
    orig = {}
    for owner, names in ORIG_FALLBACK.items():
        for n in names.split():
            orig.setdefault(n, owner)
    return inv, orig


INVEST_TOKEN, ORIG_TOKEN = load_token_maps()


def owner_of(name):
    if name in EXTRA:
        return EXTRA[name], name
    base = re.sub(r'（[^）]*）', '', name).strip()
    # 1) 投资机构栏直接命中
    if name in INVEST_TOKEN:
        return INVEST_TOKEN[name], name
    if base in INVEST_TOKEN:
        return INVEST_TOKEN[base], base
    # 2) 台账标准名 → 投资栏词条
    key = ALIAS.get(name) or ALIAS.get(base)
    if key and key in INVEST_TOKEN:
        return INVEST_TOKEN[key], key
    # 3) 承做栏兜底（如国开证券、平安证券、财通资管等只在承做栏出现）
    if name in ORIG_TOKEN:
        return ORIG_TOKEN[name], name
    if base in ORIG_TOKEN:
        return ORIG_TOKEN[base], base
    # 4) 最长子串匹配（投资栏优先）
    for token in (INVEST_TOKEN, ORIG_TOKEN):
        cands = [(k, v) for k, v in token.items() if len(k) >= 2 and (k in name or name in k)]
        if cands:
            k, v = max(cands, key=lambda kv: len(kv[0]))
            return v, k
    return '未映射', ''


def collect(start, end):
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = next(it)
    agg = defaultdict(Decimal)
    for v in it:
        r = dict(zip(h, v))
        d = r.get('簿记时间')
        a = r.get('认购份额')
        if not isinstance(d, datetime) or not (start <= d < end):
            continue
        if not isinstance(a, (int, float)) or isinstance(a, bool):
            continue
        inst = normalize_investor_name(r.get('认购机构'))
        agg[inst] += Decimal(str(a))
    by_owner = defaultdict(Decimal)
    counts = defaultdict(int)
    detail = []
    for inst, amt in agg.items():
        owner, matched = owner_of(inst)
        by_owner[owner] += amt
        counts[owner] += 1
        detail.append({'机构负责人': owner, '机构名称': inst, '匹配依据': matched,
                       '获配金额（亿元）': amt})
    return by_owner, counts, detail


def pct(a, b):
    if not b:
        return None
    return float((Decimal(a) / Decimal(b) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    q4_owner, q4_cnt, q4_detail = collect(datetime(2026, 10, 1), datetime(2027, 1, 1))
    q3_owner, q3_cnt, q3_detail = collect(datetime(2026, 7, 1), datetime(2026, 10, 1))
    q4_total = sum(q4_owner.values(), Decimal(0))
    q3_total = sum(q3_owner.values(), Decimal(0))

    rows = []
    for owner in OWNERS + ['未映射']:
        if owner not in q4_owner and owner not in q3_owner:
            continue
        a4 = q4_owner.get(owner, Decimal(0))
        a3 = q3_owner.get(owner, Decimal(0))
        rows.append({'机构负责人': owner, 'Q4机构数': q4_cnt.get(owner, 0), 'Q3机构数': q3_cnt.get(owner, 0),
                     'Q4获配(亿元)': float(a4), '占Q4总额': pct(a4, q4_total),
                     'Q3获配(亿元)': float(a3), '占Q3总额': pct(a3, q3_total),
                     'Q4较Q3增量(亿元)': float(a4 - a3), 'Q4较Q3增速(%)': pct(a4 - a3, a3)})
    rows.append({'机构负责人': '合计', 'Q4机构数': sum(q4_cnt.values()), 'Q3机构数': sum(q3_cnt.values()),
                 'Q4获配(亿元)': float(q4_total), '占Q4总额': 100.0,
                 'Q3获配(亿元)': float(q3_total), '占Q3总额': 100.0,
                 'Q4较Q3增量(亿元)': float(q4_total - q3_total), 'Q4较Q3增速(%)': pct(q4_total - q3_total, q3_total)})

    w4 = q4_owner['吴沛智']; w3 = q3_owner['吴沛智']
    print(f"Q4 全市场获配 {q4_total:.4f} 亿元；Q3 全市场获配 {q3_total:.4f} 亿元")
    print(f"吴沛智 Q4 {w4:.4f} 亿元（占 {pct(w4, q4_total):.2f}%），Q3 {w3:.4f} 亿元（占 {pct(w3, q3_total):.2f}%），"
          f"增量 {w4 - w3:+.4f} 亿元（{pct(w4 - w3, w3):+.2f}%）")
    print()
    for r in rows:
        print(f"{r['机构负责人']:<5}{r['Q4机构数']:>3}家  Q4={r['Q4获配(亿元)']:>9.4f} ({r['占Q4总额']:>5.2f}%)  "
              f"Q3={r['Q3获配(亿元)']:>9.4f} ({r['占Q3总额']:>5.2f}%)  增量={r['Q4较Q3增量(亿元)']:>+8.4f} ({r['Q4较Q3增速(%)']:>+7.2f}%)")
    print()
    print('未映射机构（Q4）：')
    for d in sorted([x for x in q4_detail if x['机构负责人'] == '未映射'], key=lambda x: -x['获配金额（亿元）']):
        print('  ', d['机构名称'], d['获配金额（亿元）'])
    (OUT / '结果.json').write_text(__import__('json').dumps({
        '汇总': rows,
        '吴沛智Q4机构明细': sorted([x for x in q4_detail if x['机构负责人'] == '吴沛智'], key=lambda x: -x['获配金额（亿元）']),
        '吴沛智Q3机构明细': sorted([x for x in q3_detail if x['机构负责人'] == '吴沛智'], key=lambda x: -x['获配金额（亿元）']),
        '未映射Q4': sorted([x for x in q4_detail if x['机构负责人'] == '未映射'], key=lambda x: -x['获配金额（亿元）']),
        '全部机构明细Q4': sorted(q4_detail, key=lambda x: (x['机构负责人'] == '未映射', x['机构负责人'], -x['获配金额（亿元）'])),
        '全部机构明细Q3': sorted(q3_detail, key=lambda x: (x['机构负责人'] == '未映射', x['机构负责人'], -x['获配金额（亿元）'])),
    }, ensure_ascii=False, indent=2, default=str), encoding='utf-8')


if __name__ == '__main__':
    main()
