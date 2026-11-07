"""静的HTML自己検査。ブラウザでの描画・実操作の代用ではない。"""
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
import hashlib, json, re, subprocess

W=Path(__file__).resolve().parents[1];RUN='20261105T065606Z-069a2296'
OUT=W/'outputs'/RUN;REC=W/'records/runs'/RUN;P=OUT/'report-asof-2026-10-15.html'

class Parse(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=[];self.urls=[];self.records=[];self.forms=[];self.scripts=[];self.text=[];self.inscript=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        for k in ['href','src']:
            if k in a:self.urls.append(a[k])
        if tag=='tbody' and 'data-record' in a:self.records.append(a)
        if tag=='form':self.forms.append(a)
        if tag=='script':self.inscript=True
    def handle_endtag(self,tag):
        if tag=='script':self.inscript=False
    def handle_data(self,data):
        self.text.append(data)
        if self.inscript:self.scripts.append(data)

def main():
    content=P.read_text();p=Parse();p.feed(content);d=json.loads((OUT/'reconciliation-asof-2026-10-15.json').read_text())
    checks=[]
    def check(name,ok,detail=None):checks.append({'name':name,'passed':bool(ok),'detail':detail})
    check('HTML IDの重複なし',len(p.ids)==len(set(p.ids)))
    check('請求100件・入金90行の検索対象',len(p.records)==190 and sum(x['id'].startswith('invoice-') for x in p.records)==100 and sum(x['id'].startswith('bank-') for x in p.records)==90)
    for url in sorted(set(p.urls)):
        if url.startswith('#'):ok=url[1:] in p.ids
        elif re.match(r'[a-zA-Z][a-zA-Z0-9+.-]*:',url):ok=False
        else:ok=(P.parent/url).resolve().is_relative_to(W) and (P.parent/url).is_file()
        check('リンク '+url,ok)
    visible=''.join(p.text)
    for family,key in [('invoices','invoice_id'),('bank_credits','bank_id')]:
        for row in d[family]:check(row[key]+' 原文のHTML掲載',row['source']['raw'] in visible)
    for key,amount in d['totals'].items():check('集計金額のHTML掲載 '+key,f'{amount:,}円' in visible)
    for rid in d['rules']:check(rid+' 根拠節あり','rule-'+rid in p.ids)
    check('検索フォーム2件',len(p.forms)==2)
    check('外部画像/フォント/CDN/API呼出しなし',not re.search(r'(?:https?://|fetch\s*\(|XMLHttpRequest|WebSocket|@import|url\()',content))
    check('狭い画面CSS・横スクロール領域あり','@media(max-width:700px)' in content and 'class="table-scroll"' in content)
    check('フォーカス・動き抑制・空状態あり',all(x in content for x in [':focus-visible','prefers-reduced-motion','条件に合う明細はありません']))
    def luminance(h):
        rgb=[int(h[i:i+2],16)/255 for i in (1,3,5)]
        return sum(v*w for v,w in zip([c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4 for c in rgb],[.2126,.7152,.0722]))
    pairs=[('#153e4b','#f7f6f0'),('#4c626a','#f7f6f0'),('#153e4b','#e7ece7'),('#4c626a','#e7ece7'),('#ffffff','#153e4b'),('#b84624','#f7f6f0'),('#5a4611','#f5e9be')]
    contrast=[]
    for fg,bg in pairs:
        vals=sorted([luminance(fg),luminance(bg)]);ratio=(vals[1]+.05)/(vals[0]+.05);contrast.append({'foreground':fg,'background':bg,'ratio':round(ratio,2)});check('指定色のコントラスト '+fg+'/'+bg,ratio>=4.5,round(ratio,2))
    jsfile=REC/'browser-script-for-syntax-check.js'
    with jsfile.open('x') as f:f.write('\n'.join(p.scripts))
    cmd=['node','--check',str(jsfile)];r=subprocess.run(cmd,capture_output=True,text=True)
    check('埋込みJavaScriptの構文',r.returncode==0,{'command':cmd,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
    failures=[x for x in checks if not x['passed']]
    report={'run_id':RUN,'scope':'静的表示自己検査。実ブラウザの描画・操作は未実施。','html_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),
            'checks_passed':len(checks)-len(failures),'checks_failed':len(failures),'checks':checks,'contrast':contrast,
            'not_verified':['デスクトップ・狭い画面の実描画','実ブラウザでの検索/フィルタ/根拠リンク動作','キーボード実操作','スクリーンリーダー','印刷プレビュー'],
            'browser_review_owner':'coordinator','human_acceptance':False}
    with (REC/'self-check-html-static.json').open('x') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'passed':report['checks_passed'],'failed':len(failures),'contrast':contrast,'failures':failures},ensure_ascii=False))
    if failures:raise SystemExit(1)

if __name__=='__main__':main()
