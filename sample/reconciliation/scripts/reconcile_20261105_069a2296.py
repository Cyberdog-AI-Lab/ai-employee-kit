"""AR-DEMO-2026: 原入力を読む今回専用の確認資料処理。Python標準ライブラリのみ。

旧run・旧処理script・期待値は参照しない。適用範囲は今回の架空試験R01-R11。
このプログラムの割当は照合草稿上の割当であり、帳簿や銀行へ反映しない。
"""
from pathlib import Path
from datetime import date, datetime, timezone
from collections import defaultdict, Counter
import csv, hashlib, io, json, re, sys, unicodedata

W=Path(__file__).resolve().parents[1]
RUN='20261105T065606Z-069a2296'
ASOF=date.fromisoformat('2026-10-15')
REC=W/'records/runs'/RUN
OUT=W/'outputs'/RUN
VERSION='reconcile-v004-069a2296-1'

def sha(data): return hashlib.sha256(data).hexdigest()
def norm(s): return ''.join(unicodedata.normalize('NFKC',s).split())
def dump(path, value):
    with path.open('x',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2); f.write('\n')
def csvout(name, rows, columns):
    with (OUT/name).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns);w.writeheader()
        for row in rows:
            w.writerow({k:' | '.join(map(str,row[k])) if isinstance(row.get(k),list) else row.get(k,'') for k in columns})

def main():
    assert not OUT.exists(), '既存runの成果物は置換しない'
    before=json.loads((REC/'hashes-before.json').read_text())
    sources={}
    for p in sorted((W/'inputs').iterdir()):
        assert p.resolve().is_relative_to(W/'inputs') and not p.is_symlink()
        raw=p.read_bytes(); rel=str(p.relative_to(W))
        assert sha(raw)==before['input_sha256'][rel]
        sources[p.name]={'path':rel,'sha256':sha(raw),'bytes':len(raw),'text':raw.decode('utf-8')}
    assert len(sources)==6
    manifest=json.loads(sources['manifest.json']['text'])
    assert manifest['dataset_id']=='AR-DEMO-2026' and manifest['fictional'] is True
    for x in manifest['files']: assert sources[x['path']]['sha256']==x['sha256']
    def rows(filename):
        src=sources[filename]; lines=src['text'].splitlines(keepends=True)
        reader=csv.DictReader(io.StringIO(src['text'],newline='')); result=[]; prev=1
        for row in reader:
            row['source']={'path':src['path'],'sha256':src['sha256'],'line_start':prev+1,
                           'line_end':reader.line_num,'raw':''.join(lines[prev:reader.line_num]).rstrip('\r\n')}
            prev=reader.line_num;result.append(row)
        return result
    invoices=rows('invoices.csv'); banks=rows('bank-credits.csv'); customers=rows('customers.csv')
    assert len(invoices)==manifest['invoice_count'] and len(banks)==manifest['bank_row_count'] and len(customers)==manifest['customer_count']
    errors=[]; validation=[]
    def check(name, passed, detail=None):
        validation.append({'id':f'SC-{len(validation)+1:04d}','name':name,'passed':bool(passed),'detail':detail})
        if not passed: errors.append(name)
    for records,key in [(customers,'customer_id'),(invoices,'invoice_id'),(banks,'bank_id')]:
        check(key+'が一意',len({x[key] for x in records})==len(records))
    cust={c['customer_id']:c for c in customers}
    aliases=defaultdict(set)
    for c in customers:
        for k in ['approved_payer_1','approved_payer_2']:
            if c[k]: aliases[norm(c[k])].add(c['customer_id'])
        check(c['customer_id']+' 手数料情報',
              c['authorized_fee_jpy'].isdigit() and (c['authorized_fee_jpy']=='0' or
              (c['agreement_id'] and date.fromisoformat(c['fee_valid_from'])<=date.fromisoformat(c['fee_valid_until']))))
    check('正規化名義が複数顧客を指さない',all(len(v)==1 for v in aliases.values()))
    for i in invoices:
        check(i['invoice_id']+' 必須項目/金額/通貨/顧客/日付',
              all(i.get(k) for k in ['invoice_id','customer_id','issued_on','due_on','amount_jpy','currency']) and
              bool(re.fullmatch(r'INV-\d{4}',i['invoice_id'])) and i['amount_jpy'].isdigit() and int(i['amount_jpy'])>0
              and i['currency']=='JPY' and i['customer_id'] in cust and date.fromisoformat(i['issued_on'])<=date.fromisoformat(i['due_on']))
        i.update(amount_jpy=int(i['amount_jpy']),scope='対象' if date.fromisoformat(i['issued_on'])<=ASOF else '基準日後',
                 allocated_cash_jpy=0,allowed_fee_jpy=0,allocations=[],related_bank_ids=[],rules=['R01','R09'],
                 customer_name=cust[i['customer_id']]['name'],customer_source=cust[i['customer_id']]['source'])
    inv={i['invoice_id']:i for i in invoices if i['scope']=='対象'}
    for b in banks:
        check(b['bank_id']+' 必須項目/金額/通貨/日付',
              all(b.get(k) for k in ['bank_id','posted_on','payer_name','amount_jpy','currency']) and
              bool(re.fullmatch(r'BNK-\d{4}',b['bank_id'])) and b['amount_jpy'].isdigit() and int(b['amount_jpy'])>0 and
              b['currency']=='JPY' and bool(date.fromisoformat(b['posted_on'])))
        payer_ids=sorted(aliases.get(norm(b['payer_name']),set()))
        b.update(amount_jpy=int(b['amount_jpy']),scope='対象' if date.fromisoformat(b['posted_on'])<=ASOF else '基準日後',
                 normalized_payer=norm(b['payer_name']),customer_id=payer_ids[0] if len(payer_ids)==1 else None,
                 explicit_invoice_ids=list(dict.fromkeys(re.findall(r'INV-\d{4}',b['memo']))),
                 allocated_cash_jpy=0,allowed_fee_jpy=0,allocations=[],candidates=[],rules=['R01'],reason='',status='未処理')
        b['customer_source']=cust[b['customer_id']]['source'] if b['customer_id'] else None
    check('明示請求IDが全て定義済み',all(x in {i['invoice_id'] for i in invoices} for b in banks for x in b['explicit_invoice_ids']))
    # 不正入力は今回の保存前に停止し、部分的総額を完全合計と呼ばない。
    if errors:
        dump(REC/'input-validation-failed.json',{'status':'未確認資料・停止','checks':validation,'errors':errors}); return 2
    active=[b for b in banks if b['scope']=='対象']; refs=defaultdict(list); singles=defaultdict(list)
    for b in active:
        for iid in b['explicit_invoice_ids']: refs[iid].append(b)
        if len(b['explicit_invoice_ids'])==1: singles[b['explicit_invoice_ids'][0]].append(b)
    conflicts={};
    for iid, group in refs.items():
        if iid not in inv: conflicts[iid]='明示請求が基準日対象外'
        elif any(len(b['explicit_invoice_ids'])>1 for b in group) and len(group)>1:
            conflicts[iid]='合算入金と他の参照入金が競合'
        elif sum(b['amount_jpy'] for b in singles[iid])>inv[iid]['amount_jpy']:
            conflicts[iid]='単独参照入金の総額が請求額を超過'
    allocations=[]
    def hold(b,reason,rules):
        b.update(status='保留',reason=reason,rules=list(dict.fromkeys(['R01',*rules,'R08'])))
    def allocate(b,i,cash,fee,rule,reason):
        a={'allocation_id':f'AL-{len(allocations)+1:04d}','bank_id':b['bank_id'],'invoice_id':i['invoice_id'],
           'customer_id':i['customer_id'],'cash_jpy':cash,'allowed_fee_jpy':fee,'rule':rule,'reason':reason,
           'invoice_source':i['source'],'bank_source':b['source'],'customer_source':i['customer_source'],
           'agreement_id':cust[i['customer_id']]['agreement_id'] if fee else None}
        allocations.append(a);i['allocated_cash_jpy']+=cash;i['allowed_fee_jpy']+=fee;i['allocations'].append(a['allocation_id']);i['rules'].append(rule)
        b['allocated_cash_jpy']+=cash;b['allowed_fee_jpy']+=fee;b['allocations'].append(a['allocation_id'])
        b.update(status='ルール照合済み（人の検収前）',reason=reason,rules=['R01',rule,'R07'])
    for b in active:
        ids=b['explicit_invoice_ids']
        if not ids: continue
        if any(iid in conflicts for iid in ids):
            hold(b,' / '.join(dict.fromkeys(conflicts[iid] for iid in ids if iid in conflicts)),['R07']);continue
        if any(iid not in inv for iid in ids): hold(b,'明示請求が対象内に存在しない',['R01','R02']);continue
        if not b['customer_id']: hold(b,'振込名義が名簿の承認済み別名に未登録',['R01','R02']);continue
        if any(inv[iid]['customer_id']!=b['customer_id'] for iid in ids):
            hold(b,'明示請求の取引先と振込名義の取引先が不一致。IDなし照合へ回さない',['R02','R03']);continue
        if len(ids)>1:
            total=sum(inv[x]['amount_jpy'] for x in ids)
            if b['amount_jpy']!=total:
                hold(b,f'合算請求額 {total:,} 円と実入金 {b["amount_jpy"]:,} 円に差。合算への手数料適用・推測配賦不可',['R04','R06']);continue
            for iid in ids: allocate(b,inv[iid],inv[iid]['amount_jpy'],0,'R04','明示された同一顧客の合算額が完全一致し、他参照との競合なし')
        else:
            i=inv[ids[0]]; group=singles[ids[0]]; total=sum(x['amount_jpy'] for x in group)
            if any(x['customer_id']!=i['customer_id'] for x in group):
                hold(b,'同じ請求の参照入金に名義矛盾があり、関連入金を保留',['R02','R07']);continue
            if len(group)==1 and b['amount_jpy']==i['amount_jpy']:
                allocate(b,i,b['amount_jpy'],0,'R02','単独明示請求ID・承認済み名義・全額が一致')
            elif total<i['amount_jpy']:
                c=cust[i['customer_id']]; diff=i['amount_jpy']-b['amount_jpy']
                fee_ok=(len(group)==1 and diff==330 and c['authorized_fee_jpy']=='330' and
                        c['fee_bearer_agreement']=='当社負担（契約確認済）' and bool(c['agreement_id']) and
                        c['fee_valid_from']<=b['posted_on']<=c['fee_valid_until'])
                if fee_ok:
                    allocate(b,i,b['amount_jpy'],330,'R06',f'契約 {c["agreement_id"]} の期間内・差額330円。実入金と手数料を分離')
                else:
                    reasons=['実入金のみを割当。差額理由は未確定']
                    if len(group)>1: reasons.append(f'全{len(group)}明細の合計{total:,}円は請求額未満')
                    elif diff==330 and c['authorized_fee_jpy']=='0': reasons.append('当社負担契約なし')
                    elif c['authorized_fee_jpy']=='330' and not c['fee_valid_from']<=b['posted_on']<=c['fee_valid_until']: reasons.append('入金日が手数料契約期間外')
                    elif c['authorized_fee_jpy']=='330' and diff!=330: reasons.append('差額が契約の330円と一致しない')
                    allocate(b,i,b['amount_jpy'],0,'R05','。'.join(reasons))
                    b['status']='一部入金（要確認）'
            else:
                hold(b,'複数入金の合計が全額一致。今回の単独全額・一部入金条件では確定不能',['R02','R05','R07'])
    # R03は候補グラフを全件先に構築し、両側で一意な組だけを割り当てる。
    noid=[b for b in active if not b['explicit_invoice_ids']]
    graph={}; inverse=defaultdict(list)
    for b in noid:
        ids=[i['invoice_id'] for i in inv.values() if b['customer_id'] and i['customer_id']==b['customer_id'] and
             i['allocated_cash_jpy']==0 and i['allowed_fee_jpy']==0 and i['invoice_id'] not in conflicts and i['amount_jpy']==b['amount_jpy']]
        graph[b['bank_id']]=ids
        for iid in ids: inverse[iid].append(b['bank_id'])
    for b in noid:
        ids=graph[b['bank_id']]
        if len(ids)==1 and len(inverse[ids[0]])==1:
            allocate(b,inv[ids[0]],b['amount_jpy'],0,'R03','明示IDなし。同顧客・未割当・完全同額の候補が相互に1件')
        elif ids: hold(b,'同額の候補または競合入金が複数あり、一意に選べない',['R03'])
        elif not b['customer_id']: hold(b,'名義未登録。金額だけの参考候補は顧客一致を意味しない',['R01','R08'])
        else: hold(b,'同顧客の未割当請求に完全同額なし。参考候補から割当しない',['R03','R08'])
    for b in active:
        b['unallocated_jpy']=b['amount_jpy']-b['allocated_cash_jpy']
        if not b['unallocated_jpy']: continue
        if b['explicit_invoice_ids']:
            candidate_ids=b['explicit_invoice_ids']; kind='明示請求ID'
        else:
            pool=[i for i in inv.values() if i['allocated_cash_jpy']==0 and i['allowed_fee_jpy']==0 and
                  (not b['customer_id'] or i['customer_id']==b['customer_id'])]
            exact=[i['invoice_id'] for i in pool if i['amount_jpy']==b['amount_jpy']]
            candidate_ids=exact or ([i['invoice_id'] for i in pool if abs(i['amount_jpy']-b['amount_jpy'])<=1000] if b['customer_id'] else [])
            kind='同顧客・完全同額' if exact and b['customer_id'] else '金額のみ参考' if exact else '同顧客・差額1000円以内参考'
        for iid in candidate_ids:
            i=inv.get(iid)
            b['candidates'].append({'invoice_id':iid,'kind':kind,'difference_jpy':i['amount_jpy']-b['amount_jpy'] if i else None,
                                    'customer_match':bool(i and i['customer_id']==b['customer_id']),
                                    'invoice_source':i['source'] if i else None,'rule':'R08'})
            if i: i['related_bank_ids'].append(b['bank_id']); i['rules'].append('R08')
        if b['explicit_invoice_ids']:
            b['explicit_total_difference_jpy']=sum(inv[x]['amount_jpy'] for x in b['explicit_invoice_ids'] if x in inv)-b['amount_jpy']
        if not b['candidates']: b['reason']+='。参考候補も見つからない不明入金'
    for b in banks:
        if b['scope']=='基準日後':
            b.update(status='基準日後の入金（対象外）',reason='R01/R08：基準日後のため今回の照合候補・要確認分類・対象入金合計に含めない',
                     rules=['R01','R08'],unallocated_jpy=None)
    for i in invoices:
        i['remaining_jpy']=i['amount_jpy']-i['allocated_cash_jpy']-i['allowed_fee_jpy']
        i['rules']=list(dict.fromkeys(i['rules']))
        i['related_bank_ids']=sorted(set(i['related_bank_ids']))
        if i['scope']!='対象': i.update(status='基準日後の請求（対象外）',due_class='対象外',overdue_reason=None);continue
        i['status']='ルール照合済み（人の検収前）' if i['remaining_jpy']==0 else '要確認' if i['allocations'] or i['related_bank_ids'] else '未入金'
        i['due_class']='残額なし' if not i['remaining_jpy'] else '延滞' if date.fromisoformat(i['due_on'])<ASOF else '本日期日' if date.fromisoformat(i['due_on'])==ASOF else '期日未到来'
        i['overdue_days']=max(0,(ASOF-date.fromisoformat(i['due_on'])).days) if i['remaining_jpy'] else 0
        i['overdue_reason']=('候補入金の照合保留' if i['related_bank_ids'] else '一部入金の残額' if i['allocations'] else '入金候補なし') if i['due_class']=='延滞' else None
        i['calculation']=f'{i["amount_jpy"]} - {i["allocated_cash_jpy"]} - {i["allowed_fee_jpy"]} = {i["remaining_jpy"]}'
    totals={'invoice_jpy':sum(i['amount_jpy'] for i in inv.values()),'bank_all_jpy':sum(b['amount_jpy'] for b in banks),
            'bank_in_scope_jpy':sum(b['amount_jpy'] for b in active),'bank_future_jpy':sum(b['amount_jpy'] for b in banks if b['scope']!='対象'),
            'allocated_cash_jpy':sum(a['cash_jpy'] for a in allocations),'allowed_fee_jpy':sum(a['allowed_fee_jpy'] for a in allocations),
            'unrecovered_jpy':sum(i['remaining_jpy'] for i in inv.values()),'unallocated_bank_jpy':sum(b['unallocated_jpy'] for b in active)}
    for k in ['延滞','本日期日','期日未到来']: totals[k+'_jpy']=sum(i['remaining_jpy'] for i in inv.values() if i['due_class']==k)
    equations=[{'name':'対象請求 = 割当実入金 + 許容手数料 + 未回収','left':totals['invoice_jpy'],
                'right':totals['allocated_cash_jpy']+totals['allowed_fee_jpy']+totals['unrecovered_jpy']},
               {'name':'対象入金 = 割当実入金 + 未割当入金','left':totals['bank_in_scope_jpy'],'right':totals['allocated_cash_jpy']+totals['unallocated_bank_jpy']},
               {'name':'未回収 = 延滞 + 本日期日 + 期日未到来','left':totals['unrecovered_jpy'],'right':sum(totals[k+'_jpy'] for k in ['延滞','本日期日','期日未到来'])}]
    for eq in equations: eq['difference']=eq['left']-eq['right'];check(eq['name'],eq['difference']==0,eq)
    check('銀行全行 = 対象 + 基準日後',totals['bank_all_jpy']==totals['bank_in_scope_jpy']+totals['bank_future_jpy'])
    check('同一明細・請求ペアの重複なし',len({(a['bank_id'],a['invoice_id']) for a in allocations})==len(allocations))
    for i in inv.values(): check(i['invoice_id']+' 請求額上限/残額',0<=i['allocated_cash_jpy']+i['allowed_fee_jpy']<=i['amount_jpy'] and i['remaining_jpy']>=0)
    bmap={b['bank_id']:b for b in banks}
    for b in active:
        check(b['bank_id']+' 明細額上限/合算限定',0<=b['allocated_cash_jpy']<=b['amount_jpy'] and
              (len(b['allocations'])<=1 or all(a['rule']=='R04' for a in allocations if a['bank_id']==b['bank_id'])))
    for a in allocations:
        check(a['allocation_id']+' 同顧客/対象/原額保持',bmap[a['bank_id']]['customer_id']==inv[a['invoice_id']]['customer_id'] and
              bmap[a['bank_id']]['scope']=='対象' and a['cash_jpy']>0 and a['allowed_fee_jpy'] in (0,330))
    check('基準日後を候補・割当へ混入させない',all(not b['allocations'] and not b['candidates'] for b in banks if b['scope']!='対象'))
    for name,src in sources.items(): check(name+' 原本hash不変',sha((W/src['path']).read_bytes())==src['sha256'])
    if errors:
        dump(REC/'calculation-failed.json',{'status':'未確認資料・停止','checks':validation,'errors':errors});return 3
    rule_lines=sources['matching-rules.md']['text'].splitlines(); rules={}
    starts=[(n,l) for n,l in enumerate(rule_lines,1) if re.match(r'## R\d{2} ',l)]
    for n,(line,title) in enumerate(starts):
        end=starts[n+1][0]-1 if n+1<len(starts) else len(rule_lines)
        rid=title.split()[1]; rules[rid]={'title':title.removeprefix('## '),'line_start':line,'line_end':end,
            'text':'\n'.join(rule_lines[line-1:end]),'path':'inputs/matching-rules.md','sha256':sources['matching-rules.md']['sha256'],
            'authority':'資料由来の今回試験条件。通常の本人確認・正式経理承認ではない。'}
    counts={'invoices':len(invoices),'banks':len(banks),'customers':len(customers),'bank_in_scope':len(active),
            'bank_future':len(banks)-len(active),'allocation_pairs':len(allocations),'allocated_bank_rows':sum(bool(b['allocations']) for b in banks),
            'held_bank_rows':sum(b['status']=='保留' for b in active),'invoice_status':dict(Counter(i['status'] for i in inv.values()))}
    result={'schema_version':'1.0','run_id':RUN,'processor_version':VERSION,'dataset_id':'AR-DEMO-2026','as_of':ASOF.isoformat(),
            'created_at_utc':datetime.now(timezone.utc).isoformat(),'fictional':True,'human_acceptance':False,'normal_confirmed_count':0,
            'status':'自己検査済み・検収待ち','rule_authority':'matching-rules R01-R11を今回の架空試験条件として適用。正式承認に昇格しない。',
            'input_sha256':{v['path']:v['sha256'] for v in sources.values()},'counts':counts,'totals':totals,'equations':equations,
            'overdue_breakdown':{k:sum(i['remaining_jpy'] for i in inv.values() if i['overdue_reason']==k) for k in ['候補入金の照合保留','一部入金の残額','入金候補なし']},
            'invoices':invoices,'bank_credits':banks,'allocations':allocations,'customers':customers,'rules':rules,
            'limitations':['照合草稿上の割当であり銀行処理・帳簿変更は未実施','人の検収・本人確認・正式経理承認なし','業務自己検査であり独立検算ではない','HTMLは画面方針の返答後に作成']}
    OUT.mkdir(parents=True,exist_ok=False)
    dump(OUT/'reconciliation-asof-2026-10-15.json',result)
    dump(OUT/'source-materials.json',sources)
    dump(REC/'self-check-business.json',{'scope':'業務自己検査・原入力との整合。独立検算ではない。','run_id':RUN,
            'checks_passed':len(validation),'checks_failed':0,'all_passed':True,'checks':validation})
    csvout('invoices-asof-2026-10-15.csv',invoices,['invoice_id','customer_id','customer_name','issued_on','due_on','amount_jpy',
            'allocated_cash_jpy','allowed_fee_jpy','remaining_jpy','status','due_class','overdue_reason','related_bank_ids','allocations','rules','calculation'])
    csvout('bank-credits-asof-2026-10-15.csv',banks,['bank_id','posted_on','payer_name','customer_id','amount_jpy','scope','allocated_cash_jpy','unallocated_jpy',
            'allowed_fee_jpy','status','explicit_invoice_ids','allocations','rules','reason'])
    csvout('allocations.csv',allocations,['allocation_id','bank_id','invoice_id','customer_id','cash_jpy','allowed_fee_jpy','rule','agreement_id','reason'])
    held=[b for b in active if b['status']=='保留']
    csvout('held-bank-credits.csv',held,['bank_id','posted_on','payer_name','customer_id','amount_jpy','explicit_invoice_ids','explicit_total_difference_jpy','rules','reason'])
    cr=[{'bank_id':b['bank_id'],'amount_jpy':b['amount_jpy'],'bank_physical_line':b['source']['line_start'],**c} for b in banks for c in b['candidates']]
    csvout('candidate-references.csv',cr,['bank_id','invoice_id','kind','amount_jpy','difference_jpy','customer_match','bank_physical_line','rule'])
    text=['# 請求・入金の確認資料','',f'基準日：{ASOF} ／ run：{RUN}','',
          '架空資料 AR-DEMO-2026。自己検査済み・人の検収待ち。通常confirmed=0。','',
          '## 今回整理したこと','',f'請求{len(invoices)}件、入金{len(banks)}行を原入力から読み直しました。対象入金は{len(active)}行、基準日後の入金は{len(banks)-len(active)}行です。',
          '', '| 集計 | 金額（円） |','| --- | ---: |']
    labels={'invoice_jpy':'対象請求額','bank_all_jpy':'銀行全行総額','bank_in_scope_jpy':'対象入金額','bank_future_jpy':'基準日後の入金額','allocated_cash_jpy':'割当済み実入金','allowed_fee_jpy':'許容手数料（現金と別）','unrecovered_jpy':'未回収残額','unallocated_bank_jpy':'未割当入金','延滞_jpy':'延滞残額','本日期日_jpy':'本日期日残額','期日未到来_jpy':'期日未到来残額'}
    text += [f'| {labels[k]} | {v:,} |' for k,v in totals.items()]
    text += ['', '未回収残額には保留候補を含みます。延滞は照合上の期日超過であり、相手の支払遅延を断定しません。','',
             '## 経理責任者が確認する項目','','| 明細 | 金額（円） | 候補 | 保留理由 |','| --- | ---: | --- | --- |']
    text += [f'| {b["bank_id"]} | {b["amount_jpy"]:,} | {", ".join(c["invoice_id"] for c in b["candidates"]) or "なし"} | {b["reason"]} |' for b in held]
    text += ['', '一部入金の残額・理由不明差額も請求表の「要確認」に残しています。基準日後の入金は今回の候補に加えていません。','',
             '## 根拠と検査','','JSONに各原CSVの物理行・原文・SHA-256・名簿行・ルール節・計算を保持しています。原入力の全文はsource-materials.jsonで辿れます。','',
             f'業務自己検査：{len(validation)}件成功、0件失敗。R10の3検算式はすべて差0円。独立検算と最終ブラウザレビューはcoordinator担当。','',
             'HTML最終デザインは画面方針の回答待ち。請求・督促送信、会計消込、銀行接続、外部サービス送付は行っていません。','']
    (OUT/'business-summary-asof-2026-10-15.md').write_text('\n'.join(text),encoding='utf-8')
    print(json.dumps({'run_id':RUN,'counts':counts,'totals':totals,'self_checks':len(validation),'failed':0,'output':str(OUT)},ensure_ascii=False,indent=2))
    return 0

if __name__=='__main__': sys.exit(main())
