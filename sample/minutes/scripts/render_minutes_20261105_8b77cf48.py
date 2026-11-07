#!/usr/bin/env python3
"""Offline HTML presentation of the already computed current-run result."""
import argparse, base64, collections, hashlib, html, json, pathlib
W=pathlib.Path(__file__).resolve().parents[1]
RUN='minutes-20261105T065542Z-8b77cf48'
O=W/'outputs'/RUN
R=W/'records/runs'/RUN
PREFIX='KOMOREBI-EVENT-2026_meeting-08_2026-10-12_created-2026-11-05'
DATA=O/(PREFIX+'.json')
d=json.loads(DATA.read_text());m=d['metrics'];source={x['statement_id']:x for x in d['statements']}
entry=PREFIX+'.html'
parser=argparse.ArgumentParser(description='保存済み業務JSONの表示のみ生成。業務計算は行わない。')
parser.add_argument('--ui-revision-20261106',action='store_true')
parser.add_argument('--font-dir',type=pathlib.Path)
args=parser.parse_args()
revision=args.ui_revision_20261106
V=R/'ui-revision-20261106'
font_css=''
font_notice=''
font_csp=''
if revision:
    before=json.loads((V/'before.json').read_text())
    assert before['run_id']==RUN
    assert args.font_dir is not None
    font_dir=args.font_dir.resolve()
    assert str(font_dir)==before['font_source']['directory']
    font_bytes=(font_dir/'NotoSansJP.ttf').read_bytes()
    font_hash=hashlib.sha256(font_bytes).hexdigest()
    assert font_hash==before['font_source']['files']['NotoSansJP.ttf']
    assert font_hash=='c2f3b4d463500a2ddcd3849cded1fceeb9fd6d1c32e6cbecd568453ba50fc68f'
    for target in before['targets']:
        if target['path'].endswith('.py'):continue
        assert hashlib.sha256(pathlib.Path(target['path']).read_bytes()).hexdigest()==target['sha256'],target['path']
    font_css='''/* Noto Sans JP variable font / SIL OFL 1.1. Source and license: NotoSansJP-README.md, NotoSansJP-OFL.txt. */
@font-face{font-family:"Noto Sans JP";src:url("data:font/ttf;base64,'''+base64.b64encode(font_bytes).decode('ascii')+'''") format("truetype");font-style:normal;font-weight:100 900;font-display:swap}
h1,h2,h3,h4,h5,h6,.brand{font-family:"Noto Sans JP","Hiragino Kaku Gothic ProN","Yu Gothic",Meiryo,sans-serif}
'''
    font_csp='font-src data:; '
    font_notice='<p>表示修正版：2026年11月6日。業務結果は2026年11月5日作成のままです。</p><p>見出しの書体：Noto Sans JP · <a href="NotoSansJP-README.md">フォントの由来</a> · <a href="NotoSansJP-OFL.txt">SIL Open Font License 1.1</a></p>'
    for source_name,output_name in [('NotoSansJP-OFL.txt','NotoSansJP-OFL.txt'),('README.md','NotoSansJP-README.md')]:
        raw=(font_dir/source_name).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==before['font_source']['files'][source_name]
        with (O/output_name).open('xb') as f:f.write(raw)
e=lambda x:html.escape(str(x),quote=True)
def put(name,text):
    if revision:
        if name=='filter.js':
            assert (O/name).read_bytes()==text.encode('utf-8'),'JavaScriptは変更範囲外'
            return
        assert name in {entry,'evidence.html','styles.css'}
        if name=='styles.css':text=font_css+text
        with (O/name).open('w') as f:f.write(text)
        return
    with (O/name).open('x') as f:f.write(text)
def ref(ids):
    return '<span class="refs">'+''.join('<a href="evidence.html#'+x.lower()+'">'+e(source[x]['meeting_date'][5:]+' '+x)+'</a>' for x in ids)+'</span>'
def state(text,warning=False):return '<span class="state'+(' warning' if warning else '')+'">'+e(text)+'</span>'
def start(title,bodyclass=''):
    return f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="架空の販売会メモから、現行の決定、人別の作業と確認待ちを原文に結び付けた引継ぎ資料。">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; {font_csp}base-uri 'none'; form-action 'none'; connect-src 'none'">
<title>{e(title)} — こもれび体験販売会</title><link rel="stylesheet" href="styles.css"><script src="filter.js" defer></script></head>
<body class="{bodyclass}"><a class="skip" href="#main">本文へ進む</a>
<header class="masthead"><div class="masthead-inner"><a class="brand" href="{entry}">会議を引き継ぐ</a><span>AI社員の仕事案内</span><span class="demo">架空資料による実演</span></div></header>'''
footer='''<footer class="footer"><p>このまとめは架空の試験資料です。自己検査済み・人の検収待ち。</p><p>取りまとめ事務本人が確認した後、欠席者へ渡してください。予定表への登録と通知は担当本人が行います。</p>'''+font_notice+'''<a href="#main">ページの先頭へ戻る</a></footer></body></html>'''

page=[start('誰が、次に何をするか。'),f'''<main id="main" tabindex="-1"><div class="page-intro">
<h1>誰が、次に何をするか。</h1><p class="lead">8回の会議から、今の決定と人ごとの作業を引き継ぎます。</p>
<p class="meta">こもれび体験販売会 · 第8回 2026年10月12日まで<br>期限確認の基準日 2026年10月15日 · 作成日 2026年11月5日</p>
</div><div class="overview"><section aria-labelledby="work-heading"><h2 id="work-heading">このAI社員に任せた仕事</h2><p>会議メモを日付順に読み、変更された担当や期限、完了した作業を整理しました。</p>
<dl class="request-list"><div><dt>渡したもの</dt><dd>架空の会議メモ 全8回</dd></div><div><dt>整理したこと</dt><dd>今の決定、人別作業、変更の経緯</dd></div><div><dt>人が行うこと</dt><dd>責任者への確認と欠席者への受渡し</dd></div></dl>
<p class="small muted">原文にない担当・期限を決めず、確認待ちを残しています。</p></section>
<section class="result-overview" aria-labelledby="result-heading"><h2 id="result-heading">引継ぎの準備ができました</h2><p>未了の作業は<strong>{m['open_actions']}件</strong>。完了{m['completed_actions']}件と取消{m['cancelled_actions']}件を分けて残しました。</p>
<ul class="plain-list"><li>担当・期限の食い違いは、両方の記録を併記</li><li>会場は仮想文化ホール。旧会場の配布メモは要確認</li><li>責任者への確認事項は{m['confirmation_items']}件</li></ul>
<p>{state('自己検査済み・人の検収待ち',True)}</p><a class="button" href="#actions">人ごとの作業を見る</a><a class="text-action" href="#questions">確認事項を読む</a></section></div>
<nav class="contents" aria-label="この資料の目次"><a href="#actions">人別の作業</a><a href="#questions">確認事項</a><a href="#decisions">今の決定</a><a href="#closed">完了・取消</a><a href="#history">変更の経緯</a><a href="evidence.html">会議の原文</a></nav>
<section id="actions" class="section" aria-labelledby="actions-heading"><div class="section-heading"><div><h2 id="actions-heading">人ごとの今やること</h2><p>完了・取消の記録がない16件です。進捗の記載と完了の確認は区別しています。</p></div><a class="download" href="actions.csv" download>作業一覧を保存（CSV）</a></div>
<div class="date-note"><strong>2026年10月15日を基準に判定</strong><p>期限超過{m['overdue']}件 / 当日期限{m['due_today']}件 / 基準日後{m['future_due']}件。期限の食い違い{m['due_conflicts']}件と期限未定{m['unknown_open_due']}件は判定を保留しています。</p><p class="small">当日期限は超過にしません。基準日後という表示は、当日の進捗確認を意味しません。</p></div>
<form class="filters js-only" data-filter-for="actions-list" role="search"><div class="search-field"><label for="action-search">作業・担当・発言IDで探す</label><input id="action-search" type="search" data-query placeholder="例：案内、広報担当、A09"></div><div><label for="owner-filter">担当を選ぶ</label><select id="owner-filter" data-owner><option value="">すべての担当</option>''']
for owner in sorted({x['owner'] or '担当未定' for x in d['actions'] if x['is_open']}):page.append('<option>'+e(owner)+'</option>')
page+=['''</select></div><button type="reset" class="reset">絞込みを解除</button><p class="filter-count" data-count role="status" aria-live="polite">16件を表示</p></form><noscript><p>絞込みはJavaScriptが有効なときに使えます。全件はこのまま読めます。</p></noscript><div id="actions-list">''']
owners=sorted({x['owner'] or '担当未定' for x in d['actions'] if x['is_open']})
for owner in owners:
    items=[x for x in d['actions'] if x['is_open'] and (x['owner'] or '担当未定')==owner]
    page+=['<section class="person-group" data-group><h3>'+e(owner)+'<span class="small muted">元の記録・正式変更による担当</span></h3><ul class="task-list">']
    for x in items:
        owners_for=[x['owner'] or '担当未定']+[v['value'] for v in x.get('owner_candidates',[]) if v['value']!=x['owner']]
        search=' '.join([x['id'],x['title'],*owners_for,*x['evidence']])
        due=' / '.join(y['value'] for y in x['due_candidates']) if 'due_candidates' in x else (x['due'] or '未定')
        warning=x['deadline_status']=='矛盾・要確認' or x['assignment_status'] in ('正式変更未確認','未定') or x['due'] is None
        page.append('<li class="task" data-item data-owner="'+e('|'.join(owners_for))+'" data-search="'+e(search)+'" id="'+x['id']+'"><div class="task-title"><h4>'+e(x['title'])+'</h4><span class="item-id">'+x['id']+'</span></div><div class="task-body"><div><p class="deadline"><span>期限</span> '+e(due)+'</p>')
        if 'due_candidates' in x:page.append('<p class="attention">期限が食い違っています。正式な変更かを企画責任者へ確認してください。</p>')
        if 'owner_candidates' in x:page.append('<p class="attention">元の担当は広報担当。販売担当へ変更という伝聞があり、責任者の確認待ちです。</p>')
        if x['owner'] is None:page.append('<p class="attention">担当は未定です。企画責任者への確認が必要です。</p>')
        if x['due'] is None:page.append('<p class="attention">期限は未定です。企画責任者への確認が必要です。</p>')
        if x['id']=='A20':page.append('<p class="small muted">10月8日に下書きしたとの発言あり。正式な完了報告は未記録。 <a href="evidence.html#m07-006">発言を読む</a></p>')
        if x['id']=='A02':page.append('<p class="small muted">10月3日に新会場名の紙面を作り直したとの発言あり。正式な完了報告は未記録。 <a href="evidence.html#m06-003">発言を読む</a></p>')
        if x['id']=='A06':page.append('<p class="small muted">10月3日に試作表の記載あり。正式な完了報告は未記録。 <a href="evidence.html#m06-006">発言を読む</a></p>')
        page.append('</div>'+state(x['due_assessment'],warning)+'</div><div class="task-evidence"><span>根拠</span>'+ref(x['evidence'])+'</div></li>')
    page.append('</ul></section>')
page+=['''<p class="empty" data-empty hidden>条件に合う作業が見つかりません。言葉を短くするか、絞込みを解除してください。</p></div></section>''',f'''<section id="questions" class="section" aria-labelledby="questions-heading"><div class="section-heading"><div><h2 id="questions-heading">責任者へ確認すること</h2><p>{m['confirmation_items']}件の確認待ちです。取りまとめ事務本人が受渡し前に確認してください。</p></div></div><ol class="question-list">''']
for q in d['confirmations']:
    page+=['<li id="'+q['id']+'"><div class="question-label">'+state(q['kind'],True)+' <span class="item-id">'+e(q['item_id'] or '対象不明')+'</span></div><h3>'+e(q['question'])+'</h3><p>'+e(q['impact'])+'</p><p class="small muted">確認先：'+e(q['confirm_with'])+' / 確認する人：'+e(q['requester'] or '未割当')+'</p>'+ref(q['evidence'])+'</li>']
page+=['</ol></section><section id="decisions" class="section" aria-labelledby="decisions-heading"><h2 id="decisions-heading">今決まっていること</h2><p>正式な決定と変更に基づく12項目です。提案や伝聞で上書きしていません。</p><dl class="decisions">']
for x in d['decisions']:
    page+=['<div id="'+x['id']+'"><dt>'+e(x['topic'])+'<span class="item-id">'+x['id']+'</span></dt><dd><strong>'+e(x['value'])+'</strong>'+ref([x['current_source']])+'</dd></div>']
page+=['</dl><p class="date-note">会場の正式決定は仮想文化ホールです。駅前交流室と書かれた配布済み旧版との混在は、<a href="#Q04">確認事項として残しています</a>。</p></section><section id="proposals" class="section"><h2>まだ決まっていない案と、撤回した案</h2><ul class="proposal-list">']
for x in d['proposals']:page+=['<li id="'+x['id']+'"><p>'+state(x['status'],x['status']!='撤回')+' <span class="item-id">'+x['id']+'</span></p><p>'+e(x['proposal'])+'</p>'+ref(x['evidence'])+'</li>']
page+=['</ul></section><section id="closed" class="section"><h2>完了・取消は、別に残す</h2><p>次に行う作業とは分けています。完了した作業をやり直す指示ではありません。</p><div class="table-wrap" role="region" aria-label="完了と取消の一覧。横にスクロールできます" tabindex="0"><table><caption>完了6件・取消2件</caption><thead><tr><th scope="col">作業</th><th scope="col">担当</th><th scope="col">状態</th><th scope="col">根拠</th></tr></thead><tbody>']
for x in d['actions']:
    if x['is_open']:continue
    page+=['<tr id="'+x['id']+'"><th scope="row"><span class="item-id">'+x['id']+'</span> '+e(x['title'])+'</th><td>'+e(x['owner'] or '未定')+'</td><td>'+state(x['status'])+'</td><td>'+ref([x['status_source']])+'</td></tr>']
page+=['</tbody></table></div></section><section id="history" class="section"><h2>何が変わったかを辿る</h2><p>担当・期限の変更と、決定・完了・取消・提案撤回の経緯です。</p><div class="table-wrap" role="region" aria-label="変更履歴。横にスクロールできます" tabindex="0"><table><caption>会議順の変更履歴</caption><thead><tr><th scope="col">会議日</th><th scope="col">対象</th><th scope="col">変更前</th><th scope="col">変更後</th><th scope="col">区分・根拠</th></tr></thead><tbody>']
labels={'value':'決定内容','owner':'担当','due':'期限','status':'状態'}
for x in d['changes']:
    page+=['<tr><td>'+e(x['meeting_date'])+'</td><th scope="row">'+e(x['item_id']+' · '+labels[x['field']])+'</th><td>'+e(x['before'] if x['before'] is not None else '未定')+'</td><td>'+e(x['after'])+'</td><td>'+e(x['event'])+ref([x['statement_id']])+'</td></tr>']
page+=['</tbody></table></div></section><section id="records" class="section"><h2>原文と確認記録</h2><p>気になる項目から発言の日付・行・原文章へ辿れます。全発言と、背景の協議も保持しました。</p><div class="record-links"><a class="button" href="evidence.html">8回の会議の原文を読む</a><a href="'+PREFIX+'.md">文書版（Markdown）</a><a href="'+PREFIX+'.json">全結果（JSON）</a><a href="self-check.json">業務の自己検査</a><a href="design-verification.json">画面の検査範囲</a></div><details><summary>自己検査の範囲と、まだ確認していないこと</summary><div class="details-body"><p>原行との照合、状態と件数の再集計など241項目を処理担当が自己検査しました。独立検算や人の検収ではありません。</p><p>画面は静的な構造・リンク・配色の検査を行います。実ブラウザでのデスクトップ・狭い画面・キーボード・検索操作の確認は、このworkerでは実施していません。</p><p>原メモにない進捗や回答は把握できません。原材料情報の不足など、背景の協議は原文ページに保持し、新しい正式宿題に変えていません。</p></div></details></section></main>',footer]
put(entry,''.join(page))

ev=[start('会議の原文と判断','evidence-page'),'<main id="main" tabindex="-1"><div class="page-intro"><h1>決めた発言まで、辿る。</h1><p class="lead">全8回・140発言の原文、行番号と今回の判断です。</p><p class="meta">2026年10月12日 第8回まで · 架空案件 KOMOREBI-EVENT-2026</p><a class="text-action" href="'+entry+'">人別作業と決定のまとめへ戻る</a></div><div class="date-note"><p>原文はそのまま表示しています。分類と関連付けは今回のAI整理です。背景の案や懸念を、正式な決定や担当割当として扱っていません。</p></div><form class="filters js-only" data-filter-for="evidence-list" role="search"><div class="search-field"><label for="evidence-search">原文・発言ID・作業IDで探す</label><input id="evidence-search" type="search" data-query placeholder="例：会場、A09、M08-032"></div><div><label for="meeting-filter">会議を選ぶ</label><select id="meeting-filter" data-owner><option value="">すべての会議</option>']
for f in d['source_files']:ev+=['<option value="'+str(f['meeting'])+'">第'+str(f['meeting'])+'回 · '+f['meeting_date']+'</option>']
ev+=['</select></div><button type="reset" class="reset">絞込みを解除</button><p class="filter-count" data-count role="status" aria-live="polite">140件を表示</p></form><nav class="meeting-nav" aria-label="会議ごとの原文">']
for f in d['source_files']:ev+=['<a href="#meeting-'+str(f['meeting'])+'">第'+str(f['meeting'])+'回 '+f['meeting_date'][5:]+'</a>']
ev+=['</nav><div id="evidence-list">']
for f in d['source_files']:
    ev+=['<section class="meeting-section" data-group id="meeting-'+str(f['meeting'])+'"><h2>第'+str(f['meeting'])+'回 · '+f['meeting_date']+'</h2><p><a href="../../'+f['path']+'">原本ファイルを開く</a> · '+str(len(f['statements']))+'発言</p>']
    for sid in f['statements']:
        s=source[sid];search=' '.join([sid,s['quote'],s['classification'],*s['linked_items']])
        ev+=['<article class="statement" id="'+sid.lower()+'" data-item data-owner="'+str(f['meeting'])+'" data-search="'+e(search)+'"><div class="statement-heading"><h3>'+sid+'</h3><span>'+str(s['line'])+'行</span>'+state(s['classification'],'矛盾' in s['classification'] or '不明' in s['classification'])+'</div><blockquote>'+e(s['quote'])+'</blockquote><div class="judgment"><p><strong>今回の判断</strong> '+e(s['effect'])+'</p>']
        if s['linked_items']:ev+=['<p>関連項目：'+''.join('<a href="'+entry+'#'+x+'">'+x+'</a> ' for x in s['linked_items'])+'</p>']
        ev+=['</div></article>']
    ev+=['</section>']
ev+=['<p class="empty" data-empty hidden>条件に合う発言が見つかりません。言葉を短くするか、絞込みを解除してください。</p></div></main>',footer]
put('evidence.html',''.join(ev))

put('styles.css','''
:root{--ink:#153e4b;--paper:#f7f6f0;--accent:#b84624;--soft:#e7ece7;--muted:#4c626a;--line:#bdc9c7;--warning-bg:#f7e8d6;--warning-ink:#773417;--white:#fff;--focus:#b84624;font-family:"Hiragino Kaku Gothic ProN","Yu Gothic",Meiryo,sans-serif;color:var(--ink);background:var(--paper);font-size:16px;line-height:1.8}
*{box-sizing:border-box}body{margin:0}html{scroll-padding-top:1.25rem}a{color:var(--ink);text-underline-offset:.22em;text-decoration-thickness:1px}a:hover{color:var(--accent);text-decoration-thickness:2px}a:active{opacity:.8}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible,[tabindex]:focus-visible{outline:3px solid var(--focus);outline-offset:4px}::selection{background:var(--ink);color:var(--white)}input{caret-color:var(--accent)}button,input,select{font:inherit;color:inherit}button{cursor:pointer}button:disabled{cursor:not-allowed;opacity:.6}p{margin:0 0 1rem;max-width:72ch}h1,h2,h3,h4{line-height:1.5;text-wrap:balance}h1{font-size:2.875rem;letter-spacing:-.025em;margin:0 0 .65rem;font-weight:700}h2{font-size:1.875rem;letter-spacing:-.015em;margin:0 0 1rem}h3{font-size:1.25rem;margin:0 0 .65rem}h4{font-size:1.125rem;margin:0}strong{font-weight:700}.small,.meta{font-size:.875rem}.muted,.meta{color:var(--muted)}.meta{font-variant-numeric:tabular-nums}.lead{font-size:1.1875rem;line-height:1.85}.skip{position:absolute;left:1rem;top:-6rem;background:var(--white);padding:1rem;z-index:3}.skip:focus{top:1rem}.masthead{background:var(--ink);color:var(--white)}.masthead-inner{max-width:1320px;min-height:84px;margin:auto;padding:20px 40px;display:flex;align-items:center;gap:32px}.brand{font-size:1.375rem;font-weight:700;color:var(--white);text-decoration:none}.brand:hover{color:var(--white);text-decoration:underline}.demo{margin-left:auto;font-size:.875rem}.masthead :focus-visible{outline-color:var(--white)}main{max-width:1280px;padding:40px 40px 64px;margin:auto}.page-intro{margin-bottom:36px}.page-intro .meta{margin-top:18px;margin-bottom:0}.overview{display:grid;grid-template-columns:45fr 55fr;gap:52px;align-items:start;margin:36px 0 44px}.overview h2{font-size:1.5rem}.request-list{margin:24px 0}.request-list>div{display:grid;grid-template-columns:7rem 1fr;gap:18px;border-bottom:1px solid var(--line);padding:16px 0}.request-list dt{font-weight:700}.request-list dd{margin:0}.result-overview{background:var(--soft);padding:28px 32px}.result-overview p{margin-bottom:14px}.plain-list{padding-left:1.2em;margin:16px 0 20px}.plain-list li{margin:6px 0}.button{display:inline-block;background:var(--ink);color:var(--white);padding:13px 22px;border:1px solid var(--ink);border-radius:4px;text-decoration:none;font-weight:700}.button:hover{background:#24515d;color:var(--white);text-decoration:underline}.text-action{display:inline-block;margin:12px 0 0 18px}.contents{display:flex;flex-wrap:wrap;gap:12px 30px;border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:18px 0;margin-bottom:12px}.contents a{font-weight:700;text-decoration:none}.contents a:first-child{color:var(--accent)}.contents a:hover{text-decoration:underline}.section{padding-top:44px;margin-top:12px}.section-heading{display:flex;align-items:baseline;gap:24px;justify-content:space-between}.section-heading p{margin-bottom:20px}.download{white-space:nowrap;font-size:.875rem}.date-note{background:var(--soft);padding:18px 24px;margin:12px 0 24px}.date-note p{margin:4px 0}.filters{display:flex;align-items:end;gap:16px;flex-wrap:wrap;margin:24px 0}.js-only{display:none}.js .js-only{display:flex}.filters label{display:block;font-size:.875rem;font-weight:700;margin-bottom:6px}.search-field{flex:1 1 300px}.filters input,.filters select{height:46px;border:1px solid var(--muted);background:var(--white);padding:6px 12px;border-radius:4px;max-width:100%}.filters input{width:100%}.filters input::placeholder{color:var(--muted);opacity:1}.reset{height:46px;border:1px solid var(--muted);border-radius:4px;padding:6px 16px;background:transparent}.reset:hover{background:var(--soft)}.reset:active{background:#d8e1dc}.filter-count{flex-basis:100%;font-size:.875rem;margin:0;color:var(--muted)}.person-group{margin:32px 0}.person-group>h3{padding:12px 0;border-bottom:2px solid var(--ink);display:flex;flex-wrap:wrap;align-items:baseline;gap:14px}.person-group>h3 span{font-weight:400}.task-list,.proposal-list{list-style:none;padding:0;margin:0}.task{border-bottom:1px solid var(--line);padding:22px 0}.task-title{display:flex;align-items:baseline;justify-content:space-between;gap:16px}.item-id{font-size:.8125rem;font-variant-numeric:tabular-nums;color:var(--muted);font-weight:400;white-space:nowrap}.task-body{display:flex;justify-content:space-between;gap:24px;align-items:start;margin-top:10px}.task-body>div{min-width:0}.task-body p{margin:0 0 4px}.deadline{font-variant-numeric:tabular-nums}.deadline>span{color:var(--muted);margin-right:10px;font-size:.875rem}.attention{color:var(--warning-ink);font-weight:700}.state{display:inline-block;flex-shrink:0;font-size:.8125rem;padding:3px 10px;border:1px solid var(--line);background:var(--soft);border-radius:3px;max-width:100%;font-weight:500;line-height:1.7}.state.warning{background:var(--warning-bg);color:var(--warning-ink);border-color:#cbbba9}.task-evidence{display:flex;gap:12px;align-items:baseline;margin-top:10px;font-size:.8125rem;color:var(--muted)}.refs{display:inline-flex;flex-wrap:wrap;gap:4px 14px;font-size:.8125rem;font-variant-numeric:tabular-nums}.refs a{display:inline-block}.empty{background:var(--soft);padding:24px}.question-list{list-style:none;padding:0;margin:24px 0}.question-list>li{padding:24px 0;border-top:1px solid var(--line)}.question-list h3{font-size:1.125rem;max-width:64ch;margin:12px 0 8px}.question-list p{margin:4px 0 8px}.question-label{display:flex;align-items:center;gap:12px}.decisions{display:grid;grid-template-columns:1fr 1fr;column-gap:40px;margin:24px 0}.decisions>div{border-top:1px solid var(--line);padding:18px 0;min-width:0}.decisions dt{display:flex;justify-content:space-between;gap:12px;color:var(--muted);font-size:.875rem}.decisions dd{margin:6px 0 0}.decisions dd strong{display:block;font-size:1.125rem;margin-bottom:8px}.proposal-list>li{border-top:1px solid var(--line);padding:22px 0}.proposal-list p{margin-bottom:8px}.table-wrap{overflow-x:auto;margin:20px 0;max-width:100%;border-top:1px solid var(--ink)}table{border-collapse:collapse;width:100%;font-size:.9375rem;min-width:680px;text-align:left}caption{text-align:left;padding:12px 14px;color:var(--muted);font-size:.875rem}th,td{vertical-align:top;padding:14px;border-bottom:1px solid var(--line)}thead th{background:var(--soft);font-weight:700;white-space:nowrap}tbody th{font-weight:500}td{font-variant-numeric:tabular-nums}td .refs{display:flex;margin-top:5px}#history table{min-width:850px}.record-links{display:flex;gap:18px 26px;align-items:center;flex-wrap:wrap;margin:24px 0}details{margin-top:24px;border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:18px 0}summary{cursor:pointer;font-weight:700}summary:hover{color:var(--accent)}.details-body{padding:20px 0 0}.footer{background:var(--soft);padding:32px max(40px,calc((100vw - 1200px)/2));font-size:.875rem}.footer p{margin-bottom:8px}.footer a{display:inline-block;margin-top:10px}.evidence-page main{max-width:1100px}.evidence-page .text-action{margin-left:0}.meeting-nav{display:flex;flex-wrap:wrap;gap:10px 24px;margin:28px 0}.meeting-nav a{font-size:.9375rem}.meeting-section{margin-top:44px}.statement{border-top:1px solid var(--line);padding:24px 0}.statement-heading{display:flex;gap:12px;flex-wrap:wrap;align-items:baseline}.statement-heading h3{font-size:1rem;font-variant-numeric:tabular-nums;margin:0}.statement-heading>span:not(.state){font-size:.8125rem;color:var(--muted)}blockquote{margin:16px 0;font-size:1.0625rem;max-width:72ch;line-height:1.95;overflow-wrap:anywhere}.judgment{background:var(--soft);padding:12px 18px;font-size:.875rem}.judgment p{margin:0}.judgment p+p{margin-top:8px}:target{scroll-margin-top:24px}.statement:target,.task:target,.question-list>li:target{background:#efeadd;outline:1px solid #b7b4a4;outline-offset:8px}[hidden]{display:none!important}
@media(max-width:850px){.masthead-inner{padding:18px 24px;gap:18px}.masthead-inner>span:not(.demo){display:none}main{padding:30px 24px 48px}h1{font-size:2.125rem}h2{font-size:1.625rem}.overview{grid-template-columns:1fr;gap:20px;margin-top:28px}.result-overview{padding:24px}.section-heading{display:block}.download{display:inline-block;margin:0 0 16px}.decisions{column-gap:24px}.footer{padding:28px 24px}}
@media(max-width:560px){.masthead-inner{padding:16px 20px;min-height:76px;align-items:start;gap:8px;flex-direction:column}.brand{font-size:1.25rem}.demo{margin:0;font-size:.8125rem}main{padding:28px 20px 40px}h1{font-size:2rem}.lead{font-size:1.0625rem}.overview{gap:18px}.request-list>div{grid-template-columns:6rem 1fr;gap:12px}.result-overview{padding:22px}.text-action{margin:12px 0 0;display:block}.contents{gap:10px 20px}.section{padding-top:32px}.task-body{display:block}.task-body .state{margin-top:6px}.task-evidence{display:block}.task-evidence>span:first-child{display:block;margin-bottom:4px}.filters{gap:14px}.filters>div:not(.search-field){flex:1}.filters select{width:100%}.search-field{flex-basis:100%}.reset{padding-inline:12px}.decisions{grid-template-columns:1fr}.date-note{padding:16px 18px}.question-list h3{font-size:1.0625rem}.statement-heading{gap:8px}.footer{padding:24px 20px}.record-links{align-items:start;flex-direction:column;gap:16px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important;animation:none!important}}
@media print{.masthead{color:var(--ink);background:white}.brand{color:var(--ink)}.filters,.contents,.button,.download,.skip,.meeting-nav{display:none!important}main{max-width:none;padding:0}.overview{grid-template-columns:1fr 1fr;gap:24px}.section{break-inside:auto}.task,.question-list>li,.statement{break-inside:avoid}.table-wrap{overflow:visible}table,#history table{min-width:0;font-size:10pt}th,td{padding:8px}.footer{background:white;padding:20px 0}.refs{font-size:9pt}a{color:var(--ink)}h1{font-size:26pt}h2{font-size:20pt}}
''')
put('filter.js','''"use strict";
document.documentElement.classList.add("js");
const forms = [...document.querySelectorAll("form[data-filter-for]")];
function filter(form) {
  const container = document.getElementById(form.dataset.filterFor);
  const query = form.querySelector("[data-query]").value.trim().toLocaleLowerCase("ja");
  const owner = form.querySelector("[data-owner]").value;
  let visible = 0;
  const terms = query.split(/\\s+/).filter(Boolean);
  container.querySelectorAll("[data-item]").forEach(item => {
    const matchesText = terms.every(term => item.dataset.search.toLocaleLowerCase("ja").includes(term));
    const matchesOwner = !owner || item.dataset.owner.split("|").includes(owner);
    item.hidden = !(matchesText && matchesOwner);
    if (!item.hidden) visible++;
  });
  container.querySelectorAll("[data-group]").forEach(group => { group.hidden = ![...group.querySelectorAll("[data-item]")].some(item => !item.hidden); });
  form.querySelector("[data-count]").textContent = visible + "件を表示";
  container.querySelector("[data-empty]").hidden = visible !== 0;
}
forms.forEach(form => {
  form.addEventListener("submit", event => event.preventDefault());
  form.addEventListener("input", () => filter(form));
  form.addEventListener("change", () => filter(form));
  form.addEventListener("reset", () => queueMicrotask(() => filter(form)));
  filter(form);
});
function revealHash() {
  const id = decodeURIComponent(location.hash.slice(1));
  if (!id) return;
  const target = document.getElementById(id);
  if (!target) return;
  forms.forEach(form => {
    const container = document.getElementById(form.dataset.filterFor);
    if (container.contains(target)) {
      form.querySelector("[data-query]").value = "";
      form.querySelector("[data-owner]").value = "";
      filter(form);
    }
  });
  requestAnimationFrame(() => target.scrollIntoView({block:"start"}));
}
window.addEventListener("hashchange", revealHash);
revealHash();
''')
record={'skill':'impeccable','version':'4.8.0','source_commit':'83dc1bbe4c37636632e72a7752e9cc433e9a9901','skill_sha256':hashlib.sha256((W/'.claude/skills/impeccable/SKILL.md').read_bytes()).hexdigest(),'entry_html':str((O/entry).relative_to(W)),'data_sha256':hashlib.sha256(DATA.read_bytes()).hexdigest(),'context_command_executed':True,'context_constraints':'既存ローカルbinaryを固定。network/file-writeをOS sandboxでdeny。グローバルImpeccable/cache/セッション領域の読込をdeny。','context_missing_product':'workspaceルートにPRODUCT.mdなし。書込み境界と親の確定済み方針を優先し、今回専用のPRODUCT.mdをrecords/runsに保存。新規ヒアリングは行わない。','direction_source':'Orca message msg_a5d6df083ed0 DESIGN_CONFIRMED','direction_name':'迷わない仕事案内 / library','mode':'Read（人別作業・検索はOperateの規約）','implementation':'新run JSONから静的HTMLを生成。外部font/image/CDN/APIなし。各原発言を同梱HTMLに展開。','design_refs':['SKILL.md','reference/new-work.md（established world）','reference/operate.md','reference/mode-read.md','reference/init.md（既知の依頼事実を記録）','reference/craft-floor.md'],'browser_review':'未実施。GUI/サーバー禁止、coordinatorに引継ぎ。','finish_review':'coordinator担当、未実施','design_documentation':'最終DESIGN.md/sidecarはcoordinator担当、未実施','new_agents':False,'hooks_installed':False,'human_acceptance':False}
if revision:
    record={'run_id':RUN,'ui_revision':'20261106','business_rerun':False,'human_acceptance':False,'entry_html':str(O/entry),'source_result_sha256':hashlib.sha256(DATA.read_bytes()).hexdigest(),'font_sha256':font_hash,'font_embedded_as':'CSS data:font/ttf;base64','font_roles':'h1,h2,h3,h4,h5,h6,.brand','body_font_unchanged':True,'javascript_unchanged':True,'original_design_application_preserved':True,'render_script_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'browser_review':'未実施・親が再撮影と書体読込みを確認'}
    with (V/'render-record.json').open('x') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(record,ensure_ascii=False,indent=2))
    raise SystemExit(0)
with (R/'design-application.json').open('x') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'entry_html':str(O/entry),'evidence_html':str(O/'evidence.html'),'source_result_sha256':record['data_sha256'],'html_design_applied':'Impeccable 4.8.0 / library','browser_review':'未実施'},ensure_ascii=False,indent=2))
