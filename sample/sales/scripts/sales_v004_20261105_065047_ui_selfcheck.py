from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
from collections import Counter
from datetime import datetime,timezone
import json,re,hashlib,subprocess
W=Path(__file__).resolve().parents[1];RUN='20261105T065047Z-0c7e1996';O=W/'outputs'/RUN;R=W/'records/runs'/RUN;B=O/'business-v2'
class Page(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.ids=[];self.links=[];self.labels=[];self.controls=[];self.script=False;self.raw='';self.question_ids=[];self.code=False;self.code_values=[];self.code_current=''
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.append(a['id'])
  if 'href' in a:self.links.append(a['href'])
  if 'src' in a:self.links.append(a['src'])
  if tag=='label':self.labels.append(a.get('for'))
  if tag in ['input','select']:self.controls.append(a.get('id'))
  if tag=='script' and a.get('id')=='raw-row-data':self.script=True
  if tag=='details' and a.get('class')=='question':self.question_ids.append(a['id'])
  if tag=='code':self.code=True;self.code_current=''
 def handle_endtag(self,tag):
  if tag=='script':self.script=False
  if tag=='code':self.code=False;self.code_values.append(self.code_current)
 def handle_data(self,data):
  if self.script:self.raw+=data
  if self.code:self.code_current+=data
pages={}
for name in ['index.html','sources.html']:
 p=Page();p.feed((O/name).read_text());pages[name]=p
checks=[]
def chk(name,condition,detail):checks.append({'name':name,'passed':bool(condition),'detail':detail})
for name,p in pages.items():chk(name+' ID重複なし',len(p.ids)==len(set(p.ids)),len(p.ids))
errors=[]
for name,p in pages.items():
 for href in p.links:
  u=urlsplit(href)
  if u.scheme or u.netloc:errors.append((name,href,'external'))
  else:
   target=unquote(u.path) or name;f=(O/target).resolve()
   if not f.is_relative_to(O) or not f.is_file():errors.append((name,href,'missing/outside'))
   elif u.fragment and (target not in pages or unquote(u.fragment) not in pages[target].ids):errors.append((name,href,'anchor missing'))
chk('全静的リンク・原行アンカーの実在とローカル範囲',not errors,{'links_checked':sum(len(p.links) for p in pages.values()),'errors':errors})
chk('検索欄・選択欄にlabel対応',all(x in pages['index.html'].labels for x in pages['index.html'].controls),pages['index.html'].controls)
sales=json.loads((B/'sales-rows.json').read_text());returns=json.loads((B/'return-rows.json').read_text());issues=json.loads((B/'confirmation-items.json').read_text())
raw=json.loads(pages['index.html'].raw)
expected=[{'kind':'売上','source_ref':r['source_ref'],'period_role':r['period_role'],'values':r['values']} for r in sales]+[{'kind':'返品','source_ref':r['source_ref'],'period_role':r['period_role'],'values':r['values']} for r in returns]
chk('検索用5842行の原記載を保持',raw==expected,len(raw))
chk('確認事項26件のHTML対応',pages['index.html'].question_ids==[q['issue_id'] for q in issues],len(issues))
rawlines=[]
for f in json.loads((B/'file-inventory.json').read_text()):rawlines.extend(line or '\u00a0' for line in (W/f['source_file']).read_text(encoding='utf-8-sig').splitlines())
chk('原資料ビューの全行原文一致',pages['sources.html'].code_values==rawlines,len(rawlines))
css=(O/'styles.css').read_text();js=(O/'dashboard.js').read_text()
chk('外部依存・送信コードなし',not re.search(r'(https?://|@import|url\(|fetch\(|XMLHttpRequest|WebSocket|sendBeacon)',css+js),{'scope':'CSS/JS静的確認。ネットワーク隔離を保証する検査ではない。'})
chk('狭い画面・フォーカス・動き抑制を定義',all(t in css for t in ['max-width:640px','max-width:950px',':focus-visible','prefers-reduced-motion','[hidden]']),{'rendered_verification':False})
def lum(h):
 rgb=[int(h[i:i+2],16)/255 for i in (1,3,5)];rgb=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb];return .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2]
pairs=[('#153e4b','#f7f6f0'),('#ffffff','#153e4b'),('#4c626a','#f7f6f0'),('#4c626a','#e7ece7'),('#ffffff','#b84624'),('#5a4611','#f5e9be'),('#536970','#ffffff'),('#744313','#ffffff')]
contrast=[{'foreground':a,'background':b,'ratio':round((max(lum(a),lum(b))+.05)/(min(lum(a),lum(b))+.05),3)} for a,b in pairs]
chk('指定本文色の静的コントラスト4.5以上',all(x['ratio']>=4.5 for x in contrast),contrast)
text=(O/'index.html').read_text()
chk('検収待ち・未集計と確認担当の表示',all(x in text for x in ['金額は未集計・人の検収待ち','店舗・経理','営業事務本人','独立検算','実ブラウザ']),True)
chk('開発用direction contract非配信',not any(x in text+(O/'sources.html').read_text()+css+js for x in ['OWN-WORLD:','Direction contract','seed:e7a5f2574e7c54be','FINISH:','THESIS:']),True)
det=json.loads((R/'impeccable-detector.json').read_text());findings=json.loads(det['stdout']);types=Counter(x['antipattern'] for x in findings)
res={'run_id':RUN,'at':datetime.now(timezone.utc).isoformat(),'scope':'HTML/CSS/JS静的自己検査。実ブラウザ・画面の視認・キーボード操作は未実施。','checks':checks,'passed':len([x for x in checks if x['passed']]),'failed':len([x for x in checks if not x['passed']]),'all_passed':all(x['passed'] for x in checks),'detector':{'exit_code':det['exit_code'],'count':len(findings),'types':dict(types),'interpretation':[{'rule':'cramped-padding / table-scroll','finding_count':2,'static_response':'表の子セルに16px/18pxのpaddingとcaptionに14px/18pxを定義。ラッパーのみの検出と判断するが、実表示は親へ確認依頼。'},{'rule':'cramped-padding / source-lines','finding_count':21,'static_response':'各行は行番号58px（小画面38px）＋gapのgridで本文を配置。左端に本文は接しない設計。実表示は親へ確認依頼。'},{'rule':'side-tab','finding_count':1,'static_response':'detailsの開閉を示す7px四方のCSS矢印のborder。カードの側面強調線ではない。'}],'rerun_performed':False,'rendered_resolution':'未検証・親担当のreview待ち'},'visual_review':{'desktop':'未実施','narrow':'未実施','keyboard':'未実施','rendered_contrast':'未実施','parent_owned':True},'human_acceptance':False}
with (R/'ui-selfcheck.json').open('x') as f:json.dump(res,f,ensure_ascii=False,indent=2)
print(json.dumps({'passed':res['passed'],'failed':res['failed'],'detector_exit':det['exit_code'],'detector_findings':len(findings),'types':dict(types)},ensure_ascii=False))
assert res['all_passed'],[x for x in checks if not x['passed']]
