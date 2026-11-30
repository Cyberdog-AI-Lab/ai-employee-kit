"""Render printable slips with relative links to the actual papers, loaded on request."""
from collections import Counter
from datetime import date
from html import escape
from pathlib import PurePosixPath
from urllib.parse import quote


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f2f1e9;color:#23362b;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Hiragino Kaku Gothic ProN","Yu Gothic",sans-serif}
main{max-width:1040px;margin:auto;padding:20px clamp(12px,3vw,38px) 32px}header{display:flex;align-items:center;justify-content:space-between;gap:8px;border-top:5px solid #28563e;border-bottom:1px solid #a5b1a1;padding:9px 0;color:#375842}
.brand{font:bold 21px "Hiragino Mincho ProN","Yu Mincho",serif}.brand b{font:18px sans-serif;border:1px solid currentColor;border-radius:5px;margin-right:6px;padding:0 3px}.date{font:600 clamp(26px,4.3vw,39px)/1.4 "Hiragino Mincho ProN","Yu Mincho",serif;margin:12px 0}.date small{font:600 13px sans-serif;color:#546651}
h2,p{margin:0}h2,summary{font-size:18px}h3{font-size:16px;margin:10px 0 4px}.prep{background:#204b38;color:white;border-radius:6px;padding:14px clamp(14px,3vw,26px)}.prep h2{font-size:15px;color:#e0ebdb}.tiles{display:flex;align-items:end;gap:clamp(14px,5vw,58px);margin-top:5px}.tile{display:grid}.tile b{font-size:36px;line-height:1.25;font-variant-numeric:tabular-nums}.tile b small{font-size:14px;margin-left:2px}.tile.total{margin-left:auto;border-left:1px solid #93ae99;padding-left:16px}
.note{margin:10px 0;background:#fff1d9;border-left:4px solid #a95724;padding:8px 12px;color:#653914}.note strong{color:#703418}.paper,details{background:#fffef8;border:1px solid #c8cebf;border-radius:6px;margin:10px 0;overflow:hidden}.section{background:#e6ebdf;display:flex;justify-content:space-between;align-items:baseline;gap:8px;padding:9px 16px}.section b{font-size:17px}.section span{font-size:14px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:left;border-bottom:1px solid #e0e3d6;padding:6px 10px}tr:last-child td{border:0}th{font-size:13px;font-weight:600;color:#526454}td.num,th.num{text-align:right}td.sum{font-weight:bold;color:#254f39}td:first-child,th:first-child{padding-left:16px}td:last-child,th:last-child{padding-right:16px}.flag{color:#813c19;background:#f9e6c9;border-radius:3px;padding:1px 6px;font-size:13px;font-weight:600}.empty{color:#697568}.sub{color:#536658;font-size:14px}
summary{cursor:pointer;font-weight:650;padding:10px 16px}summary span{font-size:14px;font-weight:500;color:#556553;margin-left:.5em}.detail{padding:0 16px 12px}.event{padding:8px 0;border-top:1px solid #dde1d7;display:grid;grid-template-columns:4em 1fr;gap:0 7px}.event time{grid-row:span 2;font-weight:bold;color:#375a43}.event small{font-size:13px}.sources{display:flex;flex-wrap:wrap;gap:5px 12px}.sources a,a{color:#24553e;text-underline-offset:3px}.sources a{padding:3px 0}.notes{font-size:13px;color:#506052;text-align:right}a:focus-visible,summary:focus-visible{outline:3px solid #a85724;outline-offset:-1px}
@media(max-width:600px){body{font-size:14px}main{padding:10px}.tile b{font-size:28px}.tiles{gap:10px}.tile.total{padding-left:9px}.section{padding:8px 10px}.tablewrap{padding:0 10px}table,tbody{display:block}thead{position:absolute;width:1px;height:1px;clip-path:inset(50%);overflow:hidden}tbody tr{display:flex;flex-wrap:wrap;column-gap:12px;row-gap:2px;padding:7px 0;border-bottom:1px solid #d7decf}td,td:first-child,td:last-child{padding:0;border:0}.customer{width:100%;font-weight:bold}.num::before{content:attr(data-label) " ";font-size:12px;color:#526454}.site{width:100%}.when{margin-left:auto}.site::before{content:"受渡場所　";font-size:12px;color:#526454}.when::before{content:"希望時刻　";font-size:12px;color:#526454}.section{flex-wrap:wrap}.event{grid-template-columns:3.2em 1fr}}
@media print{@page{size:A4 portrait;margin:12mm}body{background:white;font-size:10pt}main{padding:0;max-width:none}.prep{color:#183728;background:white;border:1px solid #56715c}.prep h2{color:#294c37}.tile b{font-size:24px}.date{font-size:24px}header{padding:4px}.paper{break-inside:auto}.note,.event,tr{break-inside:avoid}details:not([open]){display:none}.sources{display:none}a{color:inherit}.section,th,td{padding-top:4px;padding-bottom:4px}}
"""


def esc(value):
    return escape(str(value), quote=True)


def paper_link(source, label, page=1):
    href = "../../" + quote(source, safe="/")
    if PurePosixPath(source).suffix.lower() == ".pdf":
        href += f"#page={int(page)}"
    return f'<a href="{esc(href)}" target="_blank" rel="noopener noreferrer">{esc(label)}</a>'


def render(result, pages):
    day = date.fromisoformat(result["parameters"]["delivery_date"])
    date_text = f"{day.month}月{day.day}日（{'月火水木金土日'[day.weekday()]}）"
    orders = result["orders"]
    holds = result["holds"]
    products = list(result["kitchen"])
    deliveries = {}
    for row in orders:
        key = row["customer"], row["source"], row["place"], row.get("delivery_time")
        deliveries.setdefault(key, Counter())[row["item"]] += row["qty"]
    locations = sorted({company for company, _, place, _ in deliveries if not place})
    tiles = "".join(f'<div class="tile"><span>{esc(item)}</span><b>{v}<small>個</small></b></div>'
                    for item, v in result["kitchen"].items())
    prep_label = "読取済み小計" if holds else "仕込み合計"
    load_label = "積込小計" if holds else "積込合計"
    alerts = []
    if locations:
        targets = "・".join(esc(v) for v in locations)
        alerts.append(f'<p class="note"><strong>受渡場所の確認　{len(locations)}社</strong>　配達担当が出発前に{targets}へ受渡場所を聞く</p>')
    for h in holds:
        alerts.append(f'<p class="note"><strong>受付確認待ち</strong>　{esc(h["reason"])}　{paper_link(h["source"], "原票", h["page"])}</p>')
    def short(name):
        return name.removesuffix("弁当") or name
    headers = "".join(f'<th class="num" scope="col">{esc(short(p))}</th>' for p in products)
    loads = []
    for (company, source, place, arrival), counts in deliveries.items():
        amounts = "".join(f'<td class="num" data-label="{esc(short(p))}">{counts.get(p, "–")}</td>' for p in products)
        point = esc(place) if place else '<span class="flag">要確認</span>'
        loads.append(f'<tr><td class="customer">{esc(company)}</td>{amounts}<td class="num sum" data-label="計">{sum(counts.values())}</td>'
                     f'<td class="site">{point}</td><td class="when">{esc(arrival or "—")}</td></tr>')
    events = []
    for c in result["changes"]:
        evidence = [paper_link(c["fax"], "元のFAX", c["fax_page"])]
        if c.get("previous_memo"):
            evidence.append(paper_link(c["previous_memo"], "直前の変更メモ"))
        evidence.append(paper_link(c["memo"], "今回の電話メモ", c["page"]))
        events.append(f'<div class="event"><time>{esc(c["received"][-5:])}</time><b>{esc(c["customer"])} · {esc(short(c["item"]))}'
                      f'　{c["before"]} → {c["after"]}個（{c["delta"]:+}）</b><small>{" ／ ".join(evidence)}</small></div>')
    reads = {(r["source"], r["page"]):r for r in result["readings"]}
    sources = []
    for p in sorted(pages, key=lambda x:(x["source"], x["page"])):
        r = reads[p["source"], p["page"]]
        kind = {"fax":"FAX", "change":"電話メモ"}.get(r["kind"], "要確認")
        who = r.get("customer") or "受付確認"
        time = (r.get("received") or "")[-5:]
        sources.append(paper_link(p["source"], f"{who} {kind} {time} · p.{p['page']}", p["page"]))
    customer_count = len({r["customer"] for r in orders})
    changes = result["changes"]
    return f"""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{date_text}の厨房票・積込票｜こよみ弁当</title><style>{STYLE}</style>
<main><header><div class="brand"><b aria-hidden="true">田</b>こよみ弁当</div><span>法人昼食配達</span></header>
<h1 class="date"><small>{day.year}年 お届け日</small>　{date_text}</h1>
<section class="prep"><h2>厨房票</h2><div class="tiles">{tiles}<div class="tile total"><span>{prep_label}</span><b>{result['kitchen_total']}<small>個</small></b></div></div></section>
{''.join(alerts)}<section class="paper"><div class="section"><h2>積込票</h2><span>届け先 {customer_count}社　<b>{load_label} {result['load_total']}個</b></span></div>
<div class="tablewrap"><table><thead><tr><th scope="col">お届け先</th>{headers}<th class="num" scope="col">計（個）</th><th scope="col">受渡場所</th><th scope="col">希望時刻</th></tr></thead><tbody>{''.join(loads)}</tbody></table></div></section>
<details><summary>店主の照合控え<span>数量変更 {len(changes)}件　差引 {sum(c['delta'] for c in changes):+}個</span></summary>
<div class="detail">{''.join(events) or '<p>反映した数量変更はありません。</p>'}<h3>読み取った原票</h3><div class="sources">{''.join(sources)}</div></div></details>
<p class="notes">{'数量に受付確認待ちあり' if holds else '厨房・積込の個数を照合済み'}　／　店主の検収待ち</p></main></html>"""
