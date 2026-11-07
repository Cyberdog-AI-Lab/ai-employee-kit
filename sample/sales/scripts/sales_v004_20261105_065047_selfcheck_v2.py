from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime,timezone
import csv,json,hashlib,ast
W=Path(__file__).resolve().parents[1];RUN='20261105T065047Z-0c7e1996'
O=W/'outputs'/RUN/'business-v2';R=W/'records/runs'/RUN
checks=[]
def check(name,ok,detail):
 checks.append({'name':name,'passed':bool(ok),'detail':detail})
def read(n):return json.loads((O/n).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Source reread and exact per-cell comparison, not previous run expectations.
expected={};cell_count=0
for p in sorted((W/'inputs').rglob('*.csv')):
 with p.open(newline='',encoding='utf-8-sig') as f:
  rd=csv.reader(f);headers=next(rd);start=rd.line_num+1
  for values in rd:
   ref=f'{p.relative_to(W)}:L{start}';expected[ref]=dict(zip(headers,values));cell_count+=len(values);start=rd.line_num+1
raw=read('raw-rows.json');sales=read('sales-rows.json');returns=read('return-rows.json');issues=read('confirmation-items.json');s=read('summary.json');coverage=read('store-coverage.json')
check('全CSV原行の重複なし',len(raw)==len({r['source_ref'] for r in raw}),len(raw))
check('全CSV原行・原記載・空欄の完全一致',{r['source_ref']:r['values'] for r in raw}==expected,{'rows':len(raw),'cells_compared':cell_count})
for name,rows,prefix in [('売上',sales,'inputs/sales/'),('返品',returns,'inputs/returns/')]:
 exp={k:v for k,v in expected.items() if k.startswith(prefix)}
 check(name+'の全原行保持',{r['source_ref']:r['values'] for r in rows}==exp,len(rows))
 check(name+'期間区分',all(r['period_role']==('対象月' if r['values'].get('date',r['values'].get('return_date'))[:7]=='2026-09' else '比較月' if r['values'].get('date',r['values'].get('return_date'))[:7]=='2026-08' else '照合用・期間外') for r in rows),dict(Counter(r['period_role'] for r in rows)))
 for fname in (['sales-original-rows.csv'] if name=='売上' else ['returns-original-rows.csv']):
  with (O/fname).open(newline='',encoding='utf-8-sig') as f:export=list(csv.DictReader(f))
  check(name+'CSV原値照合',len(export)==len(rows) and all({k:r[k] for k in expected[r['source_ref']]}==expected[r['source_ref']] for r in export),len(export))
blank={k for k,v in expected.items() if k.startswith('inputs/sales/') and v['quantity']==''}
check('数量空欄が補完されず質問に対応',blank=={r for q in issues if q['category']=='quantity_blank' for r in q['row_refs']},sorted(blank))
id_groups=defaultdict(list)
for ref,d in expected.items():
 if ref.startswith('inputs/sales/'):id_groups[d['transaction_id']].append(ref)
duplicates={k:set(v) for k,v in id_groups.items() if len(v)>1}
reported={q['observed']['transaction_id']:set(q['row_refs']) for q in issues if q['category'].startswith('duplicate_')}
check('重複IDの全候補を保持',duplicates==reported,{'groups':len(duplicates),'rows':len(set().union(*duplicates.values()))})
check('質問と原行の相互対応',all(q['issue_id'] in r['issue_ids'] for q in issues for r in sales+returns if r['source_ref'] in q['row_refs']) and all(any(q['issue_id']==i and r['source_ref'] in q['row_refs'] for q in issues) for r in sales+returns for i in r['issue_ids']),len(issues))
check('質問の原行参照が実在',all(ref in expected for q in issues for ref in q['row_refs']),len(issues))
check('補助根拠の参照が実在',all((W/ref.split(':L')[0]).is_file() and (':L' not in ref or 1<=int(ref.split(':L')[1])<=len((W/ref.split(':L')[0]).read_text().splitlines())) for q in issues for ref in q['evidence_refs']),len(issues))
check('返品照合候補を全売上から照合',all(set(r['sales_refs'])==set(id_groups.get(r['values']['original_transaction_id'],[])) for r in returns),len(returns))
unmatched={r['source_ref'] for r in returns if not id_groups.get(r['values']['original_transaction_id'])}
check('未照合返品が質問に対応',unmatched=={ref for q in issues if q['category']=='return_unmatched' for ref in q['row_refs']},sorted(unmatched))
cross=[r for r in returns if r['cross_month']]
check('月跨ぎ返品を保持',all(r['values']['return_date'][:7]!=expected[r['sales_refs'][0]]['date'][:7] for r in cross),[{'return_id':r['values']['return_id'],'period':r['period_role'],'source':r['source_ref'],'sale_refs':r['sales_refs']} for r in cross])
check('店別期間のファイル範囲と行数',all(len([r for r in sales if r['source_file']==c['source_file']])==c['raw_rows'] and (W/c['source_file']).is_file() for c in coverage),len(coverage))
check('対象月・比較月4店舗の8ファイル',len([c for c in coverage if c['period_role']!='照合用・期間外'])==8 and all(c['file_status']=='あり' for c in coverage),s['target_and_comparison_store_file_count'])
store_alias={d['store_label']:d['store_id'] for ref,d in expected.items() if ref.startswith('inputs/master/store_aliases.csv:')}
product_alias={d['product_label']:d['sku'] for ref,d in expected.items() if ref.startswith('inputs/master/product_aliases.csv:')}
check('明示対応表以外の店舗商品を推定しない',all(r['store_id']==store_alias.get(r['values']['store_label']) and r['sku']==product_alias.get(r['values']['product_label']) for r in sales),{'unmapped_store_rows':len([r for r in sales if r['store_id'] is None]),'unmapped_product_rows':len([r for r in sales if r['sku'] is None])})
check('金額集計をゼロに置換しない',s['monetary_aggregation_performed'] is False and s['amount_status']=='未集計' and all(s[k] is None for k in ['amount_total','difference','growth_rate']),{'amount_status':s['amount_status']})
# Code AST audit: no numeric cast of prices/refunds/discounts and no multiplication/division.
tree=ast.parse((W/'scripts/sales_v004_20261105_065047_process_v2.py').read_text())
casts=[ast.unparse(n) for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ['int','float','sum']]
def is_path_join(n):
 if isinstance(n,ast.Name):return n.id in ['W','O','R']
 return isinstance(n,ast.BinOp) and isinstance(n.op,ast.Div) and is_path_join(n.left)
check('処理コードに金額演算なし',all('quantity' in x for x in casts) and all(isinstance(n.op,ast.Div) and is_path_join(n) for n in ast.walk(tree) if isinstance(n,ast.BinOp) and isinstance(n.op,(ast.Mult,ast.Div,ast.FloorDiv))),{'numeric_calls':casts,'scope':'静的検査・価格は文字列の一致比較のみ。数量は返品超過の大小比較のみ。'})
check('人の検収・通常confirmedを昇格しない',s['human_acceptance'] is False and s['normal_confirmed_count']==0 and all(q['human_acceptance'] is False and q['answer'] is None and q['decision'] is None for q in issues),{'human_acceptance':False,'normal_confirmed_count':0})
review=read('rows-to-confirm.json')
check('確認対象原行一覧の重複・漏れなし',len(review)==len({r['source_ref'] for r in review}) and {r['source_ref'] for r in review}=={ref for q in issues for ref in q['row_refs']},len(review))
check('要約件数と明細一致',s['sales_raw_rows']==len(sales) and s['returns_raw_rows']==len(returns) and s['issue_count']==len(issues) and s['all_csv_raw_rows']==len(raw),{'sales':len(sales),'returns':len(returns),'issues':len(issues),'all_csv_rows':len(raw)})
before=json.loads((R/'hashes-before.json').read_text())
for key in ['inputs','definitions','preserved_interview_records']:
 current={p:sha(W/p) for p in before[key]};check(key+'実行後hash不変',current==before[key],len(current))
check('生成stagehash不変',sha(W/'records/regeneration-v004.json')==before['stage_sha256'],before['stage_sha256'])
res={'run_id':RUN,'at':datetime.now(timezone.utc).isoformat(),'scope':'業務自己検査。独立検算・実ブラウザ検証ではない。','business_directory':str(O.relative_to(W)),'checks':checks,'passed':len([x for x in checks if x['passed']]),'failed':len([x for x in checks if not x['passed']]),'all_passed':all(x['passed'] for x in checks),'raw_cells_compared':cell_count,'human_acceptance':False,'normal_confirmed_count':0,'browser_verification':'未実施（coordinator担当）'}
with (R/'business-selfcheck-v2.json').open('x') as f:json.dump(res,f,ensure_ascii=False,indent=2)
print(json.dumps({k:res[k] for k in ['passed','failed','all_passed','raw_cells_compared']},ensure_ascii=False))
assert res['all_passed'],[x for x in checks if not x['passed']]
