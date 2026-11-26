"""Render a handoff from a saved meeting result without recomputing business values."""
import argparse
import json
from collections import defaultdict
from datetime import date
from html import escape
from pathlib import Path

CSS = """
:root { color-scheme:light; --ink:#173831; --muted:#4e655e; --line:#c7d4cc; --accent:#185748; --amber:#78400e; --wash:#fbf1df }
* { box-sizing:border-box }
body { margin:0; background:#fcfcf8; color:var(--ink); font:16px/1.55 system-ui,"Hiragino Kaku Gothic ProN","Yu Gothic",sans-serif }
main { max-width:68rem; margin:auto; padding:clamp(14px,3vw,38px); overflow-wrap:anywhere }
header { border-top:4px solid var(--accent); padding:.9rem 0 1.1rem }
h1,h2,h3,h4,p { margin:0 }
h1 { font-size:clamp(1.55rem,3.8vw,2.25rem); line-height:1.3; letter-spacing:-.025em }
h2,h3 { font-size:1.32rem; line-height:1.4 } h4 { font-size:1.1rem }
header p,footer { color:var(--muted); font-size:.85rem } header p { margin-top:.3rem; display:flex; flex-wrap:wrap; gap:0 .75rem }
a,summary { color:var(--accent); text-underline-offset:.2em } summary { cursor:pointer; width:fit-content; max-width:100%; padding:.3rem 0 }
:focus-visible { outline:3px solid #8e470e; outline-offset:3px }
.picker { padding:.15rem 0 .9rem; border-bottom:1px solid var(--line) }
.picker h2 { font-size:.92rem; margin-bottom:.45rem }
.choices { display:flex; flex-wrap:wrap; gap:.36rem }
.choices a { padding:.36rem .72rem; border:1px solid #a8bab0; border-radius:.3rem; text-decoration:none; color:var(--ink); font-weight:600; font-size:.91rem }
.choices a:hover { background:#edf3ec }
.choices a[aria-selected=true] { background:var(--accent); border-color:var(--accent); color:white }
.person { padding:1rem 0; display:grid; gap:.7rem; align-items:start }
.person h3,.related { grid-column:1/-1 }
.ready,.review { min-width:0; padding:.8rem .9rem .9rem; border-top:3px solid var(--accent); background:#eef4ec }
.review { color:#503119; border-color:#a35a18; background:var(--wash) }
.review h4 { color:var(--amber) }
.count { font-size:.88rem; margin-left:.55rem; font-weight:550; white-space:nowrap }
.work-list,.candidates { list-style:none; padding:0; margin:.55rem 0 }
.work-list li { display:grid; grid-template-columns:5ch minmax(0,1fr); align-items:baseline; column-gap:.65rem; padding:.5rem 0; border-bottom:1px solid var(--line) }
time,.due { font-variant-numeric:tabular-nums; white-space:nowrap } .due { font-weight:720 }
.source { font-size:.85rem } .source summary { color:var(--muted) } .review .source summary { color:#725032 }
blockquote { margin:.4rem 0 .6rem; padding-left:.6rem; border-left:1px solid var(--line) }
cite { display:block; color:var(--muted); font-style:normal; font-size:.8rem }
.review-item,.item { margin-top:.55rem } .review-item + .review-item,.item + .item { padding-top:.65rem; border-top:1px solid var(--line) }
.candidates { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(8rem,100%),1fr)); gap:.35rem .55rem }
.candidates li { display:flex; flex-direction:column; align-items:start; padding:.4rem 0; border-block:1px solid #ddc9a8 }
.candidates b { font-size:1.32rem; line-height:1.4 }
.candidates small { color:#69472a; font-size:.81rem } .candidates small span { display:block }
.ask { margin:.55rem 0 .25rem } .ask strong { font-size:.9rem } .ask p { margin-top:.15rem }
.related { font-size:.92rem; color:var(--muted) }
.archive { border-top:1px solid var(--line); padding:.6rem 0 }
.archive > summary { font-weight:650 } .archive h2 { margin:1.5rem 0 .6rem }
footer { border-top:1px solid var(--line); padding-top:.6rem }
:target { scroll-margin-top:.65rem }
@media(min-width:660px) { .person { grid-template-columns:minmax(0,.88fr) minmax(0,1.12fr); gap:.8rem 1rem } }
@media(max-width:520px) { header { padding:.65rem 0 .7rem } .person { padding:.75rem 0 } }
@media screen { .person[hidden] { display:none } }
@media print {
  main { max-width:none; padding:0 } .picker { display:none }
  .person,.person[hidden] { display:block; padding:.6rem 0 }
  .ready,.review { margin:.5rem 0; background:white }
  h2,h3,h4 { break-after:avoid } .work-list li,blockquote { break-inside:avoid }
}
"""

SCRIPT = """
// Without scripting the links navigate a complete, printable document.
const choices = document.querySelector('.choices');
const tabs = Array.from(choices.querySelectorAll('a'));
const panels = new Map(tabs.map(tab => [tab.hash, document.getElementById(tab.getAttribute('aria-controls'))]));

function select(tab) {
  for (const link of tabs) {
    const active = link === tab;
    link.setAttribute('aria-selected', String(active));
    link.tabIndex = active ? 0 : -1;
    panels.get(link.hash).hidden = !active;
  }
}
function choose(tab) {
  select(tab);
  history.replaceState(null, '', tab.hash);
}
function reveal(target) {
  const panel = target.closest('.person');
  if (panel) select(tabs.find(tab => panels.get(tab.hash) === panel));
  for (let el = target.parentElement; el; el = el.parentElement) {
    if (el.tagName === 'DETAILS') el.open = true;
  }
}
function followFragment(event) {
  if (event && event.newURL !== location.href) return;
  const target = document.getElementById(location.hash.slice(1));
  if (target) {
    reveal(target);
    target.scrollIntoView();
  }
}
if (tabs.length) {
  choices.setAttribute('role', 'tablist');
  choices.setAttribute('aria-labelledby', 'work');
  for (const [index, tab] of tabs.entries()) {
    tab.setAttribute('role', 'tab');
    const panel = panels.get(tab.hash);
    panel.setAttribute('role', 'tabpanel');
    panel.setAttribute('aria-labelledby', tab.id);
    panel.tabIndex = 0;
    tab.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      choose(tab);
    });
    tab.addEventListener('keydown', event => {
      const next = {ArrowRight:(index+1)%tabs.length, ArrowLeft:(index+tabs.length-1)%tabs.length,
                    Home:0, End:tabs.length-1, ' ':index}[event.key];
      if (next === undefined) return;
      event.preventDefault();
      choose(tabs[next]);
      tabs[next].focus();
    });
  }
  select(tabs[0]);
}
document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#"]');
  if (!link || event.defaultPrevented || choices.contains(link) ||
      event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  const target = document.getElementById(link.hash.slice(1));
  if (!target) return;
  event.preventDefault();
  reveal(target);
  if (location.hash !== link.hash) history.pushState(null, '', link.hash);
  target.tabIndex = -1;
  target.focus({preventScroll:true});
  target.scrollIntoView({block:'nearest'});
});
window.addEventListener('hashchange', followFragment);
followFragment();

let closedBeforePrint = [];
window.addEventListener('beforeprint', () => {
  closedBeforePrint = Array.from(document.querySelectorAll('details:not([open])'));
  for (const item of closedBeforePrint) item.open = true;
});
window.addEventListener('afterprint', () => {
  for (const item of closedBeforePrint) item.open = false;
  closedBeforePrint = [];
});
"""


def render(data, created):
    statements = {row['statement_id']: row for row in data['statements']}
    questions = defaultdict(list)
    for question in data['confirmations']:
        questions[question['item_id']].append(question)

    base_year = date.fromisoformat(data['as_of']).year

    def day(value):
        dt = date.fromisoformat(value)
        label = f'{dt.month}/{dt.day:02d}' if dt.year == base_year else dt.strftime('%Y/%m/%d')
        return f'<time datetime="{dt.isoformat()}" aria-label="{dt.year}年{dt.month}月{dt.day}日">{label}</time>'

    def meeting(ref):
        s = statements[ref]
        return f'第{s["meeting"]}回（{day(s["meeting_date"])}）'

    def excerpts(refs):
        parts = []
        for ref in dict.fromkeys(refs):
            s = statements[ref]
            parts.append(f'<blockquote><cite>{meeting(ref)} · {escape(ref)}</cite>{escape(s["quote"])}</blockquote>')
        return ''.join(parts)

    def source(body, title):
        return f'<details class="source"><summary>{title}</summary>{body}</details>'

    def ask(q, date_candidates=()):
        recipient = escape(q['confirm_with'] or '確認先未定')
        question = escape(q['question'])
        for value in dict.fromkeys(candidate['value'] for candidate in date_candidates):
            question = question.replace(value, day(value))
        return (f'<div class="ask" id="{escape(q["id"])}"><strong>{recipient}への確認</strong>'
                f'<p>{question}</p></div>')

    def pending(item):
        return (bool(questions.get(item['id'])) or not item['due'] or not item['owner']
                or item['assignment_status'] not in {'記録あり','正式変更済み'}
                or item['deadline_status'] not in {'記録あり','正式変更済み'})

    def review_item(item):
        due_candidates = item.get('due_candidates', [])
        owner_candidates = item.get('owner_candidates', [])
        parts = [f'<article class="review-item" id="{escape(item["id"])}"><b>{escape(item["title"])}</b>']
        if not due_candidates:
            parts.append('<p>' + (f'期限 {day(item["due"])}' if item['due'] else '期限の記載なし') + '</p>')
        if not item['owner'] and not owner_candidates:
            parts.append('<p>担当の記載なし</p>')
        refs = list(item['evidence'])
        for candidates, field in ((due_candidates, '期限'), (owner_candidates, '担当')):
            if not candidates:
                continue
            parts.append(f'<ul class="candidates" aria-label="{field}の記録">')
            for row in candidates:
                value = day(row['value']) if field == '期限' else escape(row['value'])
                ref = row['source']
                parts.append(f'<li><b>{value}</b><small><span>{escape(row["authority"])}</span>{meeting(ref)}</small></li>')
                refs.append(ref)
            parts.append('</ul>')
        for q in questions.get(item['id'], []):
            parts.append(ask(q, due_candidates))
            refs.extend(q['evidence'])
        parts.append(source(excerpts(refs), 'この作業の原文・変更経緯'))
        parts.append('</article>')
        return ''.join(parts)

    unassigned = '担当を確認する仕事'
    groups = defaultdict(list)
    related = defaultdict(list)
    for item in data['actions']:
        if not item['is_open']:
            continue
        owner = item['owner'] if item['assignment_status'] in {'記録あり','正式変更済み'} else None
        groups[owner or unassigned].append(item)
        if not owner:
            for row in item.get('owner_candidates', []):
                related[row['value']].append(item)
    # Keep previously shared role anchors stable; order people by their first
    # appearance in the meeting action list (including closed actions).
    previous_order = list(dict.fromkeys([p for p in groups if p != unassigned] + list(related)))
    if unassigned in groups:
        previous_order.append(unassigned)
    anchors = {owner:f'role-{i}' for i,owner in enumerate(previous_order)}
    roster = [a['owner'] for a in data['actions'] if a['owner'] in anchors]
    people = list(dict.fromkeys(roster + previous_order))

    doc = ['<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
           '<title>体験販売会の引継ぎ</title><style>'+CSS+'</style><main>',
           f'<header><h1>体験販売会の引継ぎ</h1><p><span>{base_year}年 · 第{data["metrics"]["meetings"]}回会議（{day(data["meeting_cutoff"])}）まで</span><span>期限の基準日 {day(data["as_of"])}</span></p></header>',
           '<nav class="picker" aria-labelledby="work"><h2 id="work">担当を選ぶ</h2><div class="choices">']
    for person in people:
        role = anchors[person]
        doc.append(f'<a id="tab-{role}" href="#{role}" aria-controls="panel-{role}">{escape(person)}</a>')
    doc.append('</div></nav>')
    for person in people:
        ready, held = [], []
        for item in groups[person]:
            (held if pending(item) else ready).append(item)
        doc.append(f'<section class="person" id="panel-{anchors[person]}" aria-labelledby="{anchors[person]}"><h3 id="{anchors[person]}">{escape(person)}</h3>')
        doc.append(f'<div class="ready"><h4>引き継げる作業<span class="count">{len(ready)}件</span></h4>')
        if ready:
            ready.sort(key=lambda a:(a['due'], a['id']))
            doc.append('<ul class="work-list" aria-label="期限順の作業">')
            for a in ready:
                doc.append(f'<li id="{escape(a["id"])}"><span class="due">{day(a["due"])}</span><span>{escape(a["title"])}</span></li>')
            doc.append('</ul>')
            details = ''.join(f'<b>{escape(a["title"])}</b>{excerpts(a["evidence"])}' for a in ready)
            doc.append(source(details, '確定作業の原文・変更経緯'))
        doc.append('</div>')
        doc.append(f'<div class="review"><h4>責任者に要確認<span class="count">{len(held) + len(related[person])}件</span></h4>')
        doc.extend(review_item(item) for item in held)
        for item in related[person]:
            doc.append(f'<p class="related">担当変更を確認中　<a href="#{escape(item["id"])}">{escape(item["title"])}</a></p>')
        doc.append('</div></section>')

    def secondary(item, label, value):
        refs = list(item['evidence'])
        parts = [f'<div class="item" id="{escape(item["id"])}"><b>{escape(label)}</b>　{escape(value)}']
        for q in questions.get(item['id'], []):
            parts.append(ask(q))
            refs.extend(q['evidence'])
        return ''.join(parts) + source(excerpts(refs), '原文・変更経緯') + '</div>'

    doc.append('<details class="archive"><summary>会議全体の決定・提案・完了記録と原文</summary><h2 id="decisions">今も有効な決定事項</h2>')
    doc.extend(secondary(d,d['topic'],d['value']) for d in data['decisions'])
    doc.append('<h2 id="proposals">提案と、行き先を確認する発言</h2>')
    doc.extend(secondary(p,p['status'],p['proposal']) for p in data['proposals'])
    for q in questions.get(None, []):
        doc.append(ask(q)+source(excerpts(q['evidence']), '確認に使う原文'))
    doc.append('<h2 id="closed">完了・取消の仕事</h2>')
    for status in ('完了','取消'):
        closed = [a for a in data['actions'] if a['status'] == status]
        doc.append(f'<details><summary>{status}した仕事（{len(closed)}件）</summary>')
        for a in closed:
            doc.append(f'<div class="item" id="{escape(a["id"])}">{escape(a["title"])}{source(excerpts(a["evidence"]), "作業の原文・変更経緯")}</div>')
        doc.append('</details>')
    doc.append(source(excerpts(statements), f'全会議の原文（{len(statements)}発言）'))
    doc.append('</details>')
    doc.append(f'<footer>{escape(data["project_id"])} · 表示作成 {escape(created)} · 架空資料による試作 · 人による検収前</footer></main><script>{SCRIPT}</script></html>')
    return '\n'.join(doc)+'\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--created',required=True)
    args = parser.parse_args()
    result = render(json.loads(args.report.read_text()),args.created)
    with args.destination.open('x',encoding='utf-8') as out:
        out.write(result)
