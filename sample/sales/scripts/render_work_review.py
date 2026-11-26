"""Render the store meeting worksheet from a processed result and its original records."""
import argparse
from collections import defaultdict
from html import escape
import json
from pathlib import Path
from urllib.parse import quote

CSS = """
:root{color-scheme:light;--ink:#302f25;--mute:#645d4a;--line:#d9d4c4;--tint:#f1efe3}
*{box-sizing:border-box}body{margin:0;background:#fffef9;color:var(--ink);font:16px/1.6 system-ui,sans-serif}
main{max-width:65rem;margin:auto;padding:clamp(16px,3vw,36px);overflow-wrap:anywhere}h1,h2,h3,p{margin:0}h1{font-size:clamp(1.55rem,4vw,2.45rem);line-height:1.25}h2{font-size:1.3rem;margin:1.5rem 0 .4rem}h3{font-size:1rem}
header{padding:.5rem 0 .85rem;border-bottom:3px solid #5b5930}header p,.small,footer{color:var(--mute);font-size:.88rem}
a,summary{color:#51451c}a:focus-visible,summary:focus-visible{outline:3px solid #8d4b12;outline-offset:2px}
table{border-collapse:collapse;width:100%;margin:.5rem 0}th,td{border-bottom:1px solid var(--line);text-align:left;padding:.45rem .55rem;font-variant-numeric:tabular-nums}th{background:var(--tint)}thead th:not(:first-child),.num{text-align:right}tbody th{background:none}
.policy{padding:.6rem .85rem;background:var(--tint);margin-top:.8rem}.policy h2{margin:0 0 .2rem;font-size:1.05rem}
summary{cursor:pointer;padding:.48rem 0;font-weight:620}details{border-top:1px solid var(--line)}details details{margin-left:.35rem}details details summary{font-size:.93rem}
.case{padding:.3rem 0 1rem}.case>p{margin:.28rem 0}code{font:inherit;font-variant-numeric:tabular-nums}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:.83rem/1.55 ui-monospace,monospace;margin:.15rem 0 .6rem;background:#f4f2e9;padding:.45rem}.ref{font-size:.84rem;color:var(--mute)}
h3{margin-top:.75rem}footer{border-top:1px solid var(--line);margin-top:1.4rem;padding-top:.6rem}
@media(max-width:500px){th,td{padding:.38rem .25rem}table{font-size:.89rem}.period th{white-space:nowrap}}
@media print{main{padding:0}h2,h3,summary{break-after:avoid}}
"""

def load(path):
    return json.loads(path.read_text())


def render(report, created):
    root = Path(__file__).resolve().parents[1]
    data = load(report)
    if data['monetary_aggregation_performed'] or any(data[key] is not None for key in ('amount_total','difference','growth_rate')):
        raise ValueError('金額を未集計とした確認表の範囲が変わりました。')
    get = lambda name: load(report.with_name(name + '.json'))
    coverage, issues = get('store-coverage'), get('confirmation-items')
    sales, returns = get('sales-rows'), get('return-rows')
    rows = {r['source_ref']: r for r in sales + returns}
    originals = {x['source_file']: (root / x['source_file']).read_text(encoding='utf-8-sig').splitlines()
                 for x in get('file-inventory') if x['source_file'].startswith('inputs/')}
    stores = {r['store_id']:r['store_name'] for r in coverage}
    periods = ('対象月','比較月','照合用・期間外')
    months = [data['target_month'],data['comparison_period']]
    index = {(r['store_id'],r['month']):r for r in coverage}

    def group_key(q):
        file_stores = {rows[ref].get('file_store_id') for ref in q['row_refs'] if ref in rows}
        if len(file_stores)==1:
            return next(iter(file_stores)) or 'other'
        return 'other'

    groups=defaultdict(lambda: defaultdict(list))
    for q in issues:
        if q['category']!='monetary_policy':
            period=next((p for p in periods if p in q['period_roles']), '範囲を確認')
            groups[period][group_key(q)].append(q)

    def group_id(period, store):
        return f'issues-{periods.index(period)}-{store}' if period in periods else 'other-'+store

    def source(ref):
        name, _, pos = ref.partition(':L')
        lines = originals[name]
        if pos:
            raw = escape(lines[int(pos)-1])
            if name.endswith('.csv'):
                raw = escape(lines[0]) + '\n' + raw
            return f'<div class="ref">{escape(ref)}</div><pre>{raw}</pre>'
        return f'<p><a href="../../{quote(name)}">{escape(name)}を開く</a></p>'

    def show_row(row):
        v = row['values']
        ident = v.get('transaction_id') or v.get('return_id','')
        return (f'<p><b>{escape(ident)}</b>　{escape(v.get("product_label",""))}　'
                f'数量 <b>{escape(v["quantity"]) or "空欄"}</b>　{escape(row["source_ref"].split(":")[-1])}</p>')

    def question(q):
        store = '・'.join(stores[s] for s in q['stores']) or '店舗を照合中'
        lines = [rows[ref] for ref in q['row_refs'] if ref in rows]
        label = escape(f'{store}　{q["title"]}')
        ident = lines[0]['values'].get('transaction_id') if lines else ''
        raw = ''.join(source(ref) for ref in dict.fromkeys(q['row_refs']+q['evidence_refs']))
        return (f'<details id="{escape(q["issue_id"])}"><summary>{label}　{escape(ident or q["issue_id"])}</summary>'
                '<div class="case">'+''.join(show_row(r) for r in lines)+
                f'<p><b>{escape(q["confirm_with"])}への確認</b>　{escape(q["question"])}</p>'
                f'<details><summary>元の行と照合資料</summary>{raw}</details></div></details>')

    doc=['<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
         '<title>店長会議の売上確認表</title><style>'+CSS+'</style><main>',
         f'<header><h1>店長会議の売上確認表</h1><p>対象 {escape(months[0])}　比較 {escape(months[1])}</p></header>',
         '<h2>各店の売上ファイルは揃ったか</h2>',
         f'<p>{len(stores)}店舗 × 2か月のうち <b>{data["target_and_comparison_store_file_count"]}ファイルあり</b>。行数は売上原表の記載数です。</p>',
         '<table class="period"><thead><tr><th>店舗</th>'+''.join(f'<th>{escape(m)}<br>原行／要確認行</th>' for m in months)+'</tr></thead><tbody>']
    for store_id, name in stores.items():
        doc.append(f'<tr><th scope="row">{escape(name)}</th>')
        for month in months:
            r=index.get((store_id,month))
            if not r or r['file_status']!='あり':
                doc.append('<td class="num">資料なし</td>')
                continue
            period=r['period_role']
            count=str(r['rows_requiring_confirmation'])
            if r['rows_requiring_confirmation'] and store_id in groups[period]:
                count=f'<a href="#{group_id(period,store_id)}" aria-label="{escape(name)} {escape(month)}の確認伝票へ">{count}</a>'
            doc.append(f'<td class="num"><a href="../../{quote(r["source_file"])}" aria-label="{escape(name)} {escape(month)}の売上原表 {r["raw_rows"]}行">{r["raw_rows"]}</a> ／ {count}</td>')
        doc.append('</tr>')
    doc.append('</tbody></table>')
    for q in issues:
        if q['category']=='monetary_policy':
            doc.append('<section class="policy"><h2>売上金額は未集計</h2><p>値引き欄・税込の扱いを営業事務から経理に確認後、金額の集計へ進みます。</p>'
                       f'<details id="{escape(q["issue_id"])}"><summary>経理への質問と資料の記載</summary><p>{escape(q["question"])}</p>'+
                       ''.join(source(r) for r in q['evidence_refs'])+'</details></section>')
    doc.append('<h2>店舗・経理へ確認する伝票</h2><p class="small">同じ伝票番号の記載は一緒に比較できます。採否は確認待ちです。</p>')
    for period, store_groups in sorted(groups.items(), key=lambda pair: periods.index(pair[0]) if pair[0] in periods else len(periods)):
        opened=' open' if period=='対象月' else ''
        count=sum(len(qs) for qs in store_groups.values())
        doc.append(f'<details{opened}><summary>{escape(period)}　{count}件</summary>')
        for store,qs in sorted(store_groups.items()):
            name=stores[store]+'の売上原表' if store in stores else '返品・店舗をまたぐ確認'
            doc.append(f'<h3 id="{group_id(period,store)}">{escape(name)}</h3>')
            for q in sorted(qs,key=lambda x:(x['category']!='duplicate_conflicting',x['issue_id'])):
                doc.append(question(q))
        doc.append('</details>')
    doc.append('<h2>売上原表の照合</h2>')
    regular=next((r for r in sales if r['period_role']=='対象月' and not r['issue_ids']),None)
    if regular:
        doc.append('<details><summary>個別の確認事項がない原行の例</summary>'+show_row(regular)+source(regular['source_ref'])+'</details>')
    doc.append('<p><a href="business-v2/sales-original-rows.csv">売上の全原行</a> · <a href="business-v2/returns-original-rows.csv">返品の全原行</a> · <a href="business-v2/file-inventory.json">使用資料一覧</a></p>')
    doc.append(f'<footer>作成 {escape(created)} · 架空資料 · 人による検収前</footer></main></html>')
    doc.insert(-1, """<script>
function openStore() {
  const heading=document.getElementById(location.hash.slice(1));
  if (!heading) return;
  const period=heading.closest('details');
  if (period) period.open=true;
  heading.scrollIntoView();
}
window.addEventListener('hashchange',openStore);
if (location.hash) openStore();
</script>""")
    return '\n'.join(doc)+'\n' 


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--created',required=True)
    args=parser.parse_args()
    html=render(args.report,args.created)
    with args.output.open('x',encoding='utf-8') as stream:
        stream.write(html)
