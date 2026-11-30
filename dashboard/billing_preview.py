"""Readable views of the registered billing forms. Raw downloads retain their original bytes."""
from html import escape
from io import BytesIO
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile
import re

MAIN = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
CSS = """
*{box-sizing:border-box}body{margin:0;color:#193833;background:#f4f6f4;font:16px/1.65 system-ui,sans-serif}
main{max-width:1180px;margin:auto;padding:clamp(16px,4vw,52px)}header{border-bottom:2px solid #286456;padding-bottom:14px}
a{color:#165d50;text-underline-offset:.2em}h1{margin:.35em 0;font-size:clamp(23px,4vw,36px)}h2{margin:0 0 .7em;font-size:21px}
section{padding:clamp(14px,2.4vw,28px);margin:20px 0;background:white;border:1px solid #c7d8d3;border-radius:7px}
table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:8px;border-bottom:1px solid #d6e2df;white-space:pre-line;overflow-wrap:anywhere}
th{background:#e0ece7;white-space:nowrap}td.num{font-variant-numeric:tabular-nums;text-align:right}
.total{font-size:1.15rem;font-weight:700;text-align:right;margin-bottom:0}pre{font:inherit;white-space:pre-wrap;overflow-wrap:anywhere}
@media(max-width:740px){table,tbody,tr,td{display:block}thead{position:absolute;clip-path:inset(50%);height:1px;width:1px;overflow:hidden}
tr{border-top:2px solid #74988d;padding:8px 0}td,td.num{display:grid;grid-template-columns:6em minmax(0,1fr);gap:8px;text-align:left;padding:5px 0}
td:before{content:attr(data-col);color:#48635b;font-size:.9rem}}
@media print{body{background:white}main{padding:0}a{display:none}section{break-inside:avoid}}
"""

def page(title, download, sections):
    return (f'<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{escape(title)}</title><style>{CSS}</style><main><header><h1>{escape(title)}</h1>'
            f'<a href="{escape(download,quote=True)}" download>原本をダウンロード</a></header>{sections}</main></html>').encode()

def text_nodes(el):
    return ''.join(node.text or '' for node in el.iter(MAIN+'t'))

def workbook_sheets(body):
    with ZipFile(BytesIO(body)) as archive:
        if sum(i.file_size for i in archive.infolist()) > 8_000_000:
            raise ValueError('プレビューできる帳票のサイズを超えています。')
        def xml(name):
            return ET.fromstring(archive.read(name))
        strings = [text_nodes(x) for x in xml('xl/sharedStrings.xml')] if 'xl/sharedStrings.xml' in archive.namelist() else []
        targets = {x.get('Id'): x.get('Target') for x in xml('xl/_rels/workbook.xml.rels')}
        for sheet in xml('xl/workbook.xml').iter(MAIN+'sheet'):
            target = targets[sheet.get(REL+'id')]
            source = target.lstrip('/') if target.startswith('/') else 'xl/'+target
            if '..' in PurePosixPath(source).parts or not source.startswith('xl/worksheets/'):
                raise ValueError('参照先のシートを確認できません。')
            rows = []
            for row in xml(source).iter(MAIN+'row'):
                cells = {}
                for c in row.findall(MAIN+'c'):
                    address = re.fullmatch(r'([A-Z]+)[1-9][0-9]*',c.get('r',''))
                    if not address or len(address[1]) != 1:
                        raise ValueError('帳票の列を確認できません。')
                    val = c.findtext(MAIN+'v') or ''
                    if c.get('t') == 's':
                        val = strings[int(val)]
                    elif c.get('t') == 'inlineStr':
                        val = text_nodes(c)
                    cells[ord(address[1])-ord('A')] = val
                if any(cells.values()):
                    rows.append([cells.get(i,'') for i in range(max(cells)+1)])
            yield sheet.get('name'), rows

def workbook_html(body):
    sections = []
    try:
        for name, rows in workbook_sheets(body):
            header = next(i for i,r in enumerate(rows) if r[0] in ('作業日','部屋') and '工事項目' in r)
            columns = rows[header]
            notes = [v for r in rows[:header] for v in r if v and v!=name]
            table = '<thead><tr>'+''.join('<th scope="col">'+escape(c)+'</th>' for c in columns)+'</tr></thead>'
            details, totals = [], []
            for r in rows[header+1:]:
                if not r[0] and any('小計' in v for v in r):
                    totals.append('　'.join(format(int(v),',')+' 円' if v.isdigit() else v for v in r if v)); continue
                cells=[]
                for i,col in enumerate(columns):
                    v=r[i] if i<len(r) else ''
                    numeric=col in ('税別単価','税別金額','数量')
                    if numeric and v.isdigit(): v=format(int(v),',')
                    cells.append(f'<td class="{"num" if numeric else "value"}" data-col="{escape(col,quote=True)}">{escape(v)}</td>')
                details.append('<tr>'+''.join(cells)+'</tr>')
            rendered = '<table>'+table+'<tbody>'+''.join(details)+'</tbody></table>' if details else '<p>転記する明細はありません。</p>'
            sections.append('<section><h2>'+escape(name)+'</h2>'+''.join('<p>'+escape(v)+'</p>' for v in notes)+rendered+
                            ''.join('<p class="total">'+escape(v)+'</p>' for v in totals)+'</section>')
    except (BadZipFile, ET.ParseError, KeyError, IndexError, StopIteration) as exc:
        raise ValueError('登録された請求Excelを表示できません。') from exc
    return ''.join(sections)

def preview(body, filename, label, download):
    if filename.endswith('.xlsx'):
        sections = workbook_html(body)
    else:
        sections = '<section><pre>'+escape(body.decode('utf-8'))+'</pre></section>'
    return page(label, download, sections)
