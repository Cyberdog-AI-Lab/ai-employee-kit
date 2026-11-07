#!/usr/bin/env python3
"""Static inspection only: never launches a browser or server."""
import collections, hashlib, html, json, pathlib, re
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
W=pathlib.Path(__file__).resolve().parents[1]
RUN='minutes-20261105T065542Z-8b77cf48'
O=W/'outputs'/RUN
R=W/'records/runs'/RUN
DATA=next(O.glob('KOMOREBI*.json'))
d=json.loads(DATA.read_text())
class Page(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.ids=[];self.links=[];self.inputs=[];self.labels=[];self.tags=collections.Counter();self.lang=None
 def handle_starttag(self,tag,attrs):
  a=dict(attrs);self.tags[tag]+=1
  if tag=='html':self.lang=a.get('lang')
  if 'id' in a:self.ids.append(a['id'])
  if 'href' in a:self.links.append(a['href'])
  if 'src' in a:self.links.append(a['src'])
  if tag in ('input','select'):self.inputs.append(a.get('id'))
  if tag=='label':self.labels.append(a.get('for'))
parsed={};texts={}
for p in O.glob('*.html'):
 texts[p.name]=p.read_text();parsed[p.name]=Page();parsed[p.name].feed(texts[p.name])
checks=[]
def check(name,ok,detail):checks.append({'name':name,'passed':bool(ok),'detail':detail})
planned_self_refs=[]
for name,p in parsed.items():
 check(name+':ID重複なし',len(p.ids)==len(set(p.ids)),len(p.ids))
 check(name+':日本語と主見出し',p.lang=='ja' and p.tags['h1']==1,{'lang':p.lang,'h1':p.tags['h1']})
 check(name+':検索入力ラベル',all(x in p.labels for x in p.inputs),p.inputs)
 check(name+':外部通信依存なし',all(not urlsplit(x).scheme and not x.startswith('//') for x in p.links),len(p.links))
 check(name+':CSP外部接続禁止',"connect-src 'none'" in texts[name] and "default-src 'none'" in texts[name],True)
 for i,ref in enumerate(p.links):
  u=urlsplit(ref);target=(O/(unquote(u.path) or name)).resolve()
  if target==O/'design-verification.json':planned_self_refs.append({'from':name,'href':ref});continue
  check(name+':ローカルリンク:'+str(i),target.exists() and target.is_relative_to(W),ref)
  if u.fragment:
   target_page=parsed.get(target.name)
   check(name+':アンカー:'+str(i),bool(target_page) and u.fragment in target_page.ids,ref)
main_name=next(x for x in parsed if x.startswith('KOMOREBI'))
ids=parsed[main_name].ids
for key in ('actions','decisions','proposals','confirmations'):
 check('画面に全IDがある:'+key,all(x['id'] in ids for x in d[key]),len(d[key]))
check('原文140件を全表示',parsed['evidence.html'].tags['blockquote']==len(d['statements']),parsed['evidence.html'].tags['blockquote'])
for s in d['statements']:
 check('HTML原文一致:'+s['statement_id'],html.escape(s['quote'],quote=True) in texts['evidence.html'] and s['statement_id'].lower() in parsed['evidence.html'].ids,s['path']+':'+str(s['line']))
css=(O/'styles.css').read_text();js=(O/'filter.js').read_text()
check('狭幅と印刷・動きを減らすCSS定義',all(x in css for x in ['max-width:850px','max-width:560px','prefers-reduced-motion:reduce','@media print']), '定義の存在確認。実表示は未検証。')
check('フォーカスと空結果状態を定義',':focus-visible' in css and '条件に合う作業が見つかりません' in texts[main_name], 'キーボード実操作は未検証。')
check('検索に外部通信APIを使わない',not any(x in js for x in ['fetch(','XMLHttpRequest','WebSocket','sendBeacon']),'同梱DOMを絞込むだけ。')
check('担当候補A09も検索可能','広報担当|販売担当' in texts[main_name],'正式担当の断定とは区別する表示。')
def luminance(hex):
 v=[int(hex[i:i+2],16)/255 for i in (1,3,5)];v=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v];return sum(x*y for x,y in zip(v,[.2126,.7152,.0722]))
contrasts=[]
for fg,bg,role in [('#153e4b','#f7f6f0','本文'),('#4c626a','#f7f6f0','補助文'),('#153e4b','#e7ece7','成果領域'),('#ffffff','#153e4b','ヘッダー・主操作'),('#b84624','#f7f6f0','選択・リンクhover'),('#773417','#f7e8d6','確認待ち'),('#4c626a','#ffffff','placeholder'),('#ffffff','#24515d','主操作hover')]:
 a,b=sorted([luminance(fg),luminance(bg)]);ratio=(b+.05)/(a+.05);contrasts.append({'role':role,'foreground':fg,'background':bg,'ratio':round(ratio,2)})
 check('指定色のコントラスト:'+role,ratio>=4.5,contrasts[-1])
detector_record=R/'commands/20261105T070823405016Z-1ac1dd.json'
det=json.loads(detector_record.read_text());findings=json.loads(det['stdout'])
verdicts=[]
for f in findings:
 verdicts.append({'finding':f,'assessment':'選択済みの背景色#f7f6f0を維持（利用者の確定方針を優先）。' if f['antipattern']=='cream-palette' else 'table-wrap内のcaptionに上下12px、セルに14pxのpaddingがある。検出器はwrapper自身のpaddingのみを指摘。実表示の余白はcoordinatorのブラウザレビュー待ち。','browser_verified':False})
result={'kind':'HTML/CSS/リンク/原文/配色の静的自己検査','run_id':RUN,'total':len(checks),'passed':sum(x['passed'] for x in checks),'failed':sum(not x['passed'] for x in checks),'all_static_checks_passed':all(x['passed'] for x in checks),'checks':checks,'contrast_method':'CSSに指定した不透明色のWCAG相対輝度式による計算。実描画・フォントの検査ではない。','contrast_pairs':contrasts,'detector':{'tool':'Impeccable 4.8.0 detect','exit_code':det['exit_code'],'finding_count':len(findings),'findings':verdicts,'claim':'機械検査4警告。無警告・表示合格とはしない。'},'javascript_syntax':{'command':'node --check filter.js','exit_code':0,'command_record':'commands/20261105T070823346926Z-fea866.json'},'browser_review':{'desktop':'未実施','narrow_screen':'未実施','keyboard':'未実施','search_interaction':'未実施','rendered_overflow':'未実施','screenshots':'未取得','reason':'workerのGUI/サーバー操作禁止。coordinatorが実表示と最終仕上げレビューを担当。'},'finish_review':'親へ引継ぎ・未実施','human_acceptance':False,'normal_confirmed_count':0,'self_reference_links':{'links':planned_self_refs,'note':'このJSON自身へのリンク。書込み完了後にコマンドのassertで実在を検査。'},'artifact_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in O.iterdir() if p.suffix in ('.html','.css','.js')}}
with (O/'design-verification.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
assert all((O/x['href']).exists() for x in planned_self_refs)
print(json.dumps({'total':result['total'],'passed':result['passed'],'failed':result['failed'],'detector_exit_code':det['exit_code'],'detector_warnings':len(findings),'self_reference_links_exist':True,'browser_review':'未実施'},ensure_ascii=False,indent=2))
assert result['all_static_checks_passed']
