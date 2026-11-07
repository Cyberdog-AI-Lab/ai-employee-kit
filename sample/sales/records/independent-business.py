"""Independent comparison from fictional original inputs; never execute worker code."""
import csv, hashlib, json, re, unicodedata
from collections import Counter,defaultdict
from datetime import datetime,timezone
from pathlib import Path
K=Path(__file__).resolve().parents[2];P=K/'previews/beginner-impeccable-v004'
DEST=K/'private/impeccable-v004/verification';DEST.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def csvrows(p):
 with p.open(newline='',encoding='utf-8-sig') as f:
  reader=csv.DictReader(f);reader.fieldnames; prior=reader.line_num
  result=[]
  for row in reader:
   result.append((prior+1,reader.line_num,row));prior=reader.line_num
  return result
def checks_for(case):
 root=P/'sample'/case;out=next((root/'outputs').iterdir());checks=[]
 def check(name,condition,detail=None):checks.append({'name':name,'passed':bool(condition),'detail':detail})
 return root,out,checks,check
def finish(case,root,out,checks,detail):
 stage=read(root/'records/regeneration-v004.json')
 result={'schema':'independent-business-v004','case':case,'run_id':out.name,'created_at':datetime.now(timezone.utc).isoformat(),
 'reviewer':{'role':'parent implementation owner, independent of the three native business executors','model':'gpt-6-astra','effort':'xhigh','session_id':'01a199a8-bd8a-79e0-a645-7d7b7c67a9c9'},
 'method':'原資料から別コードで再構成して今回成果と比較。workerの処理/自己検査コード・旧成果・旧期待値は実行/参照しない。人による検収ではない。',
 'human_acceptance':False,'all_passed':all(x['passed'] for x in checks),'checks':checks,'check_count':len(checks),'passed_count':sum(x['passed'] for x in checks),
 'input_sha256':{str(p.relative_to(root)):sha(p) for p in sorted((root/'inputs').rglob('*')) if p.is_file()},'definition_sha256':stage['definition_sha256'],
 'output_sha256':{str(p.relative_to(root)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()},'checker_sha256':sha(Path(__file__)),
 'detail':detail,'limitations':['架空資料内の一致検査であり、資料外の実事実・本人承認・取引の実在は検証していない。','実表示・操作・配布追跡の検査は別工程。','生成/統合担当による検算であり、第三者による独立監査ではない。']}
 (DEST/f'{case}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(case,result['passed_count'],'/',len(checks),[x for x in checks if not x['passed']])
 return result['all_passed']

def sales():
 root,out,checks,check=checks_for('sales');b=out/'business-v2';summary=read(b/'summary.json');saved=read(b/'sales-rows.json');returns=read(b/'return-rows.json');issues=read(b/'confirmation-items.json')
 raw=[]
 for p in sorted((root/'inputs/sales').glob('*.csv')):
  rows=csvrows(p);path=str(p.relative_to(root));matched=[x for x in saved if x['source_file']==path]
  check('sales-original-rows.'+p.name,[(x['line_start'],x['line_end'],x['values']) for x in matched]==rows,{'rows':len(rows)})
  for start,end,row in rows:raw.append((f'{path}:L{start}',row,p.name))
 ret=csvrows(root/'inputs/returns/returns.csv')
 check('return-original-rows',[(x['line_start'],x['line_end'],x['values']) for x in returns]==ret,{'rows':len(ret)})
 check('raw-counts',summary['sales_raw_rows']==len(raw) and summary['returns_raw_rows']==len(ret))
 period=lambda d:'対象月' if d.startswith('2026-09') else '比較月' if d.startswith('2026-08') else '照合用・期間外'
 check('period-classification',all(x['period_role']==period(x['values']['date']) for x in saved) and all(x['period_role']==period(x['values']['return_date']) for x in returns))
 check('no-money-aggregation',summary['monetary_aggregation_performed'] is False and all(summary[k] is None for k in ('amount_total','difference','growth_rate')) and summary['amount_status']=='未集計')
 bycat=defaultdict(list)
 for x in issues:bycat[x['category']].append(x)
 refs=lambda cat:set(r for x in bycat[cat] for r in x['row_refs'])
 check('blank-quantity-kept',refs('quantity_blank')=={ref for ref,row,_ in raw if not row['quantity']})
 storemap={x['store_label']:x['store_id'] for _,_,x in csvrows(root/'inputs/master/store_aliases.csv')}
 productmap={x['product_label']:x['sku'] for _,_,x in csvrows(root/'inputs/master/product_aliases.csv')}
 price=[x for _,_,x in csvrows(root/'inputs/master/price_history.csv')]
 check('literal-master-mapping',all(x['store_id']==storemap.get(x['values']['store_label']) and x['sku']==productmap.get(x['values']['product_label']) for x in saved))
 check('unknown-product-kept',refs('product_unmapped')=={ref for ref,row,_ in raw if row['product_label'] not in productmap})
 check('store-mismatch-kept',refs('store_mismatch')=={ref for ref,row,file in raw if storemap.get(row['store_label'])!=file.removesuffix('.csv').rsplit('-',1)[1]})
 price_differences=set()
 for ref,row,file in raw:
  options=[x for x in price if x['sku']==productmap.get(row['product_label']) and x['effective_from']<=row['date']]
  if options and max(options,key=lambda x:x['effective_from'])['unit_price_jpy']!=row['unit_price_jpy']:price_differences.add(ref)
 check('price-literal-comparison-only',refs('price_record_mismatch')==price_differences)
 groups=defaultdict(list)
 for ref,row,_ in raw:groups[row['transaction_id']].append((ref,row))
 for cat,identical in [('duplicate_identical',True),('duplicate_conflicting',False)]:
  expected=[{ref for ref,row in rows} for rows in groups.values() if len(rows)>1 and (len({tuple(row.items()) for ref,row in rows})==1)==identical]
  check(cat,{frozenset(x['row_refs']) for x in bycat[cat]}=={frozenset(x) for x in expected})
 check('unmatched-returns',refs('return_unmatched')=={f'inputs/returns/returns.csv:L{a}' for a,z,row in ret if row['original_transaction_id'] not in groups})
 expected_return_quantity={f'inputs/returns/returns.csv:L{a}' for a,z,row in ret if len(groups.get(row['original_transaction_id'],[]))==1 and groups[row['original_transaction_id']][0][1]['quantity'] and int(row['quantity'])>int(groups[row['original_transaction_id']][0][1]['quantity'])}
 check('return-quantity-comparison',refs('return_quantity_exceeds')==expected_return_quantity)
 check('monetary-rule-not-adopted',len(bycat['monetary_policy'])==1 and bycat['monetary_policy'][0]['observed']['amount_total'] is None and '今回の計算条件として採用していません' in bycat['monetary_policy'][0]['question'])
 check('all-issue-source-positions',all((root/r.split(':L')[0]).is_file() and (':L' not in r or 1<=int(r.rsplit(':L',1)[1])<=len((root/r.split(':L')[0]).read_text().splitlines())) for x in issues for r in x['row_refs']+x['evidence_refs']))
 check('no-issue-promoted',all(x['status']=='確認待ち' and x['answer'] is None and x['decision'] is None and x['human_acceptance'] is False for x in issues))
 check('coverage-files',all((root/x['source_file']).is_file() and x['raw_rows']==len(csvrows(root/x['source_file'])) for x in read(b/'store-coverage.json')))
 check('summary-issues',summary['issue_count']==len(issues) and summary['issue_categories']==dict(Counter(x['category'] for x in issues)))
 check('human-state',summary['human_acceptance'] is False and summary['normal_confirmed_count']==0)
 return finish('sales',root,out,checks,{'raw_sales_rows':len(raw),'raw_returns':len(ret),'issue_count':len(issues),'scope':'全原行の値・物理行、期間、名称対応、記載単価の比較、空欄、重複、返品未対応/数量超過、出所、保留と金額集計禁止。'})

def minutes():
 root,out,checks,check=checks_for('minutes');r=read(next(out.glob('*created*.json')));statements={};actions={};decisions={}
 for p in sorted((root/'inputs/meetings').glob('*.md')):
  for n,line in enumerate(p.read_text().splitlines(),1):
   m=re.fullmatch(r'\[(M\d+-\d+)\] (.+)',line)
   if not m:continue
   sid,text=m.groups();statements[sid]={'text':text,'line':n,'path':str(p.relative_to(root)),'original':line}
   a=re.search(r'宿題 (A\d+)「(.+?)」。担当は(.+?)。期限は(.+?)。',text)
   if a:aid,title,owner,due=a.groups();actions[aid]={'title':title,'owner':None if owner=='未定' else owner,'due':None if due=='未定' else due,'status':'未着手'}
   d=re.search(r'決定記録 (D\d+): (.+?)は「(.+?)」',text)
   if d:decisions[d[1]]=d[3]
   a=re.search(r'完了報告 (A\d+)',text)
   if a:actions[a[1]]['status']='完了'
   a=re.search(r'(A\d+)は今回.+宿題を取消',text)
   if a:actions[a[1]]['status']='取消'
   a=re.search(r'担当変更 (A\d+): 担当を(.+?)へ正式',text)
   if a:actions[a[1]]['owner']=a[2]
   a=re.search(r'期限変更 (A\d+): 期限は([\d-]+)に変更',text)
   if a:actions[a[1]]['due']=a[2]
 changes={'D01':('M05-020','仮想文化ホール'),'D04':('M05-021','40名'),'D03':('M06-020','11:00〜16:00'),'D09':('M06-021','珈琲・茶・器・布小物の4カテゴリ'),'D07':('M07-020','2026-10-17'),'D11':('M07-021','2026-10-29')}
 for k,(sid,value) in changes.items():
  assert sid in statements and '決定変更 '+k in statements[sid]['text'];decisions[k]=value
 check('all-original-utterances',len(r['statements'])==len(statements) and all(x['statement_id'] in statements and x['quote']==statements[x['statement_id']]['text'] and x['original_line']==statements[x['statement_id']]['original'] and x['line']==statements[x['statement_id']]['line'] and x['path']==statements[x['statement_id']]['path'] for x in r['statements']),{'count':len(statements)})
 check('all-action-identities',{x['id'] for x in r['actions']}==set(actions))
 for x in r['actions']:
  check('action.'+x['id'],all(x[k]==v for k,v in actions[x['id']].items()) and all(s in statements for s in x['evidence']))
 for x in r['decisions']:
  check('decision.'+x['id'],x['value']==decisions[x['id']] and x['status']=='正式決定' and all(s in statements for s in x['evidence']))
 expected_questions={('A07',('M02-004','M08-027')),('A20',('M04-009','M08-029')),('A09',('M02-013','M08-032')),('D01',('M01-007','M05-020','M08-002','M08-020')),('A17',('M03-022',)),('A22',('M04-018',)),('P01',('M08-021',)),('P03',('M08-023',)),(None,('M08-031',))}
 check('confirmation-items-and-evidence',{(x['item_id'],tuple(x['evidence'])) for x in r['confirmations']}==expected_questions and all(x['status']=='確認待ち' for x in r['confirmations']))
 for x in r['actions']:
  expected='対象外（'+x['status']+'）' if x['status'] in ('完了','取消') else '判定保留（期限矛盾）' if x['id'] in ('A07','A20') else '判定不能（期限未定）' if x['due'] is None else '期限超過' if x['due']<'2026-10-15' else '当日期限' if x['due']=='2026-10-15' else '基準日後'
  check('deadline.'+x['id'],x['due_assessment']==expected)
 check('proposal-not-decision',{x['id']:x['status'] for x in r['proposals']}=={'P01':'返答未記録','P02':'撤回','P03':'保留'})
 check('human-state',r['human_acceptance'] is False and r['normal_confirmed_count']==0)
 return finish('minutes',root,out,checks,{'statements':len(statements),'actions':len(actions),'current_decisions':len(decisions),'confirmations':len(expected_questions),'scope':'全140発言、24宿題、12正式決定、9確認事項を原メモから再構成。IDなしの言い換えは原文を読み手動対応を明記。'})

def reconciliation():
 root,out,checks,check=checks_for('reconciliation');r=read(out/'reconciliation-asof-2026-10-15.json');asof='2026-10-15'
 invoices={x['invoice_id']:x for _,_,x in csvrows(root/'inputs/invoices.csv')};banks={x['bank_id']:x for _,_,x in csvrows(root/'inputs/bank-credits.csv')};customers={x['customer_id']:x for _,_,x in csvrows(root/'inputs/customers.csv')}
 norm=lambda s:re.sub(r'\s','',unicodedata.normalize('NFKC',s));aliases=defaultdict(set)
 for c in customers.values():
  for key in ('approved_payer_1','approved_payer_2'):
   if c[key]:aliases[norm(c[key])].add(c['customer_id'])
 cid={k:next(iter(aliases[norm(b['payer_name'])])) if len(aliases[norm(b['payer_name'])])==1 else None for k,b in banks.items()}
 explicit={k:list(dict.fromkeys(re.findall(r'INV-\d{4}',b['memo']))) for k,b in banks.items()};current={k:b for k,b in banks.items() if b['posted_on']<=asof}
 refs=defaultdict(set)
 for k in current:
  for i in explicit[k]:refs[i].add(k)
 allocation={};blocked=set();taken=set()
 for k,b in current.items():
  ids=explicit[k]
  if not ids:continue
  if any(i not in invoices for i in ids) or cid[k] is None or any(invoices[i]['customer_id']!=cid[k] for i in ids):blocked.update(ids);continue
  if len(ids)>1:
   if all(refs[i]=={k} for i in ids) and int(b['amount_jpy'])==sum(int(invoices[i]['amount_jpy']) for i in ids):
    for i in ids:allocation[k,i]=(int(invoices[i]['amount_jpy']),0);taken.add(i)
   else:blocked.update(ids)
  else:
   i=ids[0];amount=int(invoices[i]['amount_jpy']);related=refs[i]
   if any(len(explicit[z])!=1 for z in related) or sum(int(current[z]['amount_jpy']) for z in related)>amount:blocked.add(i);continue
   cash=int(b['amount_jpy']);c=customers[cid[k]];fee=0
   if len(related)==1 and c['fee_bearer_agreement']=='当社負担（契約確認済）' and c['agreement_id'] and c['fee_valid_from']<=b['posted_on']<=c['fee_valid_until'] and amount-cash==int(c['authorized_fee_jpy'])==330:fee=330
   allocation[k,i]=(cash,fee);taken.add(i)
 # Unique exact amount match, after explicit allocation and conflict holds.
 cand={k:[i for i,v in invoices.items() if i not in taken|blocked and v['customer_id']==cid[k] and int(v['amount_jpy'])==int(b['amount_jpy'])] for k,b in current.items() if not explicit[k] and cid[k]}
 for k,ids in cand.items():
  if len(ids)==1 and sum(ids[0] in others for others in cand.values())==1:
   allocation[k,ids[0]]=(int(current[k]['amount_jpy']),0);taken.add(ids[0])
 observed={(x['bank_id'],x['invoice_id']):(x['cash_jpy'],x['allowed_fee_jpy']) for x in r['allocations']}
 check('all-allocation-pairs',allocation==observed,{'expected_pairs':len(allocation),'observed_pairs':len(observed),'differences':[str(k) for k in allocation.keys()|observed.keys() if allocation.get(k)!=observed.get(k)]})
 candidates={}
 for k,b in current.items():
  if any(pair[0]==k for pair in allocation):continue
  ids=[i for i in explicit[k] if i in invoices]
  if not ids:
   pool=[i for i,v in invoices.items() if i not in taken and (not cid[k] or v['customer_id']==cid[k])]
   ids=[i for i in pool if int(invoices[i]['amount_jpy'])==int(b['amount_jpy'])]
   if not ids and cid[k]:ids=[i for i in pool if abs(int(invoices[i]['amount_jpy'])-int(b['amount_jpy']))<=1000]
  candidates[k]=set(ids)
 check('held-candidates',all({c['invoice_id'] for c in b['candidates']}==candidates.get(b['bank_id'],set()) for b in r['bank_credits']))
 held=set(i for values in candidates.values() for i in values);reconstructed={}
 for i,v in invoices.items():
  cash=sum(a[0] for (bk,ik),a in allocation.items() if ik==i);fee=sum(a[1] for (bk,ik),a in allocation.items() if ik==i);remaining=int(v['amount_jpy'])-cash-fee
  state='ルール照合済み（人の検収前）' if remaining==0 else '要確認' if cash or fee or i in held else '未入金'
  due='残額なし' if remaining==0 else '延滞' if v['due_on']<asof else '本日期日' if v['due_on']==asof else '期日未到来'
  reconstructed[i]=(cash,fee,remaining,state,due)
 for x in r['invoices']:
  check('invoice.'+x['invoice_id'],tuple(x[k] for k in ('allocated_cash_jpy','allowed_fee_jpy','remaining_jpy','status','due_class'))==reconstructed[x['invoice_id']])
 for name,rows in [('invoices.csv',r['invoices']),('bank-credits.csv',r['bank_credits']),('customers.csv',r['customers'])]:
  raw=csvrows(root/'inputs'/name);lines=(root/'inputs'/name).read_text().splitlines()
  check('original-rows.'+name,len(rows)==len(raw) and all(x['source']['line_start']==start and x['source']['line_end']==end and x['source']['raw']=='\n'.join(lines[start-1:end]) and x['source']['sha256']==sha(root/'inputs'/name) for x,(start,end,v) in zip(rows,raw)))
 cash=sum(x[0] for x in allocation.values());fee=sum(x[1] for x in allocation.values());balance=sum(x[2] for x in reconstructed.values());banktotal=sum(int(b['amount_jpy']) for b in current.values())
 totals={'invoice_jpy':sum(int(i['amount_jpy']) for i in invoices.values()),'bank_all_jpy':sum(int(b['amount_jpy']) for b in banks.values()),'bank_in_scope_jpy':banktotal,'bank_future_jpy':sum(int(b['amount_jpy']) for k,b in banks.items() if k not in current),'allocated_cash_jpy':cash,'allowed_fee_jpy':fee,'unrecovered_jpy':balance,'unallocated_bank_jpy':banktotal-cash}
 for due in ('延滞','本日期日','期日未到来'):totals[due+'_jpy']=sum(x[2] for x in reconstructed.values() if x[4]==due)
 check('all-financial-totals',r['totals']==totals)
 check('conservation-equations',totals['invoice_jpy']==cash+fee+balance and banktotal==cash+totals['unallocated_bank_jpy'] and balance==sum(totals[x+'_jpy'] for x in ('延滞','本日期日','期日未到来')) and len(r['equations'])==3 and all(x['difference']==0 and x['left']==x['right'] for x in r['equations']))
 check('no-double-allocation',len(observed)==len(r['allocations']) and all(sum(v[0] for (bk,i),v in allocation.items() if bk==k)<=int(b['amount_jpy']) for k,b in banks.items()))
 check('human-state',r['human_acceptance'] is False and r['normal_confirmed_count']==0)
 return finish('reconciliation',root,out,checks,{'allocation_pairs':len(allocation),'invoice_status':dict(Counter(x[3] for x in reconstructed.values())),'totals':totals,'scope':'R01-R11から別実装した全割当・候補集合、請求状態/残額/期日、全CSV原行と3保存式。'})

if __name__=='__main__':
 results=[sales(),minutes(),reconciliation()]
 raise SystemExit(0 if all(results) else 1)
