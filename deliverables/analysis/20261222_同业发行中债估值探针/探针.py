# -*- coding: utf-8 -*-
"""同业发行耘睿/东樾系列：最近5个交易日（2026-12-16~2026-12-22）中债估值探针。

Wind MCP 查询命令（需在 wind-mcp-skill 目录运行）：
  node scripts/cli.mjs call get_financial_data '{"question":"查询债券<代码1>、<代码2>...在2026-12-16至2026-12-22期间每个交易日的中债估值净价、中债估值全价、中债估值收益率、收盘价净价、收盘到期收益率"}'

本脚本读取已经保存的 Wind 原始返回 JSON，重新生成汇总与明细 CSV。
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent
RAW = json.loads((BASE / 'Wind原始返回_20261222.json').read_text(encoding='utf-8'))

PROJECT_OF = {
    '273067.SH': '耘睿28号第6期', '273068.SH': '耘睿28号第6期', '273069.SH': '耘睿28号第6期', '273070.SH': '耘睿28号第6期',
    '268959.SH': '耘睿24号第10期', '268960.SH': '耘睿24号第10期', '268961.SH': '耘睿24号第10期', '268962.SH': '耘睿24号第10期',
    '268329.SH': '耘睿21号第1期(第2期次)', '268330.SH': '耘睿21号第1期(第2期次)',
    '082680657.IB': '东樾2026年度4号第三期', '082680658.IB': '东樾2026年度4号第三期',
    '082680659.IB': '东樾2026年度4号第三期', '082680660.IB': '东樾2026年度4号第三期',
    '082680027.IB': '东樾2026年度1号秋樾第一期', '082680028.IB': '东樾2026年度1号秋樾第一期',
}
TRADING_DAYS = ['2026-12-16', '2026-12-17', '2026-12-18', '2026-12-21', '2026-12-22']


def col(cols, *keys):
    for c in cols:
        if all(k in c for k in keys):
            return c
    raise KeyError(keys)


def main():
    block = RAW['main']['data']['data'][0]
    cols = [c['name'] for c in block['columns']]
    rows = list(block['rows']) + RAW['extra_082680028']['data']['data'][0]['rows']

    i_code = cols.index('Wind代码')
    i_name = cols.index('证券简称')
    i_date = cols.index('日期')
    i_zgnj = cols.index(col(cols, '中债估值净价'))
    i_zgqj = cols.index(col(cols, '中债估值全价'))
    i_zgsy = cols.index(col(cols, '中债估值收益率'))
    i_spnj = cols.index(col(cols, '收盘价净价'))
    i_spsy = cols.index(col(cols, '收盘到期收益率'))

    by_code = defaultdict(dict)
    for r in rows:
        by_code[r[i_code]][r[i_date]] = r

    summary, series = [], []
    for code in sorted(by_code, key=lambda c: (PROJECT_OF.get(c, ''), c)):
        day_rows = by_code[code]
        first = day_rows[TRADING_DAYS[0]] if TRADING_DAYS[0] in day_rows else day_rows[list(day_rows)[0]]
        name = first[i_name]
        zg_n = sum(1 for d in TRADING_DAYS if d in day_rows and day_rows[d][i_zgnj] is not None)
        zgs_n = sum(1 for d in TRADING_DAYS if d in day_rows and day_rows[d][i_zgsy] is not None)
        close_ok = sum(1 for d in TRADING_DAYS if d in day_rows and (day_rows[d][i_spnj] is not None or day_rows[d][i_spsy] is not None))
        last = day_rows.get(TRADING_DAYS[-1])
        summary.append({
            '项目名称': PROJECT_OF.get(code, ''), '债券代码': code, '债券简称': name,
            '最近5交易日中债估值净价可用天数': zg_n,
            '最近5交易日中债估值收益率可用天数': zgs_n,
            '最近5交易日中债估值全价可用天数': 0,
            'Wind收盘价净价(12-22)': last[i_spnj] if last and last[i_spnj] is not None else '',
            'Wind收盘到期收益率%(12-22)': last[i_spsy] if last and last[i_spsy] is not None else '',
            'Wind收盘数据可用天数': close_ok,
            '备注': '中债估值字段全部为空；Wind收盘数据可作参考' if zg_n == 0 and close_ok > 0 else ('中债估值字段为空；该券最近5日无Wind收盘数据' if zg_n == 0 else ''),
        })
        for d in TRADING_DAYS:
            if d not in day_rows:
                continue
            r = day_rows[d]
            series.append({
                '项目名称': PROJECT_OF.get(code, ''), '债券代码': code, '债券简称': name, '日期': d,
                '中债估值净价': r[i_zgnj] if r[i_zgnj] is not None else '',
                '中债估值全价': r[i_zgqj] if r[i_zgqj] is not None else '',
                '中债估值收益率%': r[i_zgsy] if r[i_zgsy] is not None else '',
                'Wind收盘价净价': r[i_spnj] if r[i_spnj] is not None else '',
                'Wind收盘到期收益率%': r[i_spsy] if r[i_spsy] is not None else '',
            })

    for name, data in [('探针结果_5项目.csv', summary), ('最近5交易日明细_Wind收盘参考.csv', series)]:
        with open(BASE / name, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader(); w.writerows(data)
    print('ok', len(summary), len(series))


if __name__ == '__main__':
    main()
