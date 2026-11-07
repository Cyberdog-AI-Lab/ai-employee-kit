"""v004 fresh source processor. Python stdlib; no monetary arithmetic.
No prior processor or run was read/reused. A14 controls scope.
"""
from pathlib import Path
from datetime import datetime,timezone,date
from collections import defaultdict,Counter
import json,csv,io,hashlib,sys
W=Path(__file__).resolve().parents[1]
RUN='20261105T065047Z-0c7e1996'
R=W/'records/runs'/RUN; O=W/'outputs'/RUN/'business-v2'
TARGET='2026-09'; COMPARE='2026-08'
def sha(b):return hashlib.sha256(b).hexdigest()
def save(n,v):
 with (O/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def csvsave(n,rows,fields):
 with (O/n).open('x',encoding='utf-8-sig',newline='') as f:
  writer=csv.DictWriter(f,fields);writer.writeheader();writer.writerows(rows)
def period(d):return '対象月' if d[:7]==TARGET else ('比較月' if d[:7]==COMPARE else '照合用・期間外')
def scope_of(rows):return sorted(set(r['period_role'] for r in rows))
started=datetime.now(timezone.utc).isoformat()
before=json.loads((R/'hashes-before.json').read_text())
# Read every current input in this execution; never use former outputs.
source_bytes={}
for p in sorted((W/'inputs').rglob('*')):
 if p.is_file():
  assert p.resolve().is_relative_to(W/'inputs'),str(p)
  source_bytes[str(p.relative_to(W))]=p.read_bytes()
assert {p:sha(b) for p,b in source_bytes.items()}==before['inputs']
texts={p:b.decode('utf-8-sig') for p,b in source_bytes.items()}
manifest=json.loads(texts['inputs/manifest.json'])
manifest_checks=[{'path':'inputs/'+f['path'],'matches':sha(source_bytes['inputs/'+f['path']])==f['sha256'],'byte_count_matches':len(source_bytes['inputs/'+f['path']])==f['bytes']} for f in manifest['files']]
assert all(x['matches'] and x['byte_count_matches'] for x in manifest_checks)
raw=[];by_file={}; inventory=[]
for p,t in texts.items():
 rr=[]
 if p.endswith('.csv'):
  rd=csv.DictReader(io.StringIO(t,newline='')); header=rd.fieldnames; previous=rd.line_num
  for d in rd:
   line_start=previous+1;previous=rd.line_num
   assert None not in d and all(v is not None for v in d.values())
   r={'source_ref':f'{p}:L{line_start}','source_file':p,'line_start':line_start,'line_end':rd.line_num,'values':d}
   rr.append(r);raw.append(r)
  by_file[p]=rr
 inventory.append({'source_file':p,'sha256':sha(source_bytes[p]),'bytes':len(source_bytes[p]),'read_scope':'full','csv_rows':len(rr) if p.endswith('.csv') else None,'kind':'csv' if p.endswith('.csv') else Path(p).suffix[1:]})
stores={r['values']['store_id']:r for r in by_file['inputs/master/stores.csv']}
products={r['values']['sku']:r for r in by_file['inputs/master/products.csv']}
store_alias={r['values']['store_label']:r for r in by_file['inputs/master/store_aliases.csv']}
product_alias={r['values']['product_label']:r for r in by_file['inputs/master/product_aliases.csv']}
prices=defaultdict(list)
for r in by_file['inputs/master/price_history.csv']:prices[r['values']['sku']].append(r)
sales=[];by_id=defaultdict(list);issues=[]
def issue(code,title,rows,question,who='店舗・経理',extra_refs=None,observed=None):
 item={'issue_id':f'Q{len(issues)+1:03d}','category':code,'title':title,'status':'確認待ち','stores':sorted(set(r['store_id'] for r in rows if r.get('store_id'))),'period_roles':scope_of(rows) if rows else ['対象月','比較月'],'row_refs':[r['source_ref'] for r in rows],'evidence_refs':(extra_refs or []),'observed':observed,'question':question,'confirm_with':who,'contact_owner':'営業事務本人','answer':None,'decision':None,'human_acceptance':False}
 issues.append(item)
 for r in rows:r['issue_ids'].append(item['issue_id'])
 return item
for p,rr in by_file.items():
 if not p.startswith('inputs/sales/'):continue
 file_month=Path(p).stem[:7];file_store=Path(p).stem[8:]
 for src in rr:
  d=src['values'];sa=store_alias.get(d['store_label']);pa=product_alias.get(d['product_label'])
  sid=sa['values']['store_id'] if sa else None;sku=pa['values']['sku'] if pa else None
  row={**src,'period_role':period(d['date']),'file_month':file_month,'file_store_id':file_store,'store_id':sid,'store_name':stores[sid]['values']['canonical_name'] if sid else None,'sku':sku,'product_name':products[sku]['values']['canonical_name'] if sku else None,'mapping_refs':[r['source_ref'] for r in [sa,pa] if r],'issue_ids':[],'adoption':'未判定（金額集計を行わない）'}
  sales.append(row);by_id[d['transaction_id']].append(row)
  try:date.fromisoformat(d['date']);valid_date=True
  except ValueError:valid_date=False
  if not valid_date or d['date'][:7]!=file_month:issue('date_mismatch','日付・ファイル期間の不一致',[row],'原伝票の日付と対象期間を確認してください。')
  if sid!=file_store:issue('store_mismatch','店舗表記の照合確認',[row],'店舗名の正式対応とファイルの店舗を確認してください。')
  if d['quantity']=='':issue('quantity_blank','数量が空欄',[row],'原伝票で数量を確認し、根拠とともに回答してください。空欄は補っていません。','店舗')
  if not sku:issue('product_unmapped','商品コードに対応しない名称',[row],'「'+d['product_label']+'」に対応する正式な商品コード・名称と適用期間を確認してください。','店舗',['inputs/master/product_aliases.csv','inputs/notes/2026-09-store-notes.md:L6'])
  valid_prices=[x for x in prices.get(sku,[]) if x['values']['effective_from']<=d['date']]
  price=max(valid_prices,key=lambda x:x['values']['effective_from']) if valid_prices else None
  row['price_reference']= {'source_ref':price['source_ref'],'unit_price_jpy':price['values']['unit_price_jpy'],'effective_from':price['values']['effective_from']} if price else None
  if price and price['values']['unit_price_jpy']!=d['unit_price_jpy']:
   issue('price_record_mismatch','販売時単価と価格表の記載不一致',[row],'販売時単価の記録が正しいか、販売条件・価格変更記録を確認してください。価格表による訂正や差額計算はしていません。','店舗・経理',[price['source_ref']],{'recorded_unit_price_jpy':d['unit_price_jpy'],'reference_unit_price_jpy':price['values']['unit_price_jpy']})
for tid,rows in by_id.items():
 if len(rows)>1:
  same=all(r['values']==rows[0]['values'] for r in rows)
  changed=[k for k in rows[0]['values'] if len({r['values'][k] for r in rows})>1]
  issue('duplicate_identical' if same else 'duplicate_conflicting','同じ売上IDの同内容行' if same else '同じ売上IDの内容違い',rows,'修正版・別取引・二重送信のどれか、採用する原行とその根拠を確認してください。どの行も削除・除外していません。','店舗・経理',[] if same else ['inputs/notes/2026-09-store-notes.md:L5'],{'transaction_id':tid,'candidate_count':len(rows),'different_fields':changed})
returns=[]
for src in by_file['inputs/returns/returns.csv']:
 d=src['values'];matches=by_id.get(d['original_transaction_id'],[])
 sid=matches[0]['store_id'] if len(matches)==1 else None
 row={**src,'period_role':period(d['return_date']),'store_id':sid,'store_name':stores[sid]['values']['canonical_name'] if sid else None,'sku':matches[0]['sku'] if len(matches)==1 else None,'sales_refs':[r['source_ref'] for r in matches],'sales_period_roles':scope_of(matches),'link_status':'一意に照合' if len(matches)==1 else ('照合先なし' if not matches else '複数候補'),'cross_month':d['return_date'][:7]!=matches[0]['values']['date'][:7] if len(matches)==1 else None,'issue_ids':[],'adoption':'未判定（金額集計を行わない）'}
 returns.append(row)
 if len(matches)!=1:issue('return_unmatched' if not matches else 'return_ambiguous','元売上が見つからない返品' if not matches else '元売上が複数ある返品',[row],'元売上ID・店舗・商品・原伝票を確認してください。照合先の推定や返金額の訂正はしていません。','経理・店舗')
 elif d['quantity'].isdigit() and matches[0]['values']['quantity'].isdigit() and int(d['quantity'])>int(matches[0]['values']['quantity']):
  issue('return_quantity_exceeds','返品数量が元売上数量を上回る',[row],'返品数量と元売上IDが正しいか原伝票で確認してください。数量と記載返金額はそのまま保持しています。','店舗・経理',[matches[0]['source_ref']],{'return_quantity':d['quantity'],'sale_quantity':matches[0]['values']['quantity']})
# One shared policy question, not a fabricated error on each row.
issue('monetary_policy','金額計算は確認後に実施',[],'値引き欄の単位・税込の扱い・返品の計上時点を経理に確認してください。READMEの記述は資料由来の情報として残し、今回の計算条件として採用していません。','経理',['inputs/README.md:L5','inputs/README.md:L6'],{'amount_status':'未集計','amount_total':None,'difference':None,'growth_rate':None,'applies_to':'対象月・比較月のすべての売上・返品原行'})
coverage=[]
for sid,s in stores.items():
 for month in [TARGET,COMPARE,'2026-07']:
  p=f'inputs/sales/{month}-{sid}.csv';rr=[r for r in sales if r['source_file']==p];ds=sorted(set(r['values']['date'] for r in rr))
  coverage.append({'store_id':sid,'store_name':s['values']['canonical_name'],'month':month,'period_role':period(month),'source_file':p,'file_status':'あり' if p in texts else '不足','raw_rows':len(rr),'recorded_first_date':ds[0] if ds else None,'recorded_last_date':ds[-1] if ds else None,'date_distinct_count':len(ds),'rows_requiring_confirmation':len([r for r in rr if r['issue_ids']]),'note':'ファイル存在と記載範囲の確認。全取引の網羅性や金額の確定を意味しない。'})
notes=[{'source_ref':f'inputs/notes/2026-09-store-notes.md:L{n}','raw_text':line,'status':'資料記載・因果未立証'} for n,line in enumerate(texts['inputs/notes/2026-09-store-notes.md'].splitlines(),1) if line.startswith('[NOTE-')]
summary={'run_id':RUN,'created_at_utc':datetime.now(timezone.utc).isoformat(),'target_month':TARGET,'comparison_period':COMPARE,'fictional':manifest['fictional'],'status':'自己検査前・人の検収待ち','human_acceptance':False,'normal_confirmed_count':0,'monetary_aggregation_performed':False,'amount_status':'未集計','amount_total':None,'difference':None,'growth_rate':None,'input_file_count':len(source_bytes),'sales_raw_rows':len(sales),'returns_raw_rows':len(returns),'all_csv_raw_rows':len(raw),'sales_rows_by_period':dict(Counter(r['period_role'] for r in sales)),'returns_rows_by_period':dict(Counter(r['period_role'] for r in returns)),'issue_count':len(issues),'issue_categories':dict(Counter(r['category'] for r in issues)),'issue_linked_sales_rows':len([r for r in sales if r['issue_ids']]),'issue_linked_return_rows':len([r for r in returns if r['issue_ids']]),'target_and_comparison_store_file_count':len([r for r in coverage if r['period_role']!='照合用・期間外' and r['file_status']=='あり']),'limitations':['全資料の内容を読み直したが、資料外の取引有無は検証できない。','資料記載の式・税条件はsource-only。金額計算は未実施。','疑わしい重複・返品の採否は人の確認待ち。','7月売上と期間外返品は照合用として保持し、対象月・比較月に混在させない。','独立検算とブラウザ確認はcoordinatorの担当。'],'rules':[{'rule':'原記載保持','basis':'AGENTS FIX-001/002, work-001 SKL-006/008'},{'rule':'金額計算保留','basis':'case01:answer:014, work-001 SKL-006'},{'rule':'表記対応は明示マスタの完全一致のみ','basis':'inputs/master/store_aliases.csv, product_aliases.csv; inferred names not used'},{'rule':'価格比較は記載値の一致判定のみ','basis':'inputs/master/price_history.csv; no arithmetic or correction'}]}
O.mkdir(exist_ok=False)
save('summary.json',summary);save('file-inventory.json',inventory);save('store-coverage.json',coverage);save('raw-rows.json',raw);save('sales-rows.json',sales);save('return-rows.json',returns);save('confirmation-items.json',issues);save('source-notes.json',notes)
# Human-readable exports retain raw strings, blanks, and source locators.
fields=['source_ref','period_role','store_id','store_name','sku','issue_ids']+list(sales[0]['values'])
csvsave('sales-original-rows.csv',[{**{k:(';'.join(r[k]) if k=='issue_ids' else r[k]) for k in fields if k not in r['values']},**r['values']} for r in sales],fields)
fields=['source_ref','period_role','store_id','store_name','sku','link_status','sales_refs','issue_ids']+list(returns[0]['values'])
csvsave('returns-original-rows.csv',[{**{k:(';'.join(r[k]) if k in ['sales_refs','issue_ids'] else r[k]) for k in fields if k not in r['values']},**r['values']} for r in returns],fields)
csvsave('store-coverage.csv',coverage,list(coverage[0]))
fields=['issue_id','category','title','status','stores','period_roles','row_refs','evidence_refs','question','confirm_with','contact_owner']
csvsave('confirmation-items.csv',[{k:';'.join(q[k]) if isinstance(q[k],list) else q[k] for k in fields} for q in issues],fields)
review=[r for r in sales+returns if r['issue_ids']]
save('rows-to-confirm.json',review)
csvsave('rows-to-confirm.csv',[{'source_ref':r['source_ref'],'period_role':r['period_role'],'store_name':r['store_name'],'issue_ids':';'.join(r['issue_ids']),'raw_values_json':json.dumps(r['values'],ensure_ascii=False)} for r in review],['source_ref','period_role','store_name','issue_ids','raw_values_json'])
md=['# 店長会議に向けた資料確認','',f'対象月：{TARGET}／比較期間：{COMPARE}／作成：{summary["created_at_utc"]}','', '架空資料。金額は未集計。自己検査と人の検収は別であり、人の検収は未実施。','',f'全{len(source_bytes)}ファイルを新たに読み、売上{len(sales)}行・返品{len(returns)}行を保持。対象月・比較月の4店舗×2か月のファイルはすべて存在する。存在確認は取引の網羅性を保証しない。','','## 店別の資料','', '|店舗|月|ファイル|原行数|確認対象の原行数|','|---|---|---|---:|---:|']
for r in coverage:md.append(f'|{r["store_name"]}|{r["month"]}（{r["period_role"]}）|{r["source_file"]}|{r["raw_rows"]}|{r["rows_requiring_confirmation"]}|')
md+=['','## 本人が確認すること','','金額計算の条件は経理へ、原行の事実は店舗・経理へ営業事務本人が確認する。以下は質問案であり送信していない。','']
for q in issues:
 md += [f'### {q["issue_id"]} {q["title"]}',f'- 範囲：{"、".join(q["stores"]) or "全店／店舗未照合"}・{"、".join(q["period_roles"])}',f'- 原行：{"、".join(q["row_refs"]) or "対象月・比較月の全原行"}',f'- 参照：{"、".join(q["evidence_refs"]) or "当該原行"}',f'- 確認先：{q["confirm_with"]}',f'- 質問：{q["question"]}', '- 状態：確認待ち。回答・採否は未記入。','']
md += ['## 原行の見方','','sales-original-rows.csv と returns-original-rows.csv は原記載と原行位置を保持。rows-to-confirm.csv は確認対象の行を抜粋し、raw_values_json内の空文字は原資料の空欄を表す。全CSVの原行はraw-rows.json、各資料のハッシュはfile-inventory.jsonにある。','','7月の数量空欄・未登録名・価格不一致およびR072も照合用の確認事項として保持した。対象月・比較月の結果には混ぜていない。店舗メモはsource-notes.jsonに原記載を保持し、掲載・改装と売上の因果は判断しない。','']
(O/'review.md').write_text('\n'.join(md),encoding='utf-8')
after={p:sha((W/p).read_bytes()) for p in before['inputs']}
after_defs={p:sha((W/p).read_bytes()) for p in before['definitions']}
assert after==before['inputs'] and after_defs==before['definitions']
assert sha((W/'records/regeneration-v004.json').read_bytes())==before['stage_sha256']
with (R/'business-execution-v2.json').open('x') as f:json.dump({'started_at':started,'finished_at':datetime.now(timezone.utc).isoformat(),'script':str(Path(__file__).relative_to(W)),'script_sha256':sha(Path(__file__).read_bytes()),'version':'v004-fresh-20261105-v2','old_script_read_or_reused':False,'same_run_script_revision_from':'scripts/sales_v004_20261105_065047_process.py','revision_reason':'CSV first-data-row locator corrected from L1 to L2 by reading header before initializing previous physical line; all inputs re-read','all_inputs_freshly_read':True,'input_read_audit':inventory,'manifest_self_description_checks':manifest_checks,'manifest_counts_observed_match':{'sales':len(sales)==manifest['sales_rows'],'returns':len(returns)==manifest['return_rows']},'inputs_after':after,'definitions_after':after_defs,'generation_stage_after':sha((W/'records/regeneration-v004.json').read_bytes()),'human_acceptance':False,'normal_confirmed_count':0},f,ensure_ascii=False,indent=2)
print(json.dumps(summary,ensure_ascii=False,indent=2))
