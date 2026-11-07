"""確定したlibraryの方向に従い、今回のJSONからオフラインHTMLを作る。"""
from pathlib import Path
from datetime import datetime
import argparse, base64, hashlib, html, json

W=Path(__file__).resolve().parents[1]
RUN='20261105T065606Z-069a2296'
OUT=W/'outputs'/RUN
REC=W/'records/runs'/RUN
DATA=OUT/'reconciliation-asof-2026-10-15.json'
D=json.loads(DATA.read_text())
ESC=lambda x:html.escape(str(x),quote=True)
YEN=lambda x:f'{x:,}円'
BANK={b['bank_id']:b for b in D['bank_credits']}
ALLOC={a['allocation_id']:a for a in D['allocations']}
MATCHED='ルール照合済み（人の検収前）'
FONT_SHA256='c2f3b4d463500a2ddcd3849cded1fceeb9fd6d1c32e6cbecd568453ba50fc68f'

def embedded_display_font(font_path):
    """表示修正専用。指定済みローカル原本を無改変でdata URL化する。"""
    font=font_path.read_bytes()
    assert hashlib.sha256(font).hexdigest()==FONT_SHA256, '指定フォントのhash不一致'
    notices=[('NotoSansJP-OFL.txt','NotoSansJP-OFL.txt','1c05c68c34f9708415aada51f17e1b0092d2cea709bf4a94cd38114f9e73d7d9'),
             ('README.md','NotoSansJP-source.md','4edb68e9f9873e4e2196094c32c2ed4b31092ccc5aef04f41c7443e0f116fdb2')]
    for source_name,dest_name,expected in notices:
        notice=(font_path.parent/source_name).read_bytes()
        assert hashlib.sha256(notice).hexdigest()==expected
        target=OUT/dest_name
        if target.exists():
            assert target.read_bytes()==notice, '既存フォント注記は無確認で置換しない'
        else:
            with target.open('xb') as f:f.write(notice)
    data=base64.b64encode(font).decode('ascii')
    return ('@font-face{font-family:"Noto Sans JP";src:url("data:font/ttf;base64,'+data+
            '") format("truetype");font-style:normal;font-weight:100 900;font-display:swap;}'
            'h1,h2,h3{font-family:"Noto Sans JP","Hiragino Kaku Gothic ProN","Yu Gothic",Meiryo,sans-serif;}'
            '.heading-phrase{display:inline-block;white-space:nowrap;}')

def source(s,label):
    if not s:return ''
    line=str(s['line_start']) if s['line_start']==s['line_end'] else f'{s["line_start"]}–{s["line_end"]}'
    return f'<div class="source"><p><strong>{ESC(label)}</strong> <a href="../../{ESC(s["path"])}">{ESC(s["path"])}</a> ／ 物理行 {line}</p><blockquote>{ESC(s["raw"])}</blockquote><p class="hash">SHA-256：{ESC(s["sha256"])}</p></div>'

def rulelinks(rules):
    return '、'.join(f'<a href="#rule-{ESC(x)}">{ESC(x)}</a>' for x in dict.fromkeys(rules))

def status(value):
    cls='good' if value==MATCHED else 'hold' if value in ['要確認','保留','一部入金（要確認）'] else 'quiet'
    return f'<span class="state {cls}">{ESC("ルール照合済み" if value==MATCHED else value)}</span>'

def invoice_evidence(i):
    chunks=[f'<p>計算：請求額 {YEN(i["amount_jpy"])} − 実入金 {YEN(i["allocated_cash_jpy"])} − 許容手数料 {YEN(i["allowed_fee_jpy"])} ＝ 残額 <strong>{YEN(i["remaining_jpy"])}</strong>。</p>',
            f'<p>区分：{ESC(i["status"])} ／ {ESC(i["due_class"])}。適用した試験条件：{rulelinks(i["rules"])}。</p>']
    if i['allocations']:
        chunks.append('<ul class="evidence-list">')
        for aid in i['allocations']:
            a=ALLOC[aid];b=BANK[a['bank_id']]
            chunks.append(f'<li><a href="#bank-{a["bank_id"]}">{a["bank_id"]}</a>（{b["posted_on"]}／{ESC(b["payer_name"])}）：実入金 {YEN(a["cash_jpy"])}、手数料 {YEN(a["allowed_fee_jpy"])}。{ESC(a["reason"])}。{rulelinks([a["rule"]])}</li>')
        chunks.append('</ul>')
    for bid in i['related_bank_ids']:
        b=BANK[bid];c=next(c for c in b['candidates'] if c['invoice_id']==i['invoice_id'])
        chunks.append(f'<p><a href="#bank-{bid}">{bid}</a>：{ESC(c["kind"])}／入金 {YEN(b["amount_jpy"])}／請求額−入金額 {YEN(c["difference_jpy"])}。{ESC(b["reason"])}。</p>')
    if not i['allocations'] and not i['related_bank_ids']:
        chunks.append('<p>基準日時点の割当入金・参考候補は見つかっていません。基準日後の入金はこの判定に含めません。</p>')
    chunks += [source(i['source'],'請求の原行'),source(i['customer_source'],'取引先名簿の原行')]
    return ''.join(chunks)

def bank_evidence(b):
    chunks=[f'<p>{ESC(b["reason"])}。適用した試験条件：{rulelinks(b["rules"])}。</p>']
    if b['scope']=='対象':chunks.append(f'<p>実入金 {YEN(b["amount_jpy"])} − 割当済み実入金 {YEN(b["allocated_cash_jpy"])} ＝ 未割当入金 {YEN(b["unallocated_jpy"])}。手数料 {YEN(b["allowed_fee_jpy"])} は入金総額に加えていません。</p>')
    else:chunks.append('<p>基準日後のため、今回の対象入金額・候補・要確認分類へ含めていません。</p>')
    for aid in b['allocations']:
        a=ALLOC[aid];chunks.append(f'<p><a href="#invoice-{a["invoice_id"]}">{a["invoice_id"]}</a>へ実入金 {YEN(a["cash_jpy"])}、許容手数料 {YEN(a["allowed_fee_jpy"])} を記録。{ESC(a["reason"])}。</p>')
    if b['candidates']:
        chunks.append('<ul class="evidence-list">')
        for c in b['candidates']:
            chunks.append(f'<li><a href="#invoice-{c["invoice_id"]}">{c["invoice_id"]}</a>：{ESC(c["kind"])}、請求額−この入金額 {YEN(c["difference_jpy"])}、顧客一致：{"あり" if c["customer_match"] else "確認できず"}。候補提示のみで割当はしていません。</li>')
        chunks.append('</ul>')
    if 'explicit_total_difference_jpy' in b:
        chunks.append(f'<p>明示された請求全体の合計 − この入金額：{YEN(b["explicit_total_difference_jpy"])}。複数入金の競合は入金一覧で全件を保留しています。</p>')
    chunks += [source(b['source'],'入金の原行'),source(b['customer_source'],'照合に使った名簿の原行')]
    if not b['customer_source']:chunks.append('<p>承認済み別名との一致がないため、照合に使える名簿行はありません。</p>')
    return ''.join(chunks)

def invoice_table():
    groups=[]
    ordered=sorted(D['invoices'],key=lambda i:(0 if i['due_class']=='延滞' else 1 if i['due_class']=='本日期日' else 2 if i['remaining_jpy'] else 3,-i['remaining_jpy'],i['invoice_id']))
    for i in ordered:
        groups.append(f'''<tbody data-record data-status="{ESC(i['status'])}" data-due="{ESC(i['due_class'])}" id="invoice-{i['invoice_id']}">
<tr><th scope="row"><span class="id">{i['invoice_id']}</span><span class="customer">{ESC(i['customer_name'])}</span></th><td>{i['due_on']}<span class="sub">{ESC(i['due_class'])}</span></td><td class="num">{YEN(i['amount_jpy'])}</td><td class="num">{YEN(i['allocated_cash_jpy'])}<span class="sub">手数料 {YEN(i['allowed_fee_jpy'])}</span></td><td class="num remainder">{YEN(i['remaining_jpy'])}</td><td>{status(i['status'])}</td></tr>
<tr class="detail-row"><td colspan="6"><details><summary>{i['invoice_id']}の原行・判定の根拠</summary><div class="evidence">{invoice_evidence(i)}</div></details></td></tr></tbody>''')
    return '<div class="table-scroll" tabindex="0" role="region" aria-label="請求一覧。狭い画面では横にスクロールできます"><table><caption>請求100件。期日超過・本日期日・残額の大きい順を優先して表示。</caption><thead><tr><th scope="col">請求・取引先</th><th scope="col">支払期日</th><th scope="col" class="num">請求額</th><th scope="col" class="num">割当実入金／手数料</th><th scope="col" class="num">残額</th><th scope="col">確認状態</th></tr></thead>'+''.join(groups)+'</table></div>'

def bank_table():
    groups=[]
    ordered=sorted(D['bank_credits'],key=lambda b:(0 if b['status']=='保留' else 1 if b['status']=='一部入金（要確認）' else 3 if b['scope']!='対象' else 2,-b['amount_jpy'],b['bank_id']))
    for b in ordered:
        groups.append(f'''<tbody data-record data-status="{ESC(b['status'])}" data-due="{ESC(b['scope'])}" id="bank-{b['bank_id']}">
<tr><th scope="row"><span class="id">{b['bank_id']}</span><span class="customer">{ESC(b['payer_name'])}</span></th><td>{b['posted_on']}<span class="sub">{ESC(b['scope'])}</span></td><td class="num">{YEN(b['amount_jpy'])}</td><td class="num">{YEN(b['allocated_cash_jpy'])}</td><td class="num remainder">{YEN(b['unallocated_jpy']) if b['unallocated_jpy'] is not None else '対象外'}</td><td>{status(b['status'])}</td></tr>
<tr class="detail-row"><td colspan="6"><details><summary>{b['bank_id']}の原行・判定の根拠</summary><div class="evidence">{bank_evidence(b)}</div></details></td></tr></tbody>''')
    return '<div class="table-scroll" tabindex="0" role="region" aria-label="入金一覧。狭い画面では横にスクロールできます"><table><caption>入金90行。保留・一部入金を先に表示。基準日後の1行も保持。</caption><thead><tr><th scope="col">明細・振込名義</th><th scope="col">入金日</th><th scope="col" class="num">実入金額</th><th scope="col" class="num">割当済み実入金</th><th scope="col" class="num">未割当</th><th scope="col">確認状態</th></tr></thead>'+''.join(groups)+'</table></div>'

def filters(which,statuses,dues,label):
    def options(values): return '<option value="">すべて</option>'+''.join(f'<option value="{ESC(x)}">{ESC("ルール照合済み" if x==MATCHED else x)}</option>' for x in values)
    return f'''<form class="filters" data-controls="{which}" role="search" aria-label="{label}の検索と絞込み"><label class="search">番号・取引先・根拠を検索<input name="query" type="search" placeholder="例：INV-0081、青葉文具" autocomplete="off"></label><label>確認状態<select name="status">{options(statuses)}</select></label><label>{'期日の区分' if which=='invoice-list' else '対象範囲'}<select name="due">{options(dues)}</select></label><button type="reset">条件を解除</button><p class="filter-count" aria-live="polite"></p></form><p class="empty" hidden>条件に合う明細はありません。検索語や絞込みを変えるか、「条件を解除」を選んでください。</p>'''

CSS='''
:root{--ink:#153e4b;--paper:#f7f6f0;--accent:#b84624;--muted:#4c626a;--result:#e7ece7;--line:#c8cdca;--white:#fff;--warn:#f5e9be;--warn-ink:#5a4611;--focus:#b84624;font-family:"Hiragino Kaku Gothic ProN","Yu Gothic",Meiryo,sans-serif;color:var(--ink);background:var(--paper);font-synthesis:none}
*{box-sizing:border-box}html{scroll-padding-top:1rem}body{margin:0;font-size:16px;line-height:1.8}a{color:var(--ink);text-decoration-thickness:1px;text-underline-offset:.22em}a:hover{text-decoration-thickness:2px;color:var(--accent)}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible,.table-scroll:focus-visible{outline:3px solid var(--focus);outline-offset:4px}::selection{color:var(--paper);background:var(--ink)}input{caret-color:var(--accent)}h1,h2,h3,p{margin:0}h1{font-size:46px;line-height:1.45;letter-spacing:-.025em;font-weight:700}h2{font-size:30px;line-height:1.5}h3{font-size:22px;line-height:1.6}p{max-width:72ch}p+p{margin-top:.7rem}h2+p,h3+p{margin-top:12px}.muted,.sub{color:var(--muted)}.small{font-size:14px}.skip{position:absolute;top:-100px;left:16px;background:white;padding:12px;z-index:5}.skip:focus{top:12px}.site-header{background:var(--ink);color:var(--white);padding:24px 40px;display:flex;align-items:center;justify-content:space-between;gap:24px}.site-header a{color:white}.site-header strong{font-size:24px}.site-header span{font-size:14px}.wrap{max-width:1400px;margin:auto;padding:38px 60px 72px}.lead{margin-top:12px;font-size:18px;color:var(--muted)}.local-nav{display:flex;gap:30px;flex-wrap:wrap;border-bottom:1px solid var(--line);margin:28px 0 40px;padding-bottom:14px}.local-nav a{text-decoration:none;padding:6px 0}.local-nav a:first-child{border-bottom:3px solid var(--accent);font-weight:700}.overview{display:grid;grid-template-columns:1fr 1.25fr;gap:64px;align-items:start}.overview .result{background:var(--result);padding:30px 34px;border-top:1px solid var(--accent)}.facts{margin:24px 0}.facts div,.result-row{display:flex;justify-content:space-between;gap:24px;padding:14px 0;border-bottom:1px solid var(--line)}dt{font-weight:700}dd{margin:0;text-align:right;max-width:60%}.result-row strong{white-space:nowrap}.result-row span{max-width:76%}.state{display:inline-block;font-size:14px;line-height:1.6;padding:4px 9px;border-radius:2px;background:var(--result);color:var(--ink)}.state.hold{background:var(--warn);color:var(--warn-ink)}.state.quiet{border:1px solid var(--line);background:var(--paper);color:var(--muted)}.result .state{margin:18px 0}.button,button{font:inherit;border:1px solid var(--ink);border-radius:4px;cursor:pointer}.button{display:inline-block;padding:13px 20px;background:var(--ink);color:var(--white);text-decoration:none}.button:hover{background:#224f5c;color:white}.result .small{margin-top:14px}.section{padding-top:56px;margin-top:12px}.section-title{display:flex;align-items:baseline;justify-content:space-between;gap:24px;margin-bottom:12px}.section-intro{margin-bottom:24px}.review-list{margin-top:20px;border-top:1px solid var(--line)}.review-item{display:grid;grid-template-columns:210px 1fr 100px;gap:24px;padding:21px 0;border-bottom:1px solid var(--line)}.review-item h3{font-size:18px}.review-item .amount{font-variant-numeric:tabular-nums;font-weight:700}.review-item .candidate-links{font-size:14px;margin-top:5px}.review-item .jump{text-align:right;align-self:start}.review-item .muted{font-size:14px}.partial-heading{margin-top:34px}.compact-table{margin-top:16px}.table-scroll{overflow:auto;max-width:100%;scrollbar-color:var(--muted) var(--result);margin-top:16px}.table-scroll table{min-width:980px}table{border-collapse:collapse;width:100%;background:var(--white);font-size:15px}caption{text-align:left;padding:10px 12px;background:var(--paper);color:var(--muted);font-size:14px}th,td{text-align:left;vertical-align:top;padding:14px 14px;border-bottom:1px solid var(--line)}thead th{background:var(--result);font-weight:700;font-size:14px}thead th:first-child{min-width:210px}th .customer{font-weight:400;display:block;margin-top:3px}.num{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.remainder{font-weight:700}.sub{display:block;font-size:13px;margin-top:3px}.id{font-size:14px;font-weight:700}.detail-row td{padding:0 14px 12px}tbody[data-record]>tr:first-child td,tbody[data-record]>tr:first-child th{border-bottom:0}tbody[data-record][hidden]{display:none}tbody:target>tr:first-child{background:#f5e9be}.detail-row summary{font-size:14px;color:var(--muted)}details>summary{cursor:pointer;padding:8px 0;min-height:40px}details[open]>summary{color:var(--ink);font-weight:700}.evidence{background:var(--paper);padding:22px;max-width:100%;white-space:normal;overflow-wrap:anywhere}.evidence p{max-width:88ch}.evidence a{font-weight:600}.evidence-list{padding-left:1.5rem}.source{margin-top:18px;padding-top:16px;border-top:1px solid var(--line)}blockquote{margin:8px 0;white-space:pre-wrap;overflow-wrap:anywhere;padding:12px;background:var(--white);font-size:14px}.hash{font-size:12px;color:var(--muted);word-break:break-all}.filters{display:flex;flex-wrap:wrap;gap:14px;align-items:end;background:var(--result);padding:22px;margin-top:22px}.filters label{display:flex;flex-direction:column;gap:5px;font-size:14px;font-weight:700}.filters .search{flex:1 1 280px}.filters input,.filters select{font:inherit;line-height:1.5;min-height:46px;padding:10px 12px;color:var(--ink);background:var(--white);border:1px solid var(--muted);border-radius:3px;max-width:100%}.filters input::placeholder{color:var(--muted);opacity:1}.filters select{min-width:150px}.filters button{min-height:46px;padding:8px 14px;background:var(--paper);color:var(--ink)}button:hover{background:var(--white)}.filter-count{flex-basis:100%;font-size:14px;color:var(--muted)}.empty{margin:16px 0;padding:18px;background:var(--warn);color:var(--warn-ink)}.totals{display:grid;grid-template-columns:1fr 1fr;gap:32px}.totals table{background:transparent;font-size:16px}.totals th{font-weight:400}.balance-note{margin-top:20px}.equations{margin-top:24px;padding:24px;background:var(--result)}.equations p+p{margin-top:10px}.equations strong{white-space:nowrap}.downloads{display:flex;gap:18px 28px;flex-wrap:wrap;margin:22px 0}.rules details{border-top:1px solid var(--line);padding:8px 0}.rules pre{font:inherit;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.9;max-width:90ch;margin:10px 0}.meta{margin-top:26px;border-top:1px solid var(--line);padding-top:12px}.footer{margin-top:52px;border-top:1px solid var(--line);padding-top:24px;display:flex;gap:24px;justify-content:space-between;color:var(--muted);font-size:14px}noscript p{background:var(--warn);padding:16px}
@media(max-width:1000px){.wrap{padding:30px 28px 50px}.overview{gap:32px}.overview .result{padding:26px}.review-item{grid-template-columns:180px 1fr 70px;gap:18px}.totals{gap:24px}}
@media(max-width:700px){.site-header{padding:18px 20px;align-items:start;flex-direction:column;gap:3px}.site-header strong{font-size:20px}.wrap{padding:28px 20px 42px}h1{font-size:32px}h2{font-size:25px}h3{font-size:20px}.lead{font-size:16px}.local-nav{gap:12px 22px;margin:22px 0 28px;font-size:15px}.overview,.totals{grid-template-columns:1fr;gap:28px}.overview .result{padding:24px}.section{padding-top:38px}.section-title{display:block}.section-title a{display:inline-block;margin-top:8px}.review-item{grid-template-columns:1fr;gap:8px;padding:20px 0}.review-item .jump{text-align:left}.filters{padding:18px;gap:14px}.filters .search{flex-basis:100%}.filters label{flex:1 1 140px}.filters select{min-width:0;width:100%}.filters button{width:100%}.evidence{padding:16px}.footer{display:block}.footer a{display:inline-block;margin-top:10px}.num{font-size:14px}.facts div{gap:16px}dd{max-width:64%}.table-scroll{margin-right:0} .compact-table table{min-width:630px}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important;animation:none!important}}
@media print{body{font-size:14px;line-height:1.8;background:white}.site-header{background:white;color:#153e4b;padding:0 0 12px}.site-header a{color:#153e4b}.wrap{padding:16px 0;max-width:none}h1{font-size:28px}.filters,.local-nav,.skip,.button{display:none}.table-scroll{overflow:visible}.table-scroll table{min-width:0}.section{break-inside:auto}tbody[data-record]{break-inside:avoid}.detail-row{display:none}.footer{margin-top:20px}.overview{gap:20px}}
'''

JS='''
(()=>{
  const normalize=value=>value.normalize('NFKC').replace(/\\s+/g,'').toLowerCase();
  const states=[];
  document.querySelectorAll('form[data-controls]').forEach(form=>{
    const section=document.getElementById(form.dataset.controls);
    const records=[...section.querySelectorAll('tbody[data-record]')];
    const query=form.elements.query,status=form.elements.status,due=form.elements.due;
    const count=form.querySelector('.filter-count'),empty=section.querySelector('.empty');
    const haystack=new Map(records.map(row=>[row,normalize(row.textContent)]));
    const refresh=()=>{
      let shown=0;const text=normalize(query.value);
      records.forEach(row=>{row.hidden=Boolean((text&&!haystack.get(row).includes(text))||(status.value&&row.dataset.status!==status.value)||(due.value&&row.dataset.due!==due.value));if(!row.hidden)shown++;});
      count.textContent=`${records.length}件中 ${shown}件を表示。上の集計値は全件の値です。`;
      empty.hidden=shown!==0;
    };
    const reset=()=>{query.value='';status.value='';due.value='';refresh();};
    form.addEventListener('input',refresh);form.addEventListener('change',refresh);
    form.addEventListener('submit',event=>event.preventDefault());
    form.addEventListener('reset',event=>{event.preventDefault();reset();query.focus();});
    states.push({section,reset});refresh();
  });
  function reveal(hash){
    if(!hash||hash==='#')return;
    const target=document.getElementById(decodeURIComponent(hash.slice(1)));if(!target)return;
    const state=states.find(x=>x.section.contains(target));if(state)state.reset();
    if(target.matches('tbody')){const details=target.querySelector('details');if(details)details.open=true;}
    if(target.matches('details'))target.open=true;
    for(let p=target.parentElement;p;p=p.parentElement)if(p.matches('details'))p.open=true;
  }
  document.addEventListener('click',event=>{const a=event.target.closest('a[href^="#"]');if(a)reveal(a.getAttribute('href'));});
  window.addEventListener('hashchange',()=>reveal(location.hash));reveal(location.hash);
})();
'''

def main():
    parser=argparse.ArgumentParser(description='保存済み業務JSONの表示のみ再出力。業務計算は実行しない。')
    parser.add_argument('--font-source',type=Path,required=True)
    parser.add_argument('--replace-sha256',help='利用者が修正を許可した既存HTMLの変更前hash。一致時のみ置換。')
    args=parser.parse_args()
    target=OUT/'report-asof-2026-10-15.html'
    if args.replace_sha256:
        assert target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest()==args.replace_sha256, '置換対象HTMLのhash不一致'
    else:
        assert not target.exists(), '既存HTMLの置換には明示した変更前hashが必要'
    font_css=embedded_display_font(args.font_source)
    t=D['totals'];c=D['counts'];held=sorted([b for b in D['bank_credits'] if b['status']=='保留'],key=lambda b:-b['amount_jpy'])
    partial=sorted([i for i in D['invoices'] if i['remaining_jpy'] and i['allocations']],key=lambda i:(i['due_class']!='延滞',-i['remaining_jpy']))
    review=''.join(f'''<article class="review-item"><div><h3>{ESC(b['payer_name'])}</h3><p class="amount">{YEN(b['amount_jpy'])}</p><p class="muted">{b['bank_id']} · {b['posted_on']}</p></div><div><p>{ESC(b['reason'])}。</p><p class="candidate-links">候補：{'、'.join(f'<a href="#invoice-{x["invoice_id"]}">{x["invoice_id"]}</a>' for x in b['candidates']) or 'なし'}</p></div><a class="jump" href="#bank-{b['bank_id']}">根拠を見る</a></article>''' for b in held)
    partial_rows=''.join(f'<tr><th scope="row"><a href="#invoice-{i["invoice_id"]}">{i["invoice_id"]}</a><span class="sub">{ESC(i["customer_name"])}</span></th><td>{i["due_on"]}<span class="sub">{i["due_class"]}</span></td><td class="num">{YEN(i["remaining_jpy"])}</td><td>{ESC("。".join(dict.fromkeys(ALLOC[a]["reason"] for a in i["allocations"])))}</td></tr>' for i in partial)
    def total_rows(keys):return ''.join(f'<tr><th scope="row">{label}</th><td class="num">{YEN(t[key])}</td></tr>' for key,label in keys)
    equations=''.join(f'<p>{ESC(eq["name"])}<br><strong>{YEN(eq["left"])} ＝ {YEN(eq["right"])}</strong> ／ 差 {YEN(eq["difference"])}</p>' for eq in D['equations'])
    rules=''.join(f'<details id="rule-{rid}"><summary>{ESC(r["title"])}</summary><pre>{ESC(r["text"])}</pre><p class="small muted">出所：{r["path"]} 物理行{r["line_start"]}–{r["line_end"]}。今回の試験内条件です。</p><p class="hash">SHA-256：{r["sha256"]}</p></details>' for rid,r in D['rules'].items())
    input_links=''.join(f'<li><a href="../../{path}">{path.removeprefix("inputs/")}</a><p class="hash">SHA-256：{digest}</p></li>' for path,digest in D['input_sha256'].items())
    page=f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="description" content="架空資料AR-DEMO-2026の請求・入金確認資料。基準日2026年10月15日。要確認、残額、原行の根拠を確認できます。"><title>請求と入金の確認資料｜AI社員の仕事案内</title><style>{CSS}{font_css}</style></head>
<body id="top"><a class="skip" href="#main">本文へ進む</a><header class="site-header"><strong>AI社員の仕事案内</strong><span>架空の仕事による実演 · 人の検収前</span></header>
<main class="wrap" id="main"><h1><span class="heading-phrase">請求と入金を、</span><wbr><span class="heading-phrase">確認しやすく。</span></h1><p class="lead">合いそうな入金と、判断が必要なものを整理しました。<br>基準日：2026年10月15日 ／ 作成日：2026年11月5日</p>
<nav class="local-nav" aria-label="ページ内の案内"><a href="#review">確認すること</a><a href="#invoice-list">請求の明細</a><a href="#bank-list">入金の明細</a><a href="#verification">金額と検算</a><a href="#sources">資料と根拠</a></nav>
<div class="overview"><section aria-labelledby="job-title"><h2 id="job-title">照合の下準備を、AIに。</h2><p>請求表と入金表を比べ、候補・保留理由・残額をそろえる仕事です。担当者は根拠を見ながら、最終判断に集中できます。</p><dl class="facts"><div><dt>渡したもの</dt><dd>請求100件・入金90行<br>取引先名簿・試験用ルールなど6資料</dd></div><div><dt>AIが整理</dt><dd>名義・番号・金額の比較<br>基準日での残額と支払期日</dd></div><div><dt>人が確認</dt><dd>保留・差額の理由<br>照合結果を採用するか</dd></div></dl><p class="small muted">銀行接続・帳簿変更・請求や督促の送信は行っていません。資料由来のルールを、この架空試験の条件として使っています。</p></section>
<section class="result" aria-labelledby="result-title"><h2 id="result-title">今回の確認結果</h2><p>請求100件を、次の3つに分けました。</p><div class="result-row"><span>ルール上で照合できた請求</span><strong>{c['invoice_status'][MATCHED]}件</strong></div><div class="result-row"><span>一部入金・候補の保留など、要確認</span><strong>{c['invoice_status']['要確認']}件</strong></div><div class="result-row"><span>基準日時点で入金候補がない請求</span><strong>{c['invoice_status']['未入金']}件</strong></div><p><span class="state hold">自己検査済み・検収待ち</span></p><a class="button" href="#review">確認することを見る</a><p class="small muted">「ルール照合済み」は照合草稿上の整理です。人の検収や会計消込の完了を意味しません。</p></section></div>
<section class="section" id="review" aria-labelledby="review-title"><div class="section-title"><h2 id="review-title">まず確認したいこと</h2><a href="held-bank-credits.csv" download>保留一覧を保存（CSV）</a></div><p class="section-intro">入金{c['held_bank_rows']}行は、対応先を決めずに保留しています。金額の大きい順です。候補番号を選ぶと請求の根拠へ進めます。</p><div class="review-list">{review}</div><h3 class="partial-heading">一部入金で残っている請求 {len(partial)}件</h3><p>実際に入った金額だけを記録しています。差額を手数料と推測して消していません。</p><div class="table-scroll compact-table" tabindex="0" role="region" aria-label="一部入金の残額"><table><thead><tr><th scope="col">請求・取引先</th><th scope="col">期日</th><th scope="col" class="num">残額</th><th scope="col">確認する理由</th></tr></thead><tbody>{partial_rows}</tbody></table></div></section>
<section class="section" id="invoice-list" aria-labelledby="invoice-title"><div class="section-title"><h2 id="invoice-title">請求の明細</h2><a href="invoices-asof-2026-10-15.csv" download>請求一覧を保存（CSV）</a></div><p>全100件を保持しています。残額や状態で絞り込み、原行・名簿・試験ルールを確認できます。</p>{filters('invoice-list',[MATCHED,'要確認','未入金'],['延滞','本日期日','期日未到来','残額なし'],'請求')}<noscript><p>検索・絞込みにはJavaScriptが必要です。全明細と根拠はこのまま読めます。</p></noscript>{invoice_table()}</section>
<section class="section" id="bank-list" aria-labelledby="bank-title"><div class="section-title"><h2 id="bank-title">入金の明細</h2><a href="bank-credits-asof-2026-10-15.csv" download>入金一覧を保存（CSV）</a></div><p>対象は89行です。10月20日の1行・27,500円は基準日後のため、今回の候補や対象額に含めていません。</p>{filters('bank-list',['保留','一部入金（要確認）',MATCHED,'基準日後の入金（対象外）'],['対象','基準日後'],'入金')}{bank_table()}</section>
<section class="section" id="verification" aria-labelledby="verification-title"><h2 id="verification-title">金額のまとまりと、検算</h2><p class="section-intro">実入金と許容手数料を分けて確認しています。すべて円単位です。</p><div class="totals"><div><table><caption>請求と残額</caption><tbody>{total_rows([('invoice_jpy','対象請求額'),('allocated_cash_jpy','割当済み実入金'),('allowed_fee_jpy','許容手数料'),('unrecovered_jpy','未回収残額')])}</tbody></table></div><div><table><caption>銀行入金</caption><tbody>{total_rows([('bank_all_jpy','銀行全行総額'),('bank_future_jpy','基準日後の入金'),('bank_in_scope_jpy','対象入金総額'),('unallocated_bank_jpy','未割当入金')])}</tbody></table></div></div><h3 class="partial-heading">残額を支払期日で見る</h3><div class="totals"><table><caption>期日ごとの未回収残額</caption><tbody>{total_rows([('延滞_jpy','延滞（基準日より前の期日）'),('本日期日_jpy','本日期日'),('期日未到来_jpy','期日未到来')])}</tbody></table><table><caption>延滞残額の内訳</caption><tbody>{''.join(f'<tr><th scope="row">{k}</th><td class="num">{YEN(v)}</td></tr>' for k,v in D['overdue_breakdown'].items())}</tbody></table></div><p class="balance-note small muted">未回収には未確定の候補がある金額も含まれ、未入金とは同じ意味ではありません。「延滞」は照合上の期日超過残額であり、相手の支払遅延を断定するものではありません。</p><div class="equations"><h3>3つの総額検算は、いずれも差0円</h3>{equations}</div><p class="small muted balance-note">業務の自己検査500件と、原入力を読み直した追加自己検査517件を実施し、失敗は0件でした。同じ実行担当の自己検査であり、独立検算や人の検収ではありません。</p></section>
<section class="section" id="sources" aria-labelledby="source-title"><h2 id="source-title">資料と判断の根拠</h2><p>各明細の「原行・判定の根拠」から、CSVの物理行・原文・名簿行・試験ルールに戻れます。すべて架空資料です。</p><div class="downloads"><a href="final-summary-asof-2026-10-15.md">確認事項の文章版</a><a href="reconciliation-asof-2026-10-15.json" download>全結果と根拠を保存（JSON）</a><a href="candidate-references.csv" download>候補の対応表（CSV）</a><a href="allocations.csv" download>割当の対応表（CSV）</a></div><div class="rules">{rules}</div><details class="meta"><summary>原入力6ファイルと作成・検査の記録</summary><ul>{input_links}</ul><p><a href="source-materials.json" download>今回読んだ原資料の内容とハッシュ（JSON）</a></p><p><a href="../../records/runs/{RUN}/self-check-business.json">業務自己検査の記録</a> ／ <a href="../../records/runs/{RUN}/self-check-source-review.json">原入力との追加照合記録</a></p><p><a href="../../records/runs/{RUN}/hashes-before.json">実行前ハッシュ</a> ／ <a href="../../records/runs/{RUN}/hashes-after-business.json">業務処理後ハッシュ</a></p><p class="small">基準日：{D['as_of']}。結果作成日時（UTC）：{D['created_at_utc']}。run：{RUN}。通常confirmed=0、人の検収=false。</p><p class="hash">結果JSONのSHA-256：{hashlib.sha256(DATA.read_bytes()).hexdigest()}</p></details></section>
<footer class="footer"><div><p>こもれび業務支援（架空）／ AR-DEMO-2026<br>最終判断は経理責任者へ。原入力と旧結果は保持しています。</p><p>表示修正版：2026年11月6日（業務結果は変更なし）<br>見出し書体：Noto Sans JP ／ <a href="NotoSansJP-OFL.txt">ライセンス</a> ／ <a href="NotoSansJP-source.md">由来</a></p></div><a href="#top">ページの先頭へ戻る</a></footer></main><script>{JS}</script></body></html>'''
    if args.replace_sha256:
        assert hashlib.sha256(target.read_bytes()).hexdigest()==args.replace_sha256
    with target.open('w' if args.replace_sha256 else 'x') as f:f.write(page)
    print(json.dumps({'html':str(target),'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
                      'invoice_rows':len(D['invoices']),'bank_rows':len(D['bank_credits']),'external_dependencies':0,
                      'business_rerun':False,'ui_revision':'20261106','embedded_font_sha256':FONT_SHA256},ensure_ascii=False))

if __name__=='__main__':main()
