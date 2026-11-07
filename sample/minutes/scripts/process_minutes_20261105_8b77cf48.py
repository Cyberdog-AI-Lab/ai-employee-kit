#!/usr/bin/env python3
"""KOMOREBI raw-meeting reducer, v1, created for this run.

No old processor/result/expectation is read. Formal events are parsed from raw
statements. Explicit semantic links for unnumbered later notes are documented
in semantic_links; those notes never mutate confirmed assignments/dates.
"""
import collections
import csv
import datetime as dt
import hashlib
import json
import pathlib
import re

W=pathlib.Path(__file__).resolve().parents[1]
RUN='minutes-20261105T065542Z-8b77cf48'
R=W/'records/runs'/RUN
O=W/'outputs'/RUN
AS_OF=dt.date.fromisoformat('2026-10-15')
CUTOFF=dt.date.fromisoformat('2026-10-12')
PROJECT='KOMOREBI-EVENT-2026'
PREFIX=PROJECT+'_meeting-08_2026-10-12_created-2026-11-05'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def writej(p,x):
    with p.open('x') as f: json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def csvout(name,rows,fields):
    with (O/name).open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader()
        for row in rows:
            writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in row.items() if k in fields})

before=json.loads((R/'hash-before.json').read_text())
native=json.loads((R/'session-evidence.json').read_text())
turn=[x['payload'] for x in native['selected_metadata_only'] if x['type']=='turn_context'][-1]
assert (turn['model'],turn['effort'])==('gpt-6-astra','xhigh')
assert before['all_passed']
for p,h in before['input_sha256'].items(): assert sha(W/p)==h
assert not O.exists(),'New run only: refuse to replace any result'
assert O.parent.resolve().is_relative_to(W)
O.mkdir(parents=True)

statements=[]; sources={}; files=[]
for p in sorted((W/'inputs/meetings').glob('*.md')):
    date=dt.date.fromisoformat(p.name[:10])
    if date>CUTOFF: continue
    raw=p.read_text()
    assert f'案件ID: {PROJECT}' in raw
    mid=int(re.search(r'meeting-(\d+)',p.name).group(1))
    ids=[]
    for line_no,line in enumerate(raw.splitlines(),1):
        m=re.fullmatch(r'\[(M\d{2}-\d{3})\] (.+)',line)
        if not m: continue
        sid,body=m.groups()
        assert sid not in sources
        s={'statement_id':sid,'meeting':mid,'meeting_date':str(date),'path':str(p.relative_to(W)),
           'line':line_no,'quote':body,'original_line':line,'classification':'背景・協議','linked_items':[],
           'effect':'正式決定・宿題更新には採用しない。原文を協議経緯として保持。'}
        sources[sid]=s;statements.append(s);ids.append(sid)
    files.append({'path':str(p.relative_to(W)),'meeting':mid,'meeting_date':str(date),'sha256':sha(p),'statements':ids})

actions={};decisions={};proposals={};changes=[];issues=[];semantic_links=[]

def hist(obj,s,field,old,new,event):
    h={'item_id':obj['id'],'statement_id':s['statement_id'],'meeting_date':s['meeting_date'],'field':field,'before':old,'after':new,'event':event}
    obj['history'].append(h)
    if event!='初出': changes.append(h)
    if s['statement_id'] not in obj['evidence']:obj['evidence'].append(s['statement_id'])

def link(s,obj):
    if obj['id'] not in s['linked_items']:s['linked_items'].append(obj['id'])
    if s['statement_id'] not in obj['evidence']:obj['evidence'].append(s['statement_id'])

def issue(item,kind,question,evidence,impact,requester=None):
    row={'id':f'Q{len(issues)+1:02d}','item_id':item,'kind':kind,'question':question,
         'evidence':evidence,'confirm_with':'企画責任者','requester':requester,
         'requester_note':'原メモに確認担当の指定がないため、確認行為の担当者は未割当。' if requester is None else '正式な現行担当者が確認する（業務Skillの手順）。',
         'impact':impact,'status':'確認待ち'}
    issues.append(row);return row

for s in statements:
    q=s['quote'];sid=s['statement_id']
    if re.match(r'会議日 ',q):s['classification']='会議情報';s['effect']='対象会議・架空資料の識別';continue
    m=re.fullmatch(r'宿題 (A\d+)「(.+)」。担当は(.+)。期限は(.+)。着手状況は(.+)。',q)
    if m:
        aid,title,owner,due,status=m.groups()
        assert aid not in actions
        obj={'id':aid,'title':title,'owner':None if owner=='未定' else owner,'due':None if due=='未定' else due,
             'status':status,'assignment_status':'未定' if owner=='未定' else '記録あり','deadline_status':'未定' if due=='未定' else '記録あり',
             'owner_source':sid,'due_source':sid,'status_source':sid,'evidence':[sid],'history':[],'related_notes':[]}
        actions[aid]=obj;hist(obj,s,'initial',None,{'owner':obj['owner'],'due':obj['due'],'status':status},'初出');link(s,obj)
        s['classification']='宿題設定';s['effect']='担当・期限・着手状況を原文どおり初期登録';continue
    m=re.fullmatch(r'企画責任者の決定記録 (D\d+): (.+?)は「(.+)」にする。.+',q)
    if m:
        did,title,value=m.groups();assert did not in decisions
        obj={'id':did,'topic':title,'value':value,'status':'正式決定','current_source':sid,'evidence':[sid],'history':[],'related_notes':[]}
        decisions[did]=obj;hist(obj,s,'value',None,value,'初出');link(s,obj)
        s['classification']='正式決定';s['effect']='企画責任者の明示決定を採用';continue
    m=re.match(r'企画責任者の決定変更 (D\d+): (.+)',q)
    if m:
        did,body=m.groups();obj=decisions[did];old=obj['value']
        if did=='D01':value=re.search(r'会場は(.+?)に変更',body).group(1)
        elif did=='D04':value=re.search(r'から(.+?)へ変更',body).group(1)
        elif did=='D03':
            start,end=re.search(r'開始時刻だけを(\d+)時へ変更し、終了は(\d+)時',body).groups();value=f'{start}:00〜{end}:00'
        elif did=='D09':
            base,extra,num=re.search(r'。(.+?)に(.+?)を加えた(\d+)カテゴリ',body).groups();value=f'{base}・{extra}の{num}カテゴリ'
        elif did=='D07':
            month,day=re.search(r'取り消して(\d+)月(\d+)日に変更',body).groups();value=f'{s["meeting_date"][:4]}-{int(month):02d}-{int(day):02d}'
        elif did=='D11':
            month,day=re.search(r'から(\d+)月(\d+)日へ変更',body).groups();value=f'{s["meeting_date"][:4]}-{int(month):02d}-{int(day):02d}'
        else:raise ValueError('未対応の正式決定変更:'+sid)
        obj['value']=value;obj['current_source']=sid;hist(obj,s,'value',old,value,'正式変更');link(s,obj)
        s['classification']='正式決定変更';s['effect']='指定された項目だけを正式変更し旧値を履歴化';continue
    m=re.match(r'担当者の完了報告 (A\d+): .+企画責任者が内容を確認して完了扱いにした。',q)
    if m:
        obj=actions[m.group(1)];old=obj['status'];obj['status']='完了';obj['status_source']=sid
        hist(obj,s,'status',old,'完了','完了');link(s,obj);s['classification']='完了';s['effect']='企画責任者確認済みの完了として未了作業から分離';continue
    m=re.match(r'企画責任者の担当変更 (A\d+): 担当を(.+?)へ正式に引き継ぐ。',q)
    if m:
        obj=actions[m.group(1)];old=obj['owner'];new=m.group(2);obj['owner']=new;obj['owner_source']=sid;obj['assignment_status']='正式変更済み'
        hist(obj,s,'owner',old,new,'正式変更');link(s,obj);s['classification']='正式担当変更';s['effect']='明示された正式引継ぎを適用。従前の担当は履歴に保持。'
        if old and '担当未定として扱っていた一覧' in q:
            obj['related_notes'].append({'statement_id':sid,'note':'「担当未定として扱っていた一覧」は初出メモの担当記載と不一致。ただし今回の正式変更先は明示されているため現行担当は確定可能。'})
        continue
    m=re.match(r'企画責任者の期限変更 (A\d+): 期限は(\d{4}-\d{2}-\d{2})に変更',q)
    if m:
        obj=actions[m.group(1)];old=obj['due'];new=m.group(2);obj['due']=new;obj['due_source']=sid;obj['deadline_status']='正式変更済み'
        hist(obj,s,'due',old,new,'正式変更');link(s,obj);s['classification']='正式期限変更';s['effect']='明示された新期限へ変更し旧期限を履歴化';continue
    m=re.match(r'企画責任者: (A\d+)は.+宿題を取消し',q)
    if m:
        obj=actions[m.group(1)];old=obj['status'];obj['status']='取消';obj['status_source']=sid
        hist(obj,s,'status',old,'取消','取消');link(s,obj);s['classification']='取消';s['effect']='今回実施しない決定として未了作業から分離';continue
    m=re.match(r'.+?の提案 (P\d+): (.+)',q)
    if m:
        pid,text=m.groups();state='保留' if '採用は保留' in text else '返答未記録' if '返答は記録されていない' in text else '提案'
        obj={'id':pid,'proposal':text,'status':state,'evidence':[sid],'history':[]};proposals[pid]=obj;hist(obj,s,'status',None,state,'初出');link(s,obj)
        s['classification']='提案（未採用）';s['effect']='正式決定には反映しない';continue
    m=re.match(r'.+?: (P\d+)の.+取り下げる',q)
    if m:
        obj=proposals[m.group(1)];old=obj['status'];obj['status']='撤回';hist(obj,s,'status',old,'撤回','撤回');link(s,obj)
        s['classification']='提案撤回';s['effect']='未採用のまま撤回。予算決定・作業取消とは区別。';continue

# Explicit title-based semantic correspondence for ID-less brought-in notes.
for sid,title in [('M08-027','商品説明札の印刷'),('M08-028','案内看板の作成'),('M08-029','参加者向け案内メールの下書き')]:
    s=sources[sid];obj=next(x for x in actions.values() if x['title']==title);link(s,obj)
    value=re.search(r'期限(\d{4}-\d{2}-\d{2})',s['quote']).group(1)
    note={'statement_id':sid,'reported_due':value,'formal_change':False,'same_date':value==obj['due']}
    obj['related_notes'].append(note)
    semantic_links.append({'statement_id':sid,'item_id':obj['id'],'basis':'作業名の一致・言い換え（作成/制作、メール/メール下書き）','raw_label':re.search(r'（(.+?)）',s['quote']).group(1),'canonical_label':title,'judgment':'AIによる対応付け。担当や期限の正式変更を意味しない。'})
    if value!=obj['due']:
        obj['deadline_status']='矛盾・要確認';obj['due_candidates']=[{'value':obj['due'],'source':obj['due_source'],'authority':'元の宿題記録'},{'value':value,'source':sid,'authority':'正式変更か不明の持参メモ'}]
        s['classification']='期限矛盾';s['effect']='正式変更と認定せず、両方の期限を保持し確認待ち'
        issue(obj['id'],'期限の食い違い',f'{title}の期限は{obj["due"]}か{value}か。持参メモが正式変更かを確認。',[obj['due_source'],sid],'単一の現行期限を確定できない。作業自体の取消ではない。',obj['owner'])
    else:
        s['classification']='同一期限の再記載';s['effect']='元の宿題と同日。文言の差だけで期限矛盾を新設しない。'

s=sources['M08-032'];obj=next(x for x in actions.values() if x['title']=='スタッフ配置表の作成');link(s,obj)
candidate=re.match(r'(.+?):',s['quote']).group(1);obj['assignment_status']='正式変更未確認'
obj['owner_candidates']=[{'value':obj['owner'],'source':obj['owner_source'],'authority':'元の宿題記録'},{'value':candidate,'source':s['statement_id'],'authority':'伝聞・責任者確認未記録'}]
s['classification']='担当変更の伝聞';s['effect']='元の担当を正式記録として保持し、候補と食い違いを併記'
semantic_links.append({'statement_id':s['statement_id'],'item_id':obj['id'],'basis':'スタッフ配置表の作成という作業名の一致','judgment':'伝聞を正式な担当変更にしない。'})
issue(obj['id'],'担当変更未確認',f'スタッフ配置表の正式担当は{obj["owner"]}か{candidate}か。企画責任者の変更確認があるか。',[obj['owner_source'],s['statement_id']],'人別作業表で両候補を明示。販売担当への確定引継ぎとしては扱えない。',obj['owner'])

s=sources['M08-030'];obj=actions[re.search(r'追記 (A\d+)',s['quote']).group(1)];link(s,obj)
s['classification']='担当に関する伝聞';s['effect']='元の受付担当と矛盾しない。保管の伝聞を新たな担当変更や完了にしない。'
obj['related_notes'].append({'statement_id':s['statement_id'],'note':s['effect']})

s=sources['M08-020'];obj=decisions[re.search(r'追記 (D\d+)',s['quote']).group(1)];link(s,obj)
s['classification']='旧版との食い違い';s['effect']='正式な会場変更は維持。配布済み旧版と現行版の混在を確認待ちとして残す。'
obj['related_notes'].append({'statement_id':s['statement_id'],'note':'配布済みメモの駅前交流室表記は正式変更を覆さない。周知・旧版の配布範囲が未確認。'})
issue(obj['id'],'配布済み旧版との不一致','現行の仮想文化ホールへの変更を関係者が確認できるか、駅前交流室の旧メモがどこまで渡ったか。',[obj['history'][0]['statement_id'],obj['current_source'],'M08-002',s['statement_id']],'現行決定は仮想文化ホール。欠席者へ渡す案内の版の取り違えを解消する必要がある。')

for obj in actions.values():
    active=obj['status'] not in ('完了','取消')
    obj['is_open']=active
    if active and obj['owner'] is None:
        issue(obj['id'],'担当未定',obj['title']+'の担当を確認。',[obj['owner_source']],'担当者別の確定割当ができない。')
    if active and obj['due'] is None:
        issue(obj['id'],'期限未定',obj['title']+'の期限を確認。',[obj['due_source']],'期限の前後を判定できない。',obj['owner'])
    if not active:label='対象外（'+obj['status']+'）'
    elif obj['deadline_status']=='矛盾・要確認':label='判定保留（期限矛盾）'
    elif obj['due'] is None:label='判定不能（期限未定）'
    else:
        due=dt.date.fromisoformat(obj['due']);label='期限超過' if due<AS_OF else '当日期限' if due==AS_OF else '基準日後'
    obj['due_assessment']=label

for obj in proposals.values():
    if obj['status']!='撤回':
        issue(obj['id'],'提案の採否未定','提案の採否を確認：'+obj['proposal'],obj['evidence'],'採用が確認されるまで現行決定に反映しない。')

s=sources['M08-031'];s['classification']='対象不明の聞き書き';s['effect']='対象・話者・月が特定できず、どの作業の期限にも割り当てない。'
issue(None,'発言対象不明','「それは22日でお願いします」の対象、話者、月、正式な期限指定かを確認。',['M08-031'],'既存宿題の期限を変更できない。新規宿題も作らない。')

# Non-ID discussion remains visible without inventing additional assigned tasks.
for s in statements:
    if s['classification']!='背景・協議':continue
    q=s['quote']
    if any(x in q for x in ['案','検討','選択には至らなかった','確定はしていない']):s['classification']='協議・案（正式決定なし）'
    elif any(x in q for x in ['まだ','確認中','課題','不明','分から','記載しなかった','足りない','判断でき','残って']):s['classification']='未解決の背景・懸念'
    else:s['classification']='背景・観察'
    if '原材料' in q or '全商品の説明が完成' in q:
        s['effect']='原材料情報の不足・返答待ちを保持。関連する宿題の完了を推定しない。'

alist=sorted(actions.values(),key=lambda x:x['id'])
dlist=sorted(decisions.values(),key=lambda x:x['id'])
plist=sorted(proposals.values(),key=lambda x:x['id'])
metrics={'meetings':len(files),'statements':len(statements),'actions':len(alist),'open_actions':sum(x['is_open'] for x in alist),
         'completed_actions':sum(x['status']=='完了' for x in alist),'cancelled_actions':sum(x['status']=='取消' for x in alist),
         'decisions':len(dlist),'decision_changes':sum(x['item_id'].startswith('D') for x in changes),'proposals':len(plist),
         'withdrawn_proposals':sum(x['status']=='撤回' for x in plist),'open_proposals':sum(x['status']!='撤回' for x in plist),
         'confirmation_items':len(issues),'overdue':sum(x['due_assessment']=='期限超過' for x in alist),
         'due_today':sum(x['due_assessment']=='当日期限' for x in alist),'future_due':sum(x['due_assessment']=='基準日後' for x in alist),
         'due_conflicts':sum(x['deadline_status']=='矛盾・要確認' for x in alist),'unknown_open_due':sum(x['is_open'] and x['due'] is None for x in alist),
         'unknown_open_owner':sum(x['is_open'] and x['owner'] is None for x in alist),'owner_conflicts':sum(x['assignment_status']=='正式変更未確認' for x in alist)}

checks=[]
def check(name,ok,detail):checks.append({'name':name,'passed':bool(ok),'detail':detail})
check('8回の対象会議を原入力から処理',len(files)==8 and files[-1]['meeting_date']==str(CUTOFF),[x['path'] for x in files])
manifest=json.loads((W/'inputs/manifest.json').read_text())
for metric,field in [('statements','statement_count'),('actions','action_count'),('decisions','decision_topics')]:
    check('原入力manifestとの実数照合:'+metric,metrics[metric]==manifest[field],{'actual':metrics[metric],'manifest':manifest[field],'note':'実数は原メモから数えた。manifestを結果の代用品にしていない。'})
for s in statements:
    check('原行照合:'+s['statement_id'],(W/s['path']).read_text().splitlines()[s['line']-1]==s['original_line'],s['path']+':'+str(s['line']))
for obj in alist+dlist+plist:
    check('出典参照の実在:'+obj['id'],all(ref in sources for ref in obj['evidence']),obj['evidence'])
for obj in alist:
    check('担当・期限の初出と正式変更の根拠:'+obj['id'],obj['owner_source'] in obj['evidence'] and obj['due_source'] in obj['evidence'],{'owner_source':obj['owner_source'],'due_source':obj['due_source']})
    if obj['is_open'] and obj['due'] and obj['deadline_status']!='矛盾・要確認':
        check('基準日との厳密比較:'+obj['id'],(obj['due_assessment']=='期限超過')==(dt.date.fromisoformat(obj['due'])<AS_OF),{'as_of':str(AS_OF),'due':obj['due'],'assessment':obj['due_assessment']})
for q in issues:check('確認事項の根拠と確認先:'+q['id'],bool(q['evidence']) and all(x in sources for x in q['evidence']) and q['confirm_with']=='企画責任者',q['evidence'])
check('完了・取消を現行未了から分離',not any(x['status'] in ('完了','取消') for x in alist if x['is_open']),[x['id'] for x in alist if not x['is_open']])
check('宿題総数の状態別再集計',metrics['actions']==metrics['open_actions']+metrics['completed_actions']+metrics['cancelled_actions'],metrics)
check('未了の期限判定数を再集計',metrics['open_actions']==metrics['overdue']+metrics['due_today']+metrics['future_due']+metrics['due_conflicts']+metrics['unknown_open_due'],metrics)
check('会場は正式変更を保持',decisions['D01']['current_source']=='M05-020' and 'M08-020' in decisions['D01']['evidence'],decisions['D01']['value'])
check('同日期限の言い換えを矛盾にしない',actions['A11']['deadline_status']!='矛盾・要確認' and actions['A11']['related_notes'][-1]['same_date'],actions['A11']['related_notes'])
check('同じ担当の伝聞を新たな変更にしない',actions['A24']['owner_source']=='M04-027' and actions['A24']['owner']=='受付担当',actions['A24']['related_notes'])
check('期限矛盾は両候補を保持',all(len(x.get('due_candidates',[]))==2 for x in alist if x['deadline_status']=='矛盾・要確認'),[x['id'] for x in alist if x['deadline_status']=='矛盾・要確認'])
check('担当伝聞は確定扱いしない',actions['A09']['owner_source']=='M02-013' and actions['A09']['assignment_status']=='正式変更未確認',actions['A09']['owner_candidates'])
check('曖昧な22日は割当しない',not sources['M08-031']['linked_items'] and all(x['due_source']!='M08-031' for x in alist),'発言対象不明の確認事項に保持')
check('提案は決定とは別集合',not ({x['id'] for x in plist}&{x['id'] for x in dlist}),'提案・撤回を独立管理')
check('入力は実行中も不変',all(sha(W/p)==h for p,h in before['input_sha256'].items()),before['input_sha256'])
check('モデル実効値をネイティブ記録で確認',(turn['model'],turn['effort'])==('gpt-6-astra','xhigh'),{'model':turn['model'],'effort':turn['effort'],'source':'session-evidence.json'})

result={'schema_version':'minutes-v004-run-v1','run_id':RUN,'project_id':PROJECT,'meeting_cutoff':str(CUTOFF),'as_of':str(AS_OF),
        'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),'fictional':True,'human_acceptance':False,'normal_confirmed_count':0,
        'status':'自己検査済み・検収待ち','method':'全8原メモを実行時に読込。明示された正式変更のみ時系列で適用。IDのない追記は対応付け根拠を別記。旧script・旧run・旧期待値は未使用。',
        'deadline_rule':'未了で確定した期限 < 2026-10-15 の場合のみ期限超過。等しい日は当日期限。矛盾・未定は判定保留/不能。完了・取消は対象外。',
        'source_files':files,'metrics':metrics,'actions':alist,'decisions':dlist,'proposals':plist,'confirmations':issues,'changes':changes,'semantic_links':semantic_links,
        'statements':statements,'limitations':['原資料に未記録の進捗や正式変更は分からない。基準日は期限比較用であり10月15日の実地進捗を確認した記録ではない。','担当・期限の正式未確認部分は両候補またはnullを保持。','背景の協議を新たな正式宿題・担当割当へ自動変換しない。','人の検収・独立検算・ブラウザ表示確認は本処理の対象外。']}
writej(O/(PREFIX+'.json'),result)
writej(O/'source-index.json',{'source_files':files,'statements':statements})
writej(O/'semantic-links.json',semantic_links)
csvout('actions.csv',alist,['id','title','owner','assignment_status','due','deadline_status','status','is_open','due_assessment','owner_candidates','due_candidates','owner_source','due_source','status_source','evidence'])
csvout('decisions.csv',dlist,['id','topic','value','status','current_source','evidence'])
csvout('proposals.csv',plist,['id','proposal','status','evidence'])
csvout('confirmations.csv',issues,['id','item_id','kind','question','confirm_with','requester','requester_note','impact','status','evidence'])
csvout('changes.csv',changes,['item_id','statement_id','meeting_date','field','before','after','event'])
csvout('statements.csv',statements,['statement_id','meeting','meeting_date','path','line','classification','linked_items','effect','quote'])

def refs(ids):return ' / '.join('['+x+'](source-ledger.md#'+x.lower()+')' for x in ids)
def mdtable(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join('---' for _ in headers)+' |']+['| '+' | '.join(str(v).replace('|','\\|').replace('\n',' ') for v in row)+' |' for row in rows])
md=['# こもれび体験販売会 — 人別の引継ぎ資料','',f'案件：{PROJECT} / 第8回（2026-10-12）まで / 期限確認基準日：2026-10-15 / 作成日：2026-11-05','',
    '**架空試験・自己検査済み・人の検収待ち。欠席者へ渡す前に取りまとめ事務本人が確認してください。**','',
    f'未了作業は{metrics["open_actions"]}件です。完了{metrics["completed_actions"]}件・取消{metrics["cancelled_actions"]}件は別に残しました。期限超過{metrics["overdue"]}件、当日期限{metrics["due_today"]}件、基準日後{metrics["future_due"]}件、期限矛盾{metrics["due_conflicts"]}件、期限未定{metrics["unknown_open_due"]}件です。','',
    'この資料でAIが行ったのは、原メモの決定・作業・変更・確認待ちの整理です。予定表登録や通知、責任者への照会、欠席者への受渡しは行っていません。','',
    '## 人ごとの今やること','', '担当変更が未確認のA09は元の担当欄に置き、販売担当という伝聞も併記します。担当未定は割当を補いません。','']
for owner in sorted({x['owner'] or '担当未定' for x in alist if x['is_open']}):
    md.extend(['### '+owner,''])
    rows=[]
    for x in alist:
        if not x['is_open'] or (x['owner'] or '担当未定')!=owner:continue
        warning='販売担当へ変更という伝聞あり・責任者確認待ち' if x['assignment_status']=='正式変更未確認' else x['assignment_status']
        due=' / '.join(y['value'] for y in x['due_candidates'])+'（食い違い）' if 'due_candidates' in x else (x['due'] or '未定')
        rows.append([x['id'],x['title'],warning,due,x['due_assessment'],refs(x['evidence'])])
    md.extend([mdtable(['ID','作業','担当の状態','期限','基準日での判定','根拠'],rows),''])
md.extend(['## 今決まっていること','',mdtable(['ID','項目','現行の決定','最後の正式根拠'],[[x['id'],x['topic'],x['value'],refs([x['current_source']])] for x in dlist]),'',
           '会場は正式変更により仮想文化ホールです。駅前交流室と書かれた配布済み旧版との食い違いは、現行決定を取り消さず、周知と版の確認事項に残しています。','',
           '## 責任者へ確認すること','',mdtable(['ID','対象','確認内容','確認先','進められない部分','根拠'],[[x['id'],x['item_id'] or '対象不明',x['question'],x['confirm_with'],x['impact'],refs(x['evidence'])] for x in issues]),'',
           '## 提案・保留・撤回','',mdtable(['ID','提案内容','状態','根拠'],[[x['id'],x['proposal'],x['status'],refs(x['evidence'])] for x in plist]),'',
           '## 完了・取消の記録','',mdtable(['ID','作業','状態','担当','状態の根拠'],[[x['id'],x['title'],x['status'],x['owner'] or '未定',refs([x['status_source']])] for x in alist if not x['is_open']]),'',
           '## 変更の経緯','',mdtable(['会議日','対象','項目','変更前','変更後','区分','根拠'],[[x['meeting_date'],x['item_id'],x['field'],json.dumps(x['before'],ensure_ascii=False),json.dumps(x['after'],ensure_ascii=False),x['event'],refs([x['statement_id']])] for x in changes]),'',
           '## 会議ごとの原発言と判断','', '[全140発言の原文・行・分類を読む](source-ledger.md)。背景の提案や懸念もここに残し、正式宿題の件数とは分けています。','',
           '## 検査と限界','', '業務の自己検査は `self-check.json`、原文と全判断は `source-index.json`、人別作業は `actions.csv` でも追跡できます。独立検算や人の検収を実施済みとは扱っていません。','']+['- '+x for x in result['limitations']])
(O/(PREFIX+'.md')).write_text('\n'.join(md)+'\n')
ledger=['# 全会議の原文と判断','', '発言IDとファイル行は原入力から取得。分類・対応付け・採否は今回のAI整理です。','']
for f in files:
    ledger+=['## 第'+str(f['meeting'])+'回 / '+f['meeting_date'],'']
    for sid in f['statements']:
        s=sources[sid]
        ledger += ['<a id="'+sid.lower()+'"></a>','### '+sid,'',f'原本：[{s["path"]}:{s["line"]}](../../{s["path"]}) / 分類：{s["classification"]} / 対象：'+(', '.join(s['linked_items']) or '背景・対象未特定'),'', '> '+s['quote'],'','判断：'+s['effect'],'']
(O/'source-ledger.md').write_text('\n'.join(ledger)+'\n')
selfcheck={'run_id':RUN,'kind':'処理担当の自己検査（独立検算ではない）','checks':checks,'total':len(checks),'passed':sum(x['passed'] for x in checks),'failed':sum(not x['passed'] for x in checks),'all_passed':all(x['passed'] for x in checks),'human_acceptance':False,'normal_confirmed_count':0,'business_metrics':metrics,'browser_review':'未実施（画面方針待ち）','boundary_note':'当日期限は超過にしない比較式を採用。今回の原入力には10月15日期限の未了宿題がないため、実データの当日期限件数は0。人工fixtureを業務検証に混ぜていない。'}
writej(O/'self-check.json',selfcheck)
writej(R/'business-execution.json',{'script':str(pathlib.Path(__file__).relative_to(W)),'script_sha256':sha(pathlib.Path(__file__)),'script_version':'v1','old_script_used':False,'old_output_used':False,'change_reason':'今回生成定義に従い原入力から新規処理。旧版を読込・変更・流用していない。','input_sha256':before['input_sha256'],'source_read_at_execution':True,'parameters':{'project_id':PROJECT,'meeting_cutoff':str(CUTOFF),'as_of':str(AS_OF)},'result':str((O/(PREFIX+'.json')).relative_to(W)),'metrics':metrics,'self_check_total':len(checks),'self_check_passed':selfcheck['passed'],'self_check_failed':selfcheck['failed'],'human_acceptance':False,'normal_confirmed_count':0})
print(json.dumps({'run_id':RUN,'output':str(O),'metrics':metrics,'self_check':{'total':len(checks),'passed':selfcheck['passed'],'failed':selfcheck['failed']}},ensure_ascii=False,indent=2))
assert selfcheck['all_passed']
