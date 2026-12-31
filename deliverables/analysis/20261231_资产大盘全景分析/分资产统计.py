"""按资产类别抽取全量分析数据，供分资产章节报告使用。"""
from __future__ import annotations
import json, sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import openpyxl

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from abs_common import normalize_investor_name

LEDGERS = {2025: ROOT/'deliverables/ledger/01_source/2025年ABS发行台账.xlsx',
           2026: ROOT/'deliverables/ledger/03_final/2026年ABS发行台账-1225-定稿.xlsx'}
RESULT = json.loads((OUT/'结果.json').read_text())
STD = {'上交所','深交所','银行间'}
GROUPS = ['金条','白条','白条取现','混发','企业主贷','京保贝保理','金采','京企贷','动产质押','融资租赁']


def group(asset):
    a = str(asset).replace(' ', '').strip()
    if '混发' in a: return '混发'
    if a in {'赊销白条','小贷白条','信托白条','白条非标'}: return '白条'
    if a in {'信托金条','小贷金条','金条非标','信托金条非标'}: return '金条'
    if a in {'白条取现','信托白取','白取非标','白条取现非标','白条取现非标（中保登）'}: return '白条取现'
    if a in {'信托企业主贷','小贷企业主贷','企业主贷','企业主贷非标'}: return '企业主贷'
    if a in {'京企贷','小贷京小贷','信托京小贷','采购融资','采购融资+小金采','小贷采购融资','采购融资非标','小金采'}: return '京企贷'
    if a in {'金采','金采非标'}: return '金采'
    if a == '保理': return '京保贝保理'
    if a in {'外部保理','外部保理非标'}: return '外部保理'
    if a in {'动产质押','动产非标'}: return '动产质押'
    if a in {'融资租赁','汽车融资租赁'}: return '融资租赁'
    return '其他'


def entity(name):
    n = normalize_investor_name(name)
    for prefix in ['万得基金','易方达基金','交银理财','民生理财','平安理财','平安资产','平安养老','建信信托','建信理财','建设银行','中信证券','中信建投','光大证券','兴业证券','广发证券','国开证券','国联民生','华福证券','粤财信托','广州银行','建信基金','东莞农商行','思达星汇','粤海资本','前海开源基金','华泰保兴基金','汇华理财','南海农商资管']:
        if n.startswith(prefix): return prefix
    if n == '华泰保兴基金': return n
    if n.startswith('建投'): return '中信建投'
    if n in ('广发资管','国联证券','国联资管','国联证券资管','国联民生投行','国联民生资管','国联证券自营'): return '国联民生'
    if n == '平安资管': return '平安资产'
    return n


def read_ledger(path):
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    ws = wb[wb.sheetnames[0]]
    it = ws.iter_rows(values_only=True)
    h = list(next(it)); ix = {v:i for i,v in enumerate(h) if v is not None}
    agg = {g: {'count': 0, 'scale': Decimal(0), 'venues': defaultdict(lambda: {'count':0,'scale':Decimal(0)}),
               'investors': defaultdict(Decimal), 'layers': defaultdict(Decimal), 'std': Decimal(0), 'nonstd': Decimal(0)}
           for g in GROUPS}
    seen = set()
    for row in it:
        name = str(row[ix['项目名称']] or '').strip()
        if not name: continue
        g = group(row[ix['资产类型']])
        if g not in agg: continue
        pkey = (name, str(row[ix['簿记时间']] or '')[:10], str(row[ix['规模']] or ''))
        if pkey not in seen:
            seen.add(pkey)
            agg[g]['count'] += 1
            sc = Decimal(str(row[ix['规模']] or 0))
            agg[g]['scale'] += sc
            venue = str(row[ix['发行场所']] or '').strip()
            agg[g]['venues'][venue]['count'] += 1
            agg[g]['venues'][venue]['scale'] += sc
            if venue in STD: agg[g]['std'] += sc
            else: agg[g]['nonstd'] += sc
        if isinstance(row[ix['认购份额']], (int,float)) and not isinstance(row[ix['认购份额']], bool):
            amt = Decimal(str(row[ix['认购份额']]))
            inst = entity(str(row[ix['认购机构']] or '').strip())
            agg[g]['investors'][inst] += amt
        layer = str(row[ix['分层情况']] or '').strip()
        if layer and layer != '-':
            agg[g]['layers'][layer] += Decimal(str(row[ix['规模']] or 0))
    return agg


def convert(v):
    if isinstance(v, Decimal): return float(v)
    if isinstance(v, dict): return {k:convert(x) for k,x in v.items()}
    if isinstance(v, list): return [convert(x) for x in v]
    return v


def main():
    by_year = {y: read_ledger(p) for y,p in LEDGERS.items()}
    out = {}
    for g in GROUPS:
        a25, a26 = by_year[2025][g], by_year[2026][g]
        def top(a, n=5):
            return [{'机构': k, '金额（亿元）': float(v)} for k,v in sorted(a['investors'].items(), key=lambda x:(-x[1],x[0]))[:n]]
        def venue(a):
            return {k:{'count':v['count'],'scale':float(v['scale'])} for k,v in sorted(a['venues'].items(), key=lambda x:-x[1]['scale'])}
        out[g] = {
            '2025': {'count':a25['count'],'scale':float(a25['scale']),'standard':float(a25['std']),'nonstandard':float(a25['nonstd']),
                     'venues':venue(a25),'top_investors':top(a25),'layer_labels':sorted(a25['layers'], key=lambda x:-a25['layers'][x])},
            '2026': {'count':a26['count'],'scale':float(a26['scale']),'standard':float(a26['std']),'nonstandard':float(a26['nonstd']),
                     'venues':venue(a26),'top_investors':top(a26),'layer_labels':sorted(a26['layers'], key=lambda x:-a26['layers'][x])},
        }
    # 底层余额与证券化
    u = RESULT['underlying']['selected']
    ab = RESULT['securitization']
    mapping = {'金条':'金条','白条':'白条','白条取现':'白条取现','混发':'混发'}
    out['_balances'] = {
        '2025-12': {g: u['2025-12']['assets'].get(k, {}).get('total') for g,k in mapping.items() if k in u['2025-12']['assets']},
        '2026-06': {g: u['2026-06']['assets'].get(k, {}).get('total') for g,k in mapping.items() if k in u['2026-06']['assets']},
        'channels_2026': {g: u['2026-06']['assets'][k]['parts'] for g,k in mapping.items() if k in u['2026-06']['assets']},
        'channels_2025': {g: u['2025-12']['assets'][k]['parts'] for g,k in mapping.items() if k in u['2025-12']['assets']},
        'abs_2026': RESULT['abs_balance']['latest']['groups'],
        'abs_2025': next(p for p in RESULT['abs_balance']['periods'] if p['date']=='2025-12-31')['groups'],
        'securitization': ab,
    }
    out['_pricing'] = RESULT['issuance']['pricing']
    out['_risk'] = RESULT['risk']
    (OUT/'分资产数据.json').write_text(json.dumps(convert(out), ensure_ascii=False, indent=2), encoding='utf-8')
    print('wrote 分资产数据.json')
    for g in GROUPS:
        print(g, out[g]['2025']['scale'], '->', out[g]['2026']['scale'], 'top26', [(x['机构'],x['金额（亿元）']) for x in out[g]['2026']['top_investors'][:3]])


if __name__ == '__main__':
    main()
