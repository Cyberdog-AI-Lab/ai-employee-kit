"""Render a responsibility review from the complete rules-based reconciliation."""
import argparse
from collections import defaultdict
from html import escape
import json
from pathlib import Path

CSS="""
:root{color-scheme:light;--ink:#20364a;--muted:#526579;--line:#ced8df;--warn:#774115}*{box-sizing:border-box}
body{margin:0;background:#fbfcfd;color:var(--ink);font:16px/1.55 system-ui,sans-serif}main{max-width:64rem;padding:clamp(16px,3vw,38px);margin:auto;overflow-wrap:anywhere}
h1,h2,h3,p{margin:0}h1{font-size:clamp(1.5rem,4vw,2.4rem);line-height:1.25}h2{margin:1.3rem 0 .4rem;font-size:1.25rem}h3{font-size:1rem}
header{border-top:4px solid #284c67;padding:.8rem 0 .45rem}header p,.small,footer{font-size:.88rem;color:var(--muted)}nav{margin:.4rem 0 .75rem;display:flex;gap:.2rem 1rem;flex-wrap:wrap}
a,summary{color:#23506d}a:focus-visible,summary:focus-visible{outline:3px solid #995213;outline-offset:2px}summary{cursor:pointer;padding:.5rem 0;font-weight:650}
.ledger{margin:.75rem 0;padding:.6rem .8rem;background:#eaf0f4;font-variant-numeric:tabular-nums}.ledger strong{font-size:1.13rem}
.case{border-top:1px solid var(--line);padding:.15rem 0}.case[open]>summary{color:var(--warn)}.reason{margin:.45rem 0;color:#704016}
table{width:100%;border-collapse:collapse;margin:.45rem 0 .65rem;font-variant-numeric:tabular-nums;font-size:.94rem}th,td{text-align:left;border-bottom:1px solid var(--line);padding:.38rem .3rem;vertical-align:top}thead th{color:var(--muted);font-size:.85rem}.money{text-align:right;white-space:nowrap}small{display:block;color:var(--muted)}
.evidence{margin:.25rem 0 .65rem;padding-left:.65rem;border-left:1px solid var(--line)}.evidence summary{font-size:.9rem}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef2f4;padding:.4rem;font:.84rem/1.5 ui-monospace,monospace;margin:.15rem 0 .6rem}.sheet{padding:.6rem 0;border-bottom:1px solid var(--line)}
footer{margin-top:1.3rem;border-top:1px solid var(--line);padding-top:.5rem}:target{scroll-margin-top:.6rem}
@media(max-width:540px){table{font-size:.86rem}.money{white-space:nowrap}.case>summary{font-size:.95rem}th,td{padding:.33rem .15rem}}
"""
SCRIPT="""
function reveal() {
  const target=document.getElementById(location.hash.slice(1));
  if (!target) return;
  for (let element=target; element; element=element.parentElement) {
    if (element.tagName==='DETAILS') element.open=true;
  }
  target.scrollIntoView();
}
window.addEventListener('hashchange',reveal);
if (location.hash) reveal();
"""

def yen(value):
    return f'{value:,}円'


def render(data, created):
    if not data['equations'] or any(e['difference'] or e['left'] != e['right'] for e in data['equations']):
        raise ValueError('原表と照合結果の合計が不一致です。差額を残し経理責任者の確認を待ちます。')
    banks={r['bank_id']:r for r in data['bank_credits']}
    invoices={r['invoice_id']:r for r in data['invoices']}
    allocations={r['allocation_id']:r for r in data['allocations']}
    pending=[r for r in banks.values() if r['scope']=='対象' and r['unallocated_jpy']]
    related=defaultdict(set)
    for bank in pending:
        for candidate in bank['candidates']:
            related[candidate['invoice_id']].add(bank['bank_id'])
    # Connected candidates form one question, even when several credits have the same reference.
    groups=[]
    todo={r['bank_id'] for r in pending}
    while todo:
        queue=[min(todo)]
        members=set()
        ids=set()
        while queue:
            key=queue.pop()
            if key in members:
                continue
            members.add(key)
            for candidate in banks[key]['candidates']:
                inv=candidate['invoice_id']
                ids.add(inv)
                queue.extend(related[inv]-members)
        todo-=members
        groups.append((sorted(members),sorted(ids)))
    groups.sort(key=lambda pair:(len(pair[0])==1,pair[0]))

    def evidence(sources, rules):
        parts=['<details class="evidence"><summary>原表の行と適用規則</summary>']
        seen=set()
        for s in sources:
            if s and (s['path'],s['line_start']) not in seen:
                seen.add((s['path'],s['line_start']))
                parts.append(f'<small>{escape(s["path"])} · {s["line_start"]}行</small><pre>{escape(s["raw"])}</pre>')
        for rid in dict.fromkeys(rules):
            rule=data['rules'][rid]
            parts.append(f'<details><summary>{escape(rule["title"])}</summary><small>{escape(rule["path"])} · {rule["line_start"]}–{rule["line_end"]}行</small><pre>{escape(rule["text"])}</pre></details>')
        return ''.join(parts)+'</details>'

    def issue(members, ids, expanded):
        bs=[banks[k] for k in members]
        invs=[invoices[k] for k in ids]
        labels='・'.join(ids) or '対応請求を特定できない入金'
        title=f'{labels}　入金{len(bs)}件' if len(bs)>1 else f'{members[0]}　{labels}'
        parts=[f'<details class="case" id="case-{escape(members[0])}"{(" open" if expanded else "")}><summary>{escape(title)}</summary>']
        for i in invs:
            parts.append(f'<p><b>{escape(i["invoice_id"])}</b>　{escape(i["customer_name"])}<br>請求 {yen(i["amount_jpy"])}　残額 <b>{yen(i["remaining_jpy"])}</b></p>')
        parts.append('<table><thead><tr><th>入金番号<small>日付</small></th><th>振込名義</th><th class="money">入金額</th></tr></thead><tbody>')
        for b in bs:
            parts.append(f'<tr><th scope="row">{escape(b["bank_id"])}<small>{escape(b["posted_on"])}</small></th><td>{escape(b["payer_name"])}</td><td class="money">{yen(b["amount_jpy"])}</td></tr>')
        parts.append('</tbody></table>')
        for reason in dict.fromkeys(b['reason'] for b in bs):
            parts.append(f'<p class="reason"><b>保留理由</b>　{escape(reason)}</p>')
        parts.append('<p>経理担当から責任者へ、対応する請求と割当の可否を確認します。未割当額は残額から引いていません。</p>')
        parts.append(evidence([i['source'] for i in invs]+[b['source'] for b in bs]+[b.get('customer_source') for b in bs],
                              [rid for b in bs for rid in b['rules']]))
        return ''.join(parts)+'</details>'

    def invoice(i):
        links=[allocations[key] for key in i['allocations']]
        bs=[banks[key] for key in dict.fromkeys([a['bank_id'] for a in links]+i['related_bank_ids'])]
        parts=[f'<details class="case" id="{escape(i["invoice_id"])}"><summary>{escape(i["invoice_id"])}　{escape(i["customer_name"])}　{yen(i["amount_jpy"])}</summary>',
               f'<p>期日 {escape(i["due_on"])} · {escape(i["due_class"])}<br>割当実入金 {yen(i["allocated_cash_jpy"])} ／ 許容手数料 {yen(i["allowed_fee_jpy"])} ／ 残額 <b>{yen(i["remaining_jpy"])}</b></p>']
        for a in links:
            parts.append(f'<p>{escape(a["bank_id"])} · {escape(a["rule"])}　{escape(a["reason"])}</p>')
        if i['related_bank_ids']:
            parts.append('<p>候補となる入金　'+escape('・'.join(i['related_bank_ids']))+'</p>')
        parts.append(evidence([i['source'],i['customer_source']]+[b['source'] for b in bs],i['rules']))
        return ''.join(parts)+'</details>'

    counts=data['counts']; totals=data['totals']; status=counts['invoice_status']
    doc=['<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
         '<title>請求と入金の照合確認</title><style>'+CSS+'</style><main>',
         f'<header><h1>請求と入金の照合確認</h1><p>基準日 {escape(data["as_of"])} · 経理責任者の確認用</p></header>',
         f'<p class="ledger">請求 {counts["invoices"]}件　<strong>要確認 {status.get("要確認",0)}件</strong>　未入金 {status.get("未入金",0)}件　ルール照合済み {status.get("ルール照合済み（人の検収前）",0)}件</p>',
         '<nav aria-label="照合の確認先"><a href="#held">保留の組合せ</a><a href="#bills">請求別の根拠</a><a href="#totals">全体の検算</a></nav>',
         f'<h2 id="held">割当を決める前に確認する入金</h2><p class="small">対象入金{counts["bank_in_scope"]}件のうち、保留{len(pending)}件。関連する候補をまとめて表示します。</p>']
    doc.extend(issue(bs,ins,i==0) for i,(bs,ins) in enumerate(groups))
    doc.append('<h2 id="bills">請求別の残額と根拠</h2>')
    for name in ('ルール照合済み（人の検収前）','要確認','未入金'):
        items=[i for i in invoices.values() if i['status']==name]
        doc.append(f'<details class="sheet"><summary>{escape(name)}　{len(items)}件</summary>')
        doc.extend(invoice(i) for i in items);doc.append('</details>')
    doc.append(f'<h2 id="totals">全体の検算</h2><p>割当実入金 <b>{yen(totals["allocated_cash_jpy"])}</b>　許容手数料 {yen(totals["allowed_fee_jpy"])}　未回収 {yen(totals["unrecovered_jpy"])}</p>')
    for eq in data['equations']:
        doc.append(f'<p class="sheet">{escape(eq["name"])}<br>{yen(eq["left"])} ＝ {yen(eq["right"])}　差額 {yen(eq["difference"])}</p>')
    doc.append(f'<p>基準日後の入金は {counts["bank_future"]}件・{yen(totals["bank_future_jpy"])}。対象入金の合計から除外しています。</p>')
    doc.append(f'<p><a href="bank-credits-asof-{escape(data["as_of"])}.csv">全入金の明細</a> · <a href="allocations.csv">割当の全明細</a> · <a href="candidate-references.csv">保留候補の一覧</a></p>')
    doc.append(f'<footer>作成 {escape(created)} · 架空資料 · 人による検収前</footer></main><script>{SCRIPT}</script></html>')
    return '\n'.join(doc)+'\n'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--created',required=True)
    args=parser.parse_args()
    html=render(json.loads(args.report.read_text()),args.created)
    with args.output.open('x',encoding='utf-8') as stream:
        stream.write(html)
