"""把 Markdown 报告转为可独立打开、可打印的 HTML 版本。"""
from __future__ import annotations

import html
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent
SRC = OUT / '京东资产大盘分析报告.md'
DST = OUT / '京东资产大盘分析报告.html'


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
    return text


def split_table_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip('|').split('|')]


def convert(md: str) -> str:
    lines = md.splitlines()
    body = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        # headings
        m = re.match(r'^(#{1,3})\s+(.*)$', stripped)
        if m:
            level = len(m.group(1))
            body.append(f'<h{level}>{inline(m.group(2))}</h{level}>')
            i += 1
            continue
        # horizontal rule
        if stripped == '---':
            body.append('<hr>')
            i += 1
            continue
        # image
        m = re.match(r'^!\[(.*?)\]\((.*?)\)$', stripped)
        if m:
            alt, path = m.group(1), m.group(2)
            body.append(f'<figure><img src="{html.escape(path)}" alt="{html.escape(alt)}"><figcaption>{inline(alt)}</figcaption></figure>')
            i += 1
            continue
        # table
        if stripped.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:|-]+\|?$', lines[i + 1].strip()):
            headers = split_table_row(lines[i])
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append(split_table_row(lines[i]))
                i += 1
            thead = ''.join(f'<th>{inline(h)}</th>' for h in headers)
            tbody = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in row) + '</tr>' for row in rows)
            body.append(f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table></div>')
            continue
        # unordered list
        if stripped.startswith('- '):
            items = []
            while i < len(lines) and lines[i].strip().startswith('- '):
                items.append(f'<li>{inline(lines[i].strip()[2:])}</li>')
                i += 1
            body.append('<ul>' + ''.join(items) + '</ul>')
            continue
        # ordered list
        if re.match(r'^\d+\.\s+', stripped):
            items = []
            while i < len(lines) and re.match(r'^\d+\.\s+', lines[i].strip()):
                text = re.sub(r'^\d+\.\s+', '', lines[i].strip())
                items.append(f'<li>{inline(text)}</li>')
                i += 1
            body.append('<ol>' + ''.join(items) + '</ol>')
            continue
        # paragraph
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r'^(#{1,3}\s|\||- |\d+\.\s|!\[|---$)', lines[i].strip()):
            para.append(lines[i].strip())
            i += 1
        if para:
            body.append(f'<p>{inline(" ".join(para))}</p>')
        else:
            i += 1
    return '\n'.join(body)


CSS = '''
:root{--ink:#152b43;--muted:#5f7183;--line:#dfe7ef;--bg:#f4f7fa;--paper:#fff;--blue:#2f5d8a;--teal:#2a8c8c;--red:#c74b4b;--green:#1a8b6a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.75 "PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;letter-spacing:.01em}
.page{max-width:1120px;margin:26px auto 40px;background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:44px 54px 38px;box-shadow:0 10px 30px rgba(21,43,67,.06)}
h1{font-size:30px;line-height:1.35;margin:0 0 16px;letter-spacing:-.4px}
h2{font-size:21px;margin:38px 0 14px;padding-top:6px;border-top:1px solid var(--line)}
h3{font-size:17px;margin:24px 0 10px;color:#203c58}
p{margin:10px 0}
strong{color:#0e2338}
code{background:#f0f4f8;border-radius:4px;padding:1px 5px;font-size:12.5px;color:#35536f}
hr{border:0;border-top:1px solid var(--line);margin:30px 0}
ul,ol{margin:10px 0 14px;padding-left:24px}
li{margin:7px 0}
.table-wrap{overflow-x:auto;margin:14px 0 18px;border:1px solid var(--line);border-radius:10px}
table{width:100%;border-collapse:collapse;font-size:13px;line-height:1.5;background:#fff}
th{background:#eef4f9;color:#1d3a56;text-align:left;font-weight:600;padding:10px 11px;border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:9px 11px;border-bottom:1px solid #edf2f6;vertical-align:top}
tr:last-child td{border-bottom:0}
tbody tr:nth-child(even){background:#fafcfe}
figure{margin:18px 0 22px;padding:10px;border:1px solid var(--line);border-radius:10px;background:#fbfdff}
figure img{display:block;width:100%;height:auto;border-radius:6px}
figcaption{font-size:12px;color:var(--muted);margin-top:8px;padding:0 4px}
@media(max-width:760px){body{font-size:14px}.page{margin:0;border-radius:0;border:0;padding:22px 16px 28px}h1{font-size:23px}h2{font-size:19px}th,td{padding:8px 9px;font-size:12px}}
@media print{body{background:#fff}.page{box-shadow:none;border:0;max-width:none;margin:0;padding:0}h2{page-break-after:avoid}.table-wrap,figure{page-break-inside:avoid}}
'''


def main():
    content = convert(SRC.read_text(encoding='utf-8'))
    doc = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>京东资产大盘全景分析报告</title><style>{CSS}</style></head>
<body><main class="page">{content}</main></body></html>'''
    DST.write_text(doc, encoding='utf-8')
    print(DST)


if __name__ == '__main__':
    main()
