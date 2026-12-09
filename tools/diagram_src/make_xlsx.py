# -*- coding: utf-8 -*-
"""生成 doc/测试数据表.xlsx（按 OOXML 规范直接写，无第三方依赖）"""
import os, csv, zipfile
from xml.sax.saxutils import escape

# ---------------- 数据 ----------------
def read_csv(p):
    with open(p, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))

IDX_HEAD = ["编号", "输出端", "参数", "指标要求", "实测结果", "判定", "备注"]
IDX_W = [10, 10, 16, 22, 34, 12, 46]

SQ_HEAD = ["参数", "方波 Uo1", "窄脉冲 Uo2"]
SQ_ROWS = [
    ["频率 f", "20.70 kHz", "20.70 kHz"],
    ["周期 T", "48.40 μs", "48.40 μs"],
    ["正占空比", "约 50%", "17.35%"],
    ["峰峰值 Vpp", "6.16 V（含过冲）", "6.60 V（含过冲）"],
    ["最大值 / 最小值", "5.44 V / −0.72 V", "5.40 V / −1.20 V"],
    ["上升时间 / 下降时间", "— / 100 ns", "400 ns / 400 ns"],
]
SQ_W = [24, 26, 26]

SN_HEAD = ["参数", "正弦（20.8 kHz）", "正弦（17.6 kHz）", "余弦（17.6 kHz）"]
SN_ROWS = [
    ["峰峰值 Vpp", "0.84 V", "1.76 V", "约 1.1 V"],
    ["最大值 / 最小值", "2.97 V / 2.40 V", "3.12 V / 1.36 V", "—"],
    ["直流电平", "2.69 V", "2.29 V", "2.4 V"],
    ["波形失真", "无明显失真", "无明显失真", "无明显失真"],
    ["相位差（相对正弦）", "—", "0°（基准）", "约 90°"],
]
SN_W = [24, 22, 22, 22]


def cell(ref, text, style):
    if text is None or str(text) == "":
        return '<c r="%s" s="%d"/>' % (ref, style)
    return ('<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
            % (ref, style, escape(str(text))))


def col(i):
    s, i = "", i + 1
    while i > 0:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def sheet(head, rows, widths, center_cols=(0,), row_h=30):
    out = []
    c = "".join(cell("%s1" % col(i), h, 1) for i, h in enumerate(head))
    out.append('<row r="1" ht="30" customHeight="1">%s</row>' % c)
    for ri, row in enumerate(rows, start=2):
        cells = [cell("%s%d" % (col(ci), ri), v, 3 if ci in center_cols else 2)
                 for ci, v in enumerate(row)]
        out.append('<row r="%d" ht="%d" customHeight="1">%s</row>' % (ri, row_h, "".join(cells)))
    cols = "".join('<col min="%d" max="%d" width="%d" customWidth="1"/>' % (i + 1, i + 1, w)
                   for i, w in enumerate(widths))
    n = len(rows) + 1
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<dimension ref="A1:%s%d"/>'
            '<sheetViews><sheetView%s workbookViewId="0">'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
            '</sheetView></sheetViews>'
            '<sheetFormatPr defaultRowHeight="16"/><cols>%s</cols><sheetData>%s</sheetData>'
            '<autoFilter ref="A1:%s%d"/></worksheet>'
            ) % (col(len(head) - 1), n, ' tabSelected="1"' if False else '',
                 cols, "".join(out), col(len(head) - 1), n)


STYLES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="2">
<font><sz val="10"/><name val="微软雅黑"/></font>
<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="微软雅黑"/></font>
</fonts>
<fills count="3">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E79"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/><diagonal/></border>
<border><left style="thin"><color rgb="FFBFBFBF"/></left><right style="thin"><color rgb="FFBFBFBF"/></right>
<top style="thin"><color rgb="FFBFBFBF"/></top><bottom style="thin"><color rgb="FFBFBFBF"/></bottom><diagonal/></border>
</borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="4">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>'''

CT = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/worksheets/sheet3.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>'''

RELS = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>'''

WB = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
<sheets>
<sheet name="指标对照" sheetId="1" r:id="rId1"/>
<sheet name="方波与窄脉冲" sheetId="2" r:id="rId2"/>
<sheet name="正弦与余弦" sheetId="3" r:id="rId3"/>
</sheets></workbook>'''

WB_RELS = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet3.xml"/>
<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>'''

rows = read_csv("test/measurements.csv")
idx = [r[1:] for r in rows[1:]]        # 去掉"编号"列? 保留：csv 第0列是编号

# csv 列为 编号,输出端,参数,指标要求,实测结果,判定,备注  → 直接用
idx_rows = rows[1:]

out = "doc/测试数据表.xlsx"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", CT)
    z.writestr("_rels/.rels", RELS)
    z.writestr("xl/workbook.xml", WB)
    z.writestr("xl/_rels/workbook.xml.rels", WB_RELS)
    z.writestr("xl/styles.xml", STYLES)
    z.writestr("xl/worksheets/sheet1.xml", sheet(IDX_HEAD, idx_rows, IDX_W, center_cols=(0, 1, 5), row_h=42))
    z.writestr("xl/worksheets/sheet2.xml", sheet(SQ_HEAD, SQ_ROWS, SQ_W))
    z.writestr("xl/worksheets/sheet3.xml", sheet(SN_HEAD, SN_ROWS, SN_W))

print("written:", out, len(idx_rows), "项指标")
