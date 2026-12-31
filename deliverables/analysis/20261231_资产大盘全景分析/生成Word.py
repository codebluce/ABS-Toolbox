"""将总报告与按资产类型分章报告转换为排版完成的 Word 文档。"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

OUT = Path(__file__).resolve().parent

INK = '152B43'
MUTED = '6C7C8D'
BLUE = '2F5D8A'
HEADER_BG = 'EAF1F8'
ZEBRA_BG = 'F7FAFC'
GRID = 'DCE5EE'


def set_cell_shading(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn('w:shd'))
    if shd is None:
        shd = OxmlElement('w:shd')
        tcPr.append(shd)
    shd.set(qn('w:fill'), color)


def set_cell_margins(cell, top=60, start=80, bottom=60, end=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = tcPr.find(qn('w:tcMar'))
    if tcMar is None:
        tcMar = OxmlElement('w:tcMar')
        tcPr.append(tcMar)
    for tag, val in [('w:top', top), ('w:start', start), ('w:bottom', bottom), ('w:end', end)]:
        node = tcMar.find(qn(tag))
        if node is None:
            node = OxmlElement(tag)
            tcMar.append(node)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')


def set_run_font(run, name='微软雅黑', size=10.5, bold=False, color=INK):
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def set_paragraph_spacing(p, before=0, after=5, line=1.35):
    fmt = p.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line


def add_mixed_runs(p, text, size=10.5, color=INK):
    # parse **bold**
    parts = re.split(r'(\*\*.*?\*\*)', text)
    for part in parts:
        if not part:
            continue
        bold = part.startswith('**') and part.endswith('**')
        content = part[2:-2] if bold else part
        content = content.replace('`', '')
        run = p.add_run(content)
        set_run_font(run, size=size, bold=bold, color=color)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    set_run_font(run, size=8, color=MUTED)
    fldChar1 = OxmlElement('w:fldChar'); fldChar1.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve'); instr.text = ' PAGE '
    fldChar2 = OxmlElement('w:fldChar'); fldChar2.set(qn('w:fldCharType'), 'end')
    run._r.append(fldChar1); run._r.append(instr); run._r.append(fldChar2)


def add_header_footer(doc, title):
    for section in doc.sections:
        header = section.header.paragraphs[0]
        header.text = ''
        run = header.add_run(title)
        set_run_font(run, size=8, color=MUTED)
        header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        footer = section.footer.paragraphs[0]
        footer.text = '数据来源：发行台账、ABS 综合看板、交银理财资产表  |  '
        add_page_number(footer)


def toc_description(heading, chapter_report):
    if not chapter_report:
        mapping = {
            '一、': '八条核心结论与全盘数字',
            '二、': '资产简介（≤100字）与关键要素',
            '三、': '存量结构、余额趋势与日度大盘',
            '四、': '资金渠道分布、变化与头部机构',
            '五、': '发行规模、标准化/非标、分层与ABS存量',
            '六、': '发行场所结构、资产×场所矩阵与系列映射',
            '七、': '动态池、静态池与vintage曲线',
            '八、': 'ALL-IN成本与认购倍数',
            '九、': '资产维度评分表与关注点',
            '十、': '口径、来源和限制',
        }
        for k, v in mapping.items():
            if heading.startswith(k):
                return v
        return '分析内容'
    if heading.startswith('一、'):
        return '全盘资产总览、总判断与阅读口径'
    if heading.startswith('十二、'):
        return '跨资产规模、发行、定价与风险对比'
    if heading.startswith('十三、'):
        return '口径、来源和数据限制'
    return '资产画像、余额渠道、发行分层、证券化、定价、投资人与风险'


def add_toc_table(doc, headings, chapter_report):
    rows = [[h, toc_description(h, chapter_report)] for h in headings]
    add_table(doc, ['章节', '阅读要点'], rows)


def add_cover(doc, title, meta, subtitle):
    for _ in range(2):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(subtitle); set_run_font(r, size=11, bold=True, color=BLUE)
    p.paragraph_format.space_after = Pt(18)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title); set_run_font(r, size=27, bold=True, color=INK)
    p.paragraph_format.space_after = Pt(22)
    for line in meta:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(line); set_run_font(r, size=10, color=MUTED)
        p.paragraph_format.space_after = Pt(6)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(24)
    r = p.add_run('内部使用 · 2026 年 12 月'); set_run_font(r, size=9, color=MUTED)


def add_heading(doc, text, level, page_break=False):
    p = doc.add_paragraph(style=f'Heading {level}')
    if page_break:
        p.paragraph_format.page_break_before = True
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(7 if level == 1 else 5)
    size = 18 if level == 1 else 14 if level == 2 else 11.5
    run = p.add_run(text)
    set_run_font(run, size=size, bold=True, color=INK if level > 1 else '17395E')
    if level == 1:
        # bottom rule
        pPr = p._p.get_or_add_pPr()
        pBdr = OxmlElement('w:pBdr')
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single'); bottom.set(qn('w:sz'), '8')
        bottom.set(qn('w:space'), '4'); bottom.set(qn('w:color'), 'B8C9DA')
        pBdr.append(bottom); pPr.append(pBdr)
    return p


def add_paragraph(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_paragraph_spacing(p, before=2, after=5, line=1.42)
    add_mixed_runs(p, text)
    return p


def add_list(doc, lines, ordered=False):
    for i, line in enumerate(lines, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.35)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.35
        prefix = f'{i}. ' if ordered else '• '
        r = p.add_run(prefix)
        set_run_font(r, size=10.5, color=BLUE if not ordered else INK, bold=not ordered)
        add_mixed_runs(p, line)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    table.style = 'Table Grid'
    ncols = len(headers)
    fs = 8.0 if ncols >= 7 else 8.4 if ncols == 6 else 8.8 if ncols == 5 else 9.3 if ncols == 4 else 9.6
    # header
    hdr_cells = table.rows[0].cells
    trPr = table.rows[0]._tr.get_or_add_trPr()
    tblHeader = OxmlElement('w:tblHeader'); tblHeader.set(qn('w:val'), 'true'); trPr.append(tblHeader)
    for i, h in enumerate(headers):
        cell = hdr_cells[i]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell, HEADER_BG)
        set_cell_margins(cell)
        p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h.strip())
        set_run_font(r, size=fs, bold=True, color='1D3A56')
    # body
    for ridx, row in enumerate(rows):
        cells = table.add_row().cells
        for i in range(ncols):
            val = row[i] if i < len(row) else ''
            cell = cells[i]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            if ridx % 2 == 1:
                set_cell_shading(cell, ZEBRA_BG)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if re.match(r'^[+-]?[\d,.%]+(?:亿元|亿|pp|bp)?$', val.strip()) else WD_ALIGN_PARAGRAPH.LEFT
            add_mixed_runs(p, val, size=fs, color=INK)
    # borders
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:val'), 'single'); el.set(qn('w:sz'), '4'); el.set(qn('w:space'), '0'); el.set(qn('w:color'), GRID)
        borders.append(el)
    tblPr.append(borders)
    # spacing paragraph after
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(4)
    return table


def add_image(doc, path, alt):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(5); p.paragraph_format.space_after = Pt(2)
    run = p.add_run()
    run.add_picture(str(path), width=Inches(6.35))
    cap = doc.add_paragraph(); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(8)
    r = cap.add_run(alt); set_run_font(r, size=8.5, color=MUTED)


def parse_markdown(md_path: Path, doc: Document, chapter_breaks=False):
    lines = md_path.read_text(encoding='utf-8').splitlines()
    i = 0
    first_h1 = None
    meta = []
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1; continue
        if s.startswith('# '):
            first_h1 = s[2:].strip()
            i += 1
            # collect meta paragraphs until blank or heading
            while i < len(lines):
                nxt = lines[i].strip()
                if not nxt:
                    break
                if nxt.startswith('**数据截至**'):
                    meta.append(re.sub(r'\*\*', '', nxt))
                    i += 1
                else:
                    break
            break
        i += 1
    return first_h1, meta, i


def build_docx(md_path: Path, out_path: Path, subtitle: str, chapter_breaks=False):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.8); sec.bottom_margin = Cm(1.75)
    sec.left_margin = Cm(1.8); sec.right_margin = Cm(1.7)
    sec.header_distance = Cm(0.75); sec.footer_distance = Cm(0.8)

    # Normal style
    normal = doc.styles['Normal']
    normal.font.name = '微软雅黑'
    normal._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    normal.font.size = Pt(10.5)

    lines = md_path.read_text(encoding='utf-8').splitlines()
    title = next(l[2:].strip() for l in lines if l.startswith('# '))
    meta = [re.sub(r'\*\*', '', l.strip()) for l in lines[:8] if l.strip().startswith('**数据截至**')]
    add_cover(doc, title, meta, subtitle)
    add_header_footer(doc, title)

    # TOC page
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.page_break_before = True
    r = p.add_run('目录'); set_run_font(r, size=16, bold=True, color=INK)
    p.paragraph_format.space_after = Pt(12)
    headings = [re.sub(r'^#{2,3}\s+', '', l.strip()) for l in lines if re.match(r'^#{2}\s+', l.strip())]
    add_toc_table(doc, headings, chapter_breaks)

    # body: skip H1 and first meta paragraph
    i = 0
    skipped_title = False
    skipped_meta = False
    first_body = True
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1; continue
        if s.startswith('# ') and not skipped_title:
            skipped_title = True; i += 1; continue
        if not skipped_meta and s.startswith('**数据截至**'):
            skipped_meta = True; i += 1; continue
        if s == '---':
            i += 1; continue
        # heading
        m = re.match(r'^(#{2,3})\s+(.*)$', s)
        if m:
            level = len(m.group(1)) - 1  # ## -> 1, ### -> 2
            text = m.group(2).strip()
            pb = False
            if first_body:
                pb = True
                first_body = False
            elif chapter_breaks and level == 1:
                # new page for each asset chapter and cross-asset chapter
                if re.match(r'^(二|三|四|五|六|七|八|九|十|十一)、', text):
                    pb = True
            add_heading(doc, text, level, page_break=pb)
            i += 1; continue
        # image
        m = re.match(r'^!\[(.*?)\]\((.*?)\)$', s)
        if m:
            alt, path = m.group(1), m.group(2)
            image_path = (md_path.parent / path).resolve()
            if image_path.exists():
                add_image(doc, image_path, alt)
            i += 1; continue
        # table
        if s.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:|-]+\|?$', lines[i+1].strip()):
            headers = [c.strip() for c in s.strip('|').split('|')]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            add_table(doc, headers, rows)
            continue
        # unordered list
        if s.startswith('- '):
            items = []
            while i < len(lines) and lines[i].strip().startswith('- '):
                items.append(lines[i].strip()[2:])
                i += 1
            add_list(doc, items, ordered=False)
            continue
        # ordered list
        if re.match(r'^\d+\.\s+', s):
            items = []
            while i < len(lines) and re.match(r'^\d+\.\s+', lines[i].strip()):
                items.append(re.sub(r'^\d+\.\s+', '', lines[i].strip()))
                i += 1
            add_list(doc, items, ordered=True)
            continue
        # paragraph
        para = add_paragraph(doc, s)
        if first_body:
            para.paragraph_format.page_break_before = True
            first_body = False
        i += 1

    doc.save(out_path)
    return doc


def main():
    tasks = [
        (OUT / '京东资产大盘分析报告.md', OUT / '京东资产大盘分析报告.docx', '完整分析报告'),
        (OUT / '京东资产大盘分析报告_按资产类型分章.md', OUT / '京东资产大盘分析报告_按资产类型分章.docx', '资产类型分章报告'),
    ]
    for md, out, subtitle in tasks:
        build_docx(md, out, subtitle, chapter_breaks=('分章' in out.name))
        print(out)


if __name__ == '__main__':
    main()
