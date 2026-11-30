"""Independent readback of the fictional source documents and all three recorded runs."""
import hashlib
import json
from pathlib import Path
from openpyxl import load_workbook
from pypdf import PdfReader

KIT = Path(__file__).resolve().parents[1]

def read(path):
    return json.loads(path.read_text())

def worksheet(path, name, formulas=False):
    book = load_workbook(path, read_only=True, data_only=not formulas)
    try:
        return list(book[name].values)
    finally:
        book.close()

def pdf_text(path):
    return ' '.join(PdfReader(path).pages[0].extract_text().split())

def inspect(sample, controls):
    result = []
    def check(name, condition):
        result.append({'name': name, 'passed': bool(condition)})
    raw = sample / 'inputs'
    run = sample / 'outputs/month-end'
    report = read(run / 'report.json')
    daily = report['readings']['daily']
    check('日報写真を目視した4行の部屋・作業・数量・単位、11/24完了と一致',
          [(r['room'],r['item'],r['qty'],r['unit']) for r in daily] ==
          [('101','混合栓交換',1,'台'),('201','混合栓交換',1,'台'),('201','止水栓交換',2,'個'),('203','排水トラップ交換',1,'組')]
          and all(r['date']=='2026/11/24' and r['done'] for r in daily))
    estimate, order, issued = (pdf_text(raw / p) for p in ('estimate.pdf','order-02.pdf','issued.pdf'))
    check('見積M-1103は101号室の材料・交換施工に限る',
          '見積 M-1103' in estimate and '101 混合栓交換 1 台 16,500' in estimate and '201' not in estimate)
    check('追加注文書2号の別途合意・部屋別3行・税別小計を再読',
          all(x in order for x in ['SK-02','別途代金','1 201 混合栓交換 1 台 18,000 18,000',
             '2 202 混合栓交換 1 台 18,000 18,000','3 203 排水トラップ交換 1 組 6,800 6,800','税別小計 42,800 円'])
          and '止水栓' not in order)
    check('発行控H-1126は1通・202号室の1行', 'H-1126' in issued and '1通' in issued and
          '202 混合栓交換 1 台 18,000' in issued and '201' not in issued)
    draft = worksheet(raw / 'draft.xlsx','11月請求')
    check('下書きは203号室のみ、G8と小計G15とも6,800円',
          draft[7][1:8] == ('203','排水トラップ交換',1,'組',6800,6800,'SK-02') and
          all(r[1] is None for r in draft[8:14]) and draft[14][6]==6800)
    book = worksheet(run / 'transfer.xlsx','転記明細')
    check('転記列8つが入力中のExcelと同じ順序', book[2]==draft[6])
    check('転記明細は201号室1行、数量×単価と計算済み小計が一致',
          book[3] == ('2026/11/24','201','混合栓交換',1,'台',18000,18000,'SK-02') and
          len([r for r in book[3:] if r[0]])==1 and book[3][3]*book[3][5]==book[3][6]==book[-1][6]==report['total'])
    check('転記金額と小計がExcelの数式を保持',
          worksheet(run/'transfer.xlsx','転記明細',True)[3][6]=='=D4*F4' and
          worksheet(run/'transfer.xlsx','転記明細',True)[-1][6]=='=SUM(G4:G4)')
    audit = worksheet(run/'transfer.xlsx','照合控え')[3:]
    check('照合控えの5項目に各判定と全ての原票の照合位置',
          {(r[0],r[1]):r[4] for r in audit}=={('201','混合栓交換'):'転記候補',('201','止水栓交換'):'職長確認',
          ('101','混合栓交換'):'当初工事内',('202','混合栓交換'):'発行済み',('203','排水トラップ交換'):'下書き入力済み'}
          and all(all(p.name in r[6] for p in raw.iterdir()) for r in audit))
    memo=(run/'foreman.txt').read_text()
    check('職長の問いは完了記載と追加注文の欠落を示し、内包か別途の合意記録かを尋ねる',
          all(word in memo for word in ['桜館','201号室','止水栓交換','2個','daily.png','order-02.pdf','混合栓交換','含みますか','合意','書類番号と行']))
    def held(r):
        return next(x for x in r['results'] if x['room']=='201' and x['item']=='止水栓交換')
    check('止水栓の単価・金額は空欄、42,800円の追加注文が候補・既発行・入力済みに分解',
          held(report)['price'] is held(report)['amount'] is None and report['total']+18000+draft[14][6]==42800)
    for variant, file, state in [('issued','issued.pdf','発行済み'),('draft','draft.xlsx','下書き入力済み')]:
        control=read(sample/f'records/control-{variant}.json')
        f=controls/file
        check('対照原票を再読・ハッシュを実行控えと照合　'+state,
              hashlib.sha256(f.read_bytes()).hexdigest()==control['input_sha256']['inputs/'+file] and
              ('2 201 混合栓交換 1 台 18,000 18,000' in pdf_text(f) if variant=='issued'
               else worksheet(f,'11月請求')[8][1:]==('201','混合栓交換',1,'台',18000,18000,'SK-02')))
        check('201号室の対象行だけ既計上へ、止水栓の金額は空欄、候補は0円　'+state,
              any(x['room']=='201' and x['item']=='混合栓交換' and x['state']==state for x in control['results'])
              and not any(x['state']=='転記候補' for x in control['results']) and control['total']==0
              and held(control)['state']=='職長確認' and held(control)['price'] is held(control)['amount'] is None)
    replay=read(sample/'records/reread.json')
    check('日報4行を2度読んでも1行18,000円、同名再実行は成果を維持',
          replay['same_run_refused'] and replay['results_identical'] and replay['total']==report['total']
          and replay['daily_rows_supplied']==8 and replay['daily_rows_after']==4)
    return result

if __name__=='__main__':
    checks=inspect(KIT/'sample/plumbing-billing',KIT/'docs/validation/plumbing-billing/controls')
    print(json.dumps(checks,ensure_ascii=False,indent=2))
    raise SystemExit(0 if all(x['passed'] for x in checks) else 1)
