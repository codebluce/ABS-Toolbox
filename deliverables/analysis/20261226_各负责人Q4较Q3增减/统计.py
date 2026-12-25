# -*- coding: utf-8 -*-
"""各机构负责人 2026Q4 较 Q3 获配增量与增幅。

直接读取 20261224_吴沛智Q4投资规模_最新名单/按负责人汇总.csv（已按最新名单及人工确认归属重算）。
"""
import csv
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
SRC = OUT.parent / '20261224_吴沛智Q4投资规模_最新名单' / '按负责人汇总.csv'


def main():
    rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
    out = []
    for r in rows:
        out.append({
            '机构负责人': r['机构负责人'],
            'Q3机构数': int(r['Q3机构数']), 'Q4机构数': int(r['Q4机构数']),
            'Q3获配(亿元)': round(float(r['Q3获配(亿元)']), 3),
            'Q4获配(亿元)': round(float(r['Q4获配(亿元)']), 3),
            '增量(亿元)': round(float(r['Q4较Q3增量(亿元)']), 3),
            '增幅(%)': float(r['Q4较Q3增速(%)']),
        })
    with open(OUT / 'Q4较Q3增减.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    (OUT / '结果.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    for r in out:
        print(f"{r['机构负责人']:<5}Q3 {r['Q3获配(亿元)']:>8.3f} -> Q4 {r['Q4获配(亿元)']:>8.3f}  增量 {r['增量(亿元)']:>+8.3f}  增幅 {r['增幅(%)']:>+7.2f}%")


if __name__ == '__main__':
    main()
