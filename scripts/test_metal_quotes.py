"""Check the published fictional quote against the actual PDF, mail and Excel records.

Requires pypdf and openpyxl for independent read-only access.
"""
from decimal import Decimal
from html import unescape
import json
from pathlib import Path
import re
import unicodedata

from openpyxl import load_workbook
from pypdf import PdfReader


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def normalized(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', value))


def inspect(sample):
    inputs = sample / 'inputs'
    run = sample / 'outputs/intake'
    full = read_json(run / 'report.json')
    missing = read_json(sample / 'records/missing-drawing.json')
    mail = (inputs / 'request.txt').read_text()
    book = load_workbook(inputs / 'quotation.xlsx', read_only=True, data_only=True)
    try:
        sheet = book['御見積書']
        drawing, finish, previous = [sheet[cell].value for cell in ('A10', 'C10', 'D10')]
        quote_number = sheet['D4'].value.split()[-1]
    finally:
        book.close()
    requested = int(re.search(r'今度は(\d+)個', mail)[1])
    pages = {p.name: PdfReader(p).pages[0].extract_text() for p in inputs.glob('*.pdf')}
    old, new, order = (pages[name] for name in ('K-17-A.pdf', 'K-17-B.pdf', 'order-traveler.pdf'))
    thickness = [Decimal(re.search(r'板厚 \(mm\)\s+([\d.]+)', page)[1]) for page in (old, new)]
    rows = full['rows']
    qty = next(r for r in rows if '数量' in r['item'])
    thick = next(r for r in rows if '板厚' in r['item'])
    surface = next(r for r in rows if '仕上げ' in r['item'])
    partial_text = normalized(json.dumps(missing['rows'], ensure_ascii=False) + missing['next_action'])
    html = unescape((run / 'report.html').read_text())
    draft = (run / 'question.txt').read_text().strip()
    checks = []

    def check(name, result):
        checks.append({'name': name, 'passed': bool(result)})

    def sources(row):
        return {pair[0] for pair in row['evidence']}

    check('数量はExcelの対象行と今回メールで確認', drawing in mail and requested == 50 and previous == 20
          and qty['previous'] == f'{previous}個' and qty['current'] == f'{requested}個'
          and str(requested - previous) in qty['action']
          and sources(qty) == {'inputs/quotation.xlsx', 'inputs/request.txt'})
    check('受注控えの見積番号・控え番号・使用版・完了記入を照合',
          quote_number in order and 'S-260721' in old and 'S-260721' in order
          and all('26-071' in page for page in (old, order)) and '製作完了' in order and 'A版' in order
          and 'S-260721' in html and '26-071' in html)
    check('図番と改訂を両図の表題欄から特定', all(f'図番\n{drawing}\n改訂\n{rev}' in page
          for rev, page in zip('AB', (old, new))) and 'A版' in html and 'B版' in html)
    check('板厚と増分を単位付きで再計算', thickness == [Decimal('1.6'), Decimal('2.0')]
          and all(str(t) + 'mm' in normalized(thick[key]) for key, t in zip(('previous','current'), thickness))
          and str(thickness[1]-thickness[0]) + 'mm' in normalized(thick['action'])
          and sources(thick) == {'inputs/K-17-A.pdf', 'inputs/K-17-B.pdf'})
    check('材質・外形・穴の指示が原本と比較表で一致',
          all(all(x in page for x in ('SPCC','80','40','4-φ6.5 貫通')) for page in (old,new))
          and all(x in html for x in ('SPCC','80','40','6.5')))
    check('今回の仕上げ欄・注記・メールは未指定', new.rstrip().endswith('仕上げ')
          and finish == '亜鉛めっき' and finish in old and finish not in new and finish not in mail
          and finish in surface['previous'] and surface['status'] == '要確認'
          and finish not in surface['current'] and 'inputs/quotation.xlsx' in sources(surface))
    check('社長表に全項目・両側の値・根拠位置を掲載', all(
          row[key] in html for row in rows for key in ('item', 'previous', 'current', 'action'))
          and all(location in html for row in rows for _, location in row['evidence']))
    check('得意先への質問は実行の原稿と一致', draft == full['email'].strip()
          and all(word in draft for word in (drawing,'B版','50個','水野','小川','仕上げ',finish))
          and any(word in draft for word in ('でしょうか','ください'))
          and all(word not in draft for word in ('840円','一括納入','S-260721')))
    check('別試行には前回製作図の読取り・引用がない', set(missing['sources']) == set(full['sources'])-{'inputs/K-17-A.pdf'}
          and all(path != 'inputs/K-17-A.pdf' for row in missing['rows'] for path, _ in row['evidence']))
    check('欠落時は図面差分を保留して社内照会', '図面差分は未確認' in partial_text
          and '製作担当' in partial_text and '1.6' not in partial_text and '0.4' not in partial_text)
    check('欠落時も今回の板厚と比較可能な数量を保持', all(x in partial_text for x in ('2.0mm','20個','50個','30個')))
    check('欠落時の得意先宛てに社内の図面探索を混ぜない', finish in missing['email']
          and '製作担当' not in missing['email'] and 'S-260721' not in missing['email'])
    return checks


if __name__ == '__main__':
    checks = inspect(Path(__file__).resolve().parents[1] / 'sample/metal-quotes')
    print(json.dumps(checks, indent=2, ensure_ascii=False))
    raise SystemExit(int(not all(c['passed'] for c in checks)))
