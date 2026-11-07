"""今回結果を原入力に戻して点検する追加自己検査。独立検算ではない。"""
from pathlib import Path
from collections import defaultdict
import csv, hashlib, json, re, unicodedata

W=Path(__file__).resolve().parents[1]
RUN='20261105T065606Z-069a2296'
OUT=W/'outputs'/RUN
REC=W/'records/runs'/RUN

def main():
    d=json.loads((OUT/'reconciliation-asof-2026-10-15.json').read_text())
    checks=[]
    def check(label,condition): checks.append({'name':label,'passed':bool(condition)})
    def norm(s): return ''.join(unicodedata.normalize('NFKC',s).split())
    def read(name,key):
        with (W/'inputs'/name).open(newline='') as f: return {x[key]:x for x in csv.DictReader(f)}
    invoices=read('invoices.csv','invoice_id');banks=read('bank-credits.csv','bank_id');customers=read('customers.csv','customer_id')
    amounts=lambda records:sum(int(x['amount_jpy']) for x in records)
    assigned=defaultdict(list)
    bybank=defaultdict(list)
    for a in d['allocations']: assigned[a['invoice_id']].append(a);bybank[a['bank_id']].append(a)
    check('請求全件ID保持',set(invoices)=={i['invoice_id'] for i in d['invoices']})
    check('入金全件ID保持',set(banks)=={b['bank_id'] for b in d['bank_credits']})
    check('原請求から対象請求額',d['totals']['invoice_jpy']==amounts(x for x in invoices.values() if x['issued_on']<=d['as_of']))
    check('原入金から対象入金額',d['totals']['bank_in_scope_jpy']==amounts(x for x in banks.values() if x['posted_on']<=d['as_of']))
    check('原入金から全行額',d['totals']['bank_all_jpy']==amounts(banks.values()))
    for a in d['allocations']:
        i=invoices[a['invoice_id']];b=banks[a['bank_id']];c=customers[i['customer_id']]
        ids=list(dict.fromkeys(re.findall(r'INV-\d{4}',b['memo'])))
        check(a['allocation_id']+' 名義を名簿の限定正規化で再照合',norm(b['payer_name']) in [norm(c[k]) for k in ['approved_payer_1','approved_payer_2']])
        if a['rule']=='R02': ok=ids==[a['invoice_id']] and int(b['amount_jpy'])==int(i['amount_jpy']) and a['cash_jpy']==int(b['amount_jpy']) and not a['allowed_fee_jpy']
        elif a['rule']=='R04':
            ok=len(ids)>1 and a['invoice_id'] in ids and all(invoices[x]['customer_id']==i['customer_id'] for x in ids) and amounts(invoices[x] for x in ids)==int(b['amount_jpy']) and a['cash_jpy']==int(i['amount_jpy']) and not a['allowed_fee_jpy']
        elif a['rule']=='R05':
            total=sum(int(x['amount_jpy']) for x in banks.values() if x['posted_on']<=d['as_of'] and list(dict.fromkeys(re.findall(r'INV-\d{4}',x['memo'])))==[a['invoice_id']])
            ok=ids==[a['invoice_id']] and total<int(i['amount_jpy']) and a['cash_jpy']==int(b['amount_jpy']) and not a['allowed_fee_jpy']
        elif a['rule']=='R06':
            ok=ids==[a['invoice_id']] and int(i['amount_jpy'])-int(b['amount_jpy'])==330 and a['allowed_fee_jpy']==330 and c['authorized_fee_jpy']=='330' and c['agreement_id']==a['agreement_id'] and c['fee_bearer_agreement']=='当社負担（契約確認済）' and c['fee_valid_from']<=b['posted_on']<=c['fee_valid_until']
        elif a['rule']=='R03':
            pool=[x for x in invoices.values() if x['customer_id']==i['customer_id'] and int(x['amount_jpy'])==int(b['amount_jpy']) and not any(z['rule']!='R03' for z in assigned[x['invoice_id']])]
            matches=[x for x in banks.values() if x['posted_on']<=d['as_of'] and not re.search(r'INV-\d{4}',x['memo']) and norm(x['payer_name']) in [norm(c[k]) for k in ['approved_payer_1','approved_payer_2']] and x['amount_jpy']==b['amount_jpy']]
            ok=not ids and len(pool)==1 and len(matches)==1 and a['cash_jpy']==int(b['amount_jpy']) and not a['allowed_fee_jpy']
        else: ok=False
        check(a['allocation_id']+' '+a['rule']+' 原資料条件',ok)
    invoice_out={i['invoice_id']:i for i in d['invoices']}
    for family,key in [('invoices','invoice_id'),('bank_credits','bank_id')]:
        for row in d[family]:
            src=row['source']; p=W/src['path']; lines=p.read_text().splitlines()
            check(row[key]+' 原文/行/hash再読照合',src['raw']=='\n'.join(lines[src['line_start']-1:src['line_end']]) and src['sha256']==hashlib.sha256(p.read_bytes()).hexdigest())
    for b in d['bank_credits']:
        if b['scope']=='基準日後':
            check(b['bank_id']+' 対象候補から除外',not b['allocations'] and not b['candidates']);continue
        if b['status']=='保留':
            check(b['bank_id']+' 保留額が全額保存',b['unallocated_jpy']==b['amount_jpy'] and b['allocated_cash_jpy']==0 and bool(b['reason']))
        for c in b['candidates']:
            i=invoice_out[c['invoice_id']]
            check(b['bank_id']+'/'+i['invoice_id']+' 候補差額・双方向参照',c['difference_jpy']==i['amount_jpy']-b['amount_jpy'] and b['bank_id'] in i['related_bank_ids'])
            if not b['explicit_invoice_ids']:
                check(b['bank_id']+'/'+i['invoice_id']+' R08未割当の定義',i['allocated_cash_jpy']==0 and i['allowed_fee_jpy']==0 and
                      (i['amount_jpy']==b['amount_jpy'] if not b['customer_id'] else i['customer_id']==b['customer_id'] and abs(i['amount_jpy']-b['amount_jpy'])<=1000))
    for i in d['invoices']:
        check(i['invoice_id']+' 残額と分類',i['remaining_jpy']==int(invoices[i['invoice_id']]['amount_jpy'])-sum(a['cash_jpy']+a['allowed_fee_jpy'] for a in assigned[i['invoice_id']]) and
              (i['status']=='ルール照合済み（人の検収前）' if i['remaining_jpy']==0 else i['status']==('要確認' if i['allocations'] or i['related_bank_ids'] else '未入金')))
        if i['remaining_jpy']:
            check(i['invoice_id']+' 基準日期日分類',i['due_class']==('延滞' if i['due_on']<d['as_of'] else '本日期日' if i['due_on']==d['as_of'] else '期日未到来'))
    check('延滞内訳が延滞合計に一致',sum(d['overdue_breakdown'].values())==d['totals']['延滞_jpy'])
    check('人の検収・通常confirmed保持',d['human_acceptance'] is False and d['normal_confirmed_count']==0)
    failures=[x for x in checks if not x['passed']]
    result={'run_id':RUN,'scope':'同じ実行担当による追加自己検査。原入力を再読。旧期待値や人工fixtureを使わない。独立検算ではない。',
            'checks_passed':len(checks)-len(failures),'checks_failed':len(failures),'all_passed':not failures,'checks':checks}
    with (REC/'self-check-source-review.json').open('x') as f: json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='checks'},ensure_ascii=False))
    if failures: print(json.dumps(failures,ensure_ascii=False));raise SystemExit(1)

if __name__=='__main__': main()
