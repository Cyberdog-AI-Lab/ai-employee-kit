"""Offline HTML presentation of verified business-v2 data; no monetary arithmetic."""
from pathlib import Path
from datetime import datetime,timezone
import json,html,hashlib,re,base64,sys
W=Path(__file__).resolve().parents[1];RUN='20261105T065047Z-0c7e1996';O=W/'outputs'/RUN;B=O/'business-v2';R=W/'records/runs'/RUN
UI_REVISION='--ui-revision-20261106' in sys.argv
FONT_DIR=Path('/Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/previews/beginner-impeccable-v004/dashboard/assets')
FONT_SHA256='c2f3b4d463500a2ddcd3849cded1fceeb9fd6d1c32e6cbecd568453ba50fc68f'
FONT_CREDIT='<p class="small font-credit">見出しの書体：Noto Sans JP（SIL Open Font License 1.1）。<a href="NotoSansJP-OFL.txt">利用許諾</a> · <a href="NotoSansJP-README.md">書体の由来</a></p>'
if UI_REVISION:
 # This authorized revision re-renders saved results; it never runs the processor.
 before=json.loads((R/'ui-before-20261106/hashes.json').read_text())
 for item in before['before_changes']:
  if item['path'].endswith(('/index.html','/sources.html','/styles.css')):
   assert hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()==item['sha256'], 'Current UI differs from approved before snapshot'
h=html.escape
load=lambda n:json.loads((B/n).read_text())
s=load('summary.json');sales=load('sales-rows.json');returns=load('return-rows.json');issues=load('confirmation-items.json');coverage=load('store-coverage.json');inventory=load('file-inventory.json');notes=load('source-notes.json')
verify=json.loads((R/'business-selfcheck-v2.json').read_text());assert verify['all_passed']
byref={r['source_ref']:r for r in sales+returns}
store_names={r['store_id']:r['store_name'] for r in coverage}
def sid(ref):return 'src-'+re.sub(r'[^a-zA-Z0-9_-]','-',ref)
def link(ref,label=None):
 return f'<a href="sources.html#{sid(ref)}">{h(label or ref.replace("inputs/",""))}</a>'
def put(name,text):
 if UI_REVISION and name.endswith('.html'):
  text=text.replace('</footer>',FONT_CREDIT+'</footer>',1)
 with (O/name).open('w' if UI_REVISION else 'x',encoding='utf-8') as f:f.write(text)
def val(v):return '<span class="blank">空欄（原記載）</span>' if v=='' else h(str(v))
counts={role:len([q for q in issues if role in q['period_roles']]) for role in ['対象月','比較月','照合用・期間外']}
current_count=len([q for q in issues if any(x in ['対象月','比較月'] for x in q['period_roles'])])
head='''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><title>売上資料の確認整理 | AI社員の仕事案内</title><link rel="stylesheet" href="styles.css"></head><body><a class="skip-link" href="#main">本文へ移動</a><header class="site-header"><a class="brand" href="index.html">AI社員の仕事案内</a><nav aria-label="この成果の内容"><a href="index.html#questions">確認すること</a><a href="index.html#evidence">根拠と明細</a></nav><span class="fiction">架空資料による実演</span></header>'''
parts=[head,'''<main id="main" class="container"><h1>売上資料の確認整理</h1><p class="intro">店舗から届いた資料を整理し、確認が必要な原行を見つけました。<br class="wide-only">金額をまとめる前に、営業事務の担当者が店舗・経理へ確認するための成果です。</p><p class="period">対象月 <strong>2026年9月</strong><span>比較期間 <strong>2026年8月</strong></span><span>作成日 2026年11月5日</span></p><div class="work-result"><section class="work"><h2>今回、AIに任せたこと</h2><dl class="plain-list"><div><dt>受け取ったもの</dt><dd>4店舗の売上表、返品表、<br>店舗・商品マスタ、価格表、店舗メモ</dd></div><div><dt>整理したこと</dt><dd>資料の揃い方、原行とその出所、<br>店舗や経理へ確認する質問</dd></div><div><dt>人が決めること</dt><dd>数量の空欄、重複・返品の採否、<br>値引きや税込など金額の扱い</dd></div></dl><p class="muted">この画面から店舗や経理へ連絡は送信しません。質問を確認し、担当者本人から確認してください。</p></section><section class="result" aria-labelledby="result-title"><h2 id="result-title">受け取れる成果</h2><p>資料の揃い方と、確認することの一覧</p><dl class="plain-list"><div><dt>対象・比較月の資料</dt><dd><strong>4店舗ともファイルあり</strong><br><small>4店舗 × 2か月の8ファイル</small></dd></div><div><dt>確認事項</dt><dd><strong>''',str(current_count),'''件</strong>（対象・比較月）<br><small>照合用の期間外を含めると''',str(len(issues)),'''件</small></dd></div></dl><p class="state">金額は未集計・人の検収待ち</p><a class="button primary" href="#questions">確認することを見る</a><p class="small muted">原行との照合など、自己検査''',str(verify['passed']),'''件を通過。<br>店舗の回答や人の検収を受けた状態ではありません。</p></section></div><section id="coverage" class="section"><div class="section-heading"><h2>4店舗の資料は揃っています</h2><a href="#files">全21ファイルを見る</a></div><p>ファイルの存在と記載範囲を確認しました。原行数には重複の疑いがある行も含まれます。<br>すべての取引が記録されているか、金額が正しいかの確認は完了していません。</p><div class="table-scroll" tabindex="0" role="region" aria-label="店舗別の資料一覧。狭い画面では横にスクロールできます"><table><caption>ファイル名による店舗別の揃い方</caption><thead><tr><th scope="col">店舗</th><th scope="col">9月・対象月</th><th scope="col">8月・比較月</th><th scope="col">原行で確認すること</th></tr></thead><tbody>''']
for st,name in store_names.items():
 cells=[]
 for m in ['2026-09','2026-08']:
  c=next(c for c in coverage if c['store_id']==st and c['month']==m)
  cells.append(f'<td>{link(c["source_file"],"ファイルあり")}<br><span class="small">原行 {c["raw_rows"]}行</span></td>')
 desc={'S01':'8月の同じ売上ID・同内容の行','S02':'対象・比較月の個別の確認事項は検出なし','S03':'8月の数量空欄、9月の単価と同じ売上ID','S04':'商品名・店舗名の対応、数量空欄、単価'}[st]
 parts.append(f'<tr><th scope="row">{h(name)}</th>{"".join(cells)}<td>{desc}</td></tr>')
parts+=['''</tbody></table></div><p class="small muted">「臨時売場」はオンラインの9月ファイルに記載されていますが、店舗マスタに対応がないため店舗を確定していません。元売上を照合できない返品3行は、店別に振り分けず確認事項に残しています。</p></section><section id="questions" class="section"><div class="section-heading"><h2>次に確認すること</h2><a href="business-v2/confirmation-items.csv" download>確認事項をCSVで保存</a></div><p>営業事務の担当者が、下の質問と原行を見て店舗・経理に確認します。<br>行の採否と回答は未記入です。同じ売上IDの行も、どれも削除していません。</p><form id="question-filters" class="filters" role="search"><div><label for="question-search">確認事項を探す</label><input id="question-search" type="search" placeholder="例：数量、返品、T005603"></div><div><label for="question-period">期間</label><select id="question-period"><option value="current">対象・比較月</option><option value="対象月">9月・対象月</option><option value="比較月">8月・比較月</option><option value="照合用・期間外">照合用・期間外</option><option value="all">すべて</option></select></div><div><label for="question-store">店舗</label><select id="question-store"><option value="all">すべての店舗</option>''']
for st,name in store_names.items():parts.append(f'<option value="{st}">{name}</option>')
parts+=['''<option value="unmapped">店舗未照合</option><option value="shared">全店共通</option></select></div><button type="reset">絞り込みを戻す</button></form><p id="question-count" class="count" aria-live="polite">全26件。各項目を開くと質問と元の数字を確認できます。</p><noscript><p class="notice">JavaScriptが無効のため、絞り込みは使えません。確認事項は全件表示しています。全明細は下のCSVや原資料から確認できます。</p></noscript><div id="question-list">''']
for q in issues:
 rows=[byref[x] for x in q['row_refs']];shared=q['category']=='monetary_policy';sc=q['stores'] or (['shared'] if shared else ['unmapped'])
 label='全店共通' if shared else '・'.join(store_names[x] for x in q['stores']) if q['stores'] else '店舗未照合'
 periods='・'.join(q['period_roles'])
 search=' '.join([q['issue_id'],q['title'],q['question'],label,periods]+[json.dumps(r['values'],ensure_ascii=False) for r in rows])
 parts.append(f'<details class="question" id="{q["issue_id"]}" data-periods="{h("|".join(q["period_roles"]))}" data-stores="{h("|".join(sc))}" data-search="{h(search)}"><summary><span class="q-title">{h(q["title"])}</span><span class="q-context">{h(label)}<br><small>{h(periods)}</small></span><span class="q-state">確認待ち</span></summary><div class="question-body"><p class="question-text">{h(q["question"])}</p><p><strong>確認先：</strong>{h(q["confirm_with"])}　<span class="muted">確認する人：営業事務本人</span></p>')
 if rows:
  parts.append('<div class="raw-records">')
  for row in rows:
   d=row['values'];parts.append(f'<article class="raw-record"><h3>{h(d.get("transaction_id",d.get("return_id")))}</h3><p class="source-location">{link(row["source_ref"])}</p><dl class="raw-values">')
   labels={'transaction_id':'売上ID','return_id':'返品ID','date':'日付','store_label':'店舗名','product_label':'商品名','quantity':'数量','unit_price_jpy':'販売時単価（円）','discount_jpy':'値引き欄（円）','channel':'販売経路','original_transaction_id':'元売上ID','return_date':'返品日','refund_jpy':'返金額（円）','reason':'理由'}
   for k,v in d.items():
    if k in ['transaction_id','return_id']:continue
    parts.append(f'<div><dt>{labels.get(k,k)}</dt><dd>{val(v)}</dd></div>')
   parts.append('</dl></article>')
  parts.append('</div>')
 if q.get('observed') and q['category']=='price_record_mismatch':parts.append(f'<p class="notice">販売時単価の原記載：{h(q["observed"]["recorded_unit_price_jpy"])}円／価格表の原記載：{h(q["observed"]["reference_unit_price_jpy"])}円。記載の一致を確認したもので、差額計算や訂正はしていません。</p>')
 if q['evidence_refs']:parts.append('<p class="small">照合に使った資料：'+'、'.join(link(ref) for ref in q['evidence_refs'])+'</p>')
 parts.append(f'<p class="small muted">確認番号 {q["issue_id"]} · 回答なし／採否は未判定</p></div></details>')
parts+=['''</div><p id="question-empty" class="notice" hidden>一致する確認事項はありません。キーワードを短くするか、「絞り込みを戻す」を押してください。</p><p class="small muted">金額計算の条件は全店共通の確認事項です。7月の売上や期間外の返品は「照合用・期間外」から確認できます。</p></section><section id="evidence" class="section"><h2>根拠と全明細を確認する</h2><p>元の数字、表記、空欄をそのまま保持しています。表示上の「空欄（原記載）」は、元資料の空欄を示します。<br>販売時単価・値引き欄・返金額は原記載で、ここから売上金額を計算していません。</p><div class="downloads"><a href="business-v2/sales-original-rows.csv" download>売上5,770行をCSVで保存</a><a href="business-v2/returns-original-rows.csv" download>返品72行をCSVで保存</a><a href="business-v2/rows-to-confirm.csv" download>確認対象の35行を保存</a><a href="sources.html">原資料21ファイルを読む</a></div><details class="detail-block"><summary>画面で全明細を検索する</summary><div class="detail-body"><p class="small">1ページ50行ずつ表示します。初期表示は対象月・比較月です。期間外の行も「すべての期間」で検索できます。</p><form id="row-filters" class="filters" role="search"><div><label for="row-search">ID・店舗名・商品名で探す</label><input type="search" id="row-search" placeholder="例：T005603、秋のひと休みセット"></div><div><label for="row-period">期間</label><select id="row-period"><option value="current">対象・比較月</option><option value="対象月">9月・対象月</option><option value="比較月">8月・比較月</option><option value="照合用・期間外">照合用・期間外</option><option value="all">すべての期間</option></select></div><div><label for="row-kind">資料</label><select id="row-kind"><option value="all">売上・返品</option><option value="売上">売上</option><option value="返品">返品</option></select></div><button type="reset">絞り込みを戻す</button></form><p id="row-count" class="count" aria-live="polite">画面検索にはJavaScriptが必要です。CSVと原資料はそのまま閲覧できます。</p><div class="table-scroll" tabindex="0" role="region" aria-label="全明細。横にスクロールできます"><table id="rows-table"><caption>原記載の一覧</caption><thead><tr><th scope="col">種類・ID</th><th scope="col">日付・期間</th><th scope="col">店舗名／元売上ID</th><th scope="col">商品名／理由</th><th scope="col">数量</th><th scope="col">単価／返金額（円）</th><th scope="col">値引き欄（円）</th><th scope="col">元資料</th></tr></thead><tbody id="rows-body"></tbody></table></div><div class="pager"><button id="row-prev" type="button" disabled>前の50行</button><span id="row-page"></span><button id="row-next" type="button" disabled>次の50行</button></div></div></details><details class="detail-block"><summary>店舗メモに記載されていること</summary><div class="detail-body"><p>掲載や改装の記録であり、売上への影響や因果関係を証明する資料ではありません。</p>''']
for n in notes:parts.append(f'<p class="source-note">{h(n["raw_text"])}<br>{link(n["source_ref"],"元のメモを見る")}</p>')
parts+=['''</div></details><details class="detail-block" id="files"><summary>読み込んだ全21ファイル</summary><div class="detail-body"><p>2026年7月分は返品等の照合用に保持しています。対象月・比較月とは分けて表示します。</p><ul class="file-list">''']
for f in inventory:parts.append('<li>'+link(f['source_file'])+(f'<span>{f["csv_rows"]:,}行</span>' if f['csv_rows'] is not None else '<span>資料本文</span>')+'</li>')
parts+=['''</ul></div></details><details class="detail-block"><summary>自己検査の範囲と、残っている確認</summary><div class="detail-body"><p><strong>自己検査28件が成功。</strong>全CSV5,980行・46,918セルの原記載、原行位置、空欄、期間、質問との対応、返品の照合、入力の変更がないことを確認しました。</p><p>元資料・定義は変更せず、前の結果を残して新しく保存しています。原行の採否、質問への回答、人の検収は未実施です。金額の合計・差額・増減率・暫定計算は行っていません。</p><p>資料があることは、資料外の取引まで網羅していることを意味しません。この画面の実ブラウザでの表示・操作確認と独立検算は、別担当の最終確認に引き継ぎます。</p><div class="downloads"><a href="business-v2/review.md">確認メモを読む</a><a href="business-v2/summary.json">整理結果の記録</a><a href="business-v2/file-inventory.json">原資料の照合記録</a></div></div></details></section><section class="next-step"><h2>確認が終わったら</h2><p>営業事務の担当者が回答と根拠を記録し、店舗・経理からの指摘が反映されたことを確認します。<br>金額の扱いが決まった後に、店別・全体の売上をまとめる段階へ進みます。</p><a href="#questions">確認事項に戻る</a></section></main><footer class="container"><p>こもれび商店の架空資料による模擬例。人の検収は未実施です。</p><p class="small">売上整理担当 · 対象 2026年9月／比較 2026年8月 · 作成 2026年11月5日</p></footer>''']
# Reduced data for browser search, raw values unmodified.
rows=[{'kind':'売上','source_ref':r['source_ref'],'period_role':r['period_role'],'values':r['values']} for r in sales]+[{'kind':'返品','source_ref':r['source_ref'],'period_role':r['period_role'],'values':r['values']} for r in returns]
blob=json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
parts.append('<script type="application/json" id="raw-row-data">'+blob+'</script><script src="dashboard.js" defer></script></body></html>')
put('index.html',''.join(parts))
source=[head.replace('<title>売上資料の確認整理 | AI社員の仕事案内</title>','<title>原資料を読む | 売上資料の確認整理</title>'),'<main id="main" class="container source-page"><p><a href="index.html#evidence">確認整理の画面に戻る</a></p><h1>原資料を読む</h1><p class="intro">今回読み込んだ21ファイルの原文です。左端は原資料の行番号です。<br>記載された計算条件は資料由来の情報であり、今回の金額計算には適用していません。</p><nav aria-label="原資料の目次" class="source-toc"><ul>']
for f in inventory:source.append(f'<li><a href="#{sid(f["source_file"])}">{h(f["source_file"].replace("inputs/",""))}</a></li>')
source.append('</ul></nav>')
for f in inventory:
 p=f['source_file'];t=(W/p).read_text(encoding='utf-8-sig')
 assert hashlib.sha256((W/p).read_bytes()).hexdigest()==f['sha256']
 source.append(f'<section class="source-file" id="{sid(p)}"><div class="section-heading"><h2>{h(p.replace("inputs/",""))}</h2><a href="#main">資料の目次へ</a></div><div class="source-lines">')
 for ln,line in enumerate(t.splitlines(),1):source.append(f'<div class="source-line" id="{sid(p+":L"+str(ln))}"><a class="line-number" href="#{sid(p+":L"+str(ln))}" aria-label="{ln}行目">{ln}</a><code>{h(line) or "&#160;"}</code></div>')
 source.append('</div></section>')
source.append('</main><footer class="container"><p><a href="index.html">売上資料の確認整理に戻る</a></p></footer></body></html>')
put('sources.html',''.join(source))
if UI_REVISION:
 font=(FONT_DIR/'NotoSansJP.ttf').read_bytes()
 assert hashlib.sha256(font).hexdigest()==FONT_SHA256
 baseline=R/'ui-before-20261106'/('outputs/'+RUN+'/styles.css')
 css=baseline.read_text()
 css+='\n/* ui-revision-20261106: unmodified Noto Sans JP; see bundled OFL and provenance. */\n'
 css+='@font-face{font-family:"Noto Sans JP";font-style:normal;font-weight:100 900;font-display:swap;src:url("data:font/ttf;base64,'+base64.b64encode(font).decode('ascii')+'") format("truetype");}\n'
 css+='h1,h2,h3,.brand,.q-title,.detail-block>summary{font-family:"Noto Sans JP","Hiragino Kaku Gothic ProN","Hiragino Sans","Yu Gothic",Meiryo,sans-serif;}\n'
 put('styles.css',css)
 for original,dest in [('NotoSansJP-OFL.txt','NotoSansJP-OFL.txt'),('README.md','NotoSansJP-README.md')]:
  with (O/dest).open('xb') as f:f.write((FONT_DIR/original).read_bytes())
print(json.dumps({'html_created':['index.html','sources.html'],'raw_browser_rows':len(rows),'issues_rendered':len(issues),'current_period_issues':current_count,'source_files':len(inventory)},ensure_ascii=False))
