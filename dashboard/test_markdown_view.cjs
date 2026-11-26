'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const MarkdownView=require('./markdown-view.js'),Parser=require('./vendor/markdown-it.min.js');
// Minimal DOM implementing only the APIs the renderer is allowed to use.
class Element {
  constructor(tag){this.tag=tag;this.children=[];this.attrs={};this.value='';}
  append(...children){this.children.push(...children);}
  set textContent(text){this.value=text;this.children=[];}
  get textContent(){return this.value+this.children.map(c=>c.textContent).join('');}
  setAttribute(k,v){this.attrs[k]=v;}
}
const document={createElement:tag=>new Element(tag),createDocumentFragment:()=>new Element('#fragment'),createTextNode:text=>{const n=new Element('#text');n.textContent=text;return n;}};
const files=[{path:'AGENTS.md',group:'definition'},{path:'interview.md',group:'interview'},{path:'.claude/skills/work-001/SKILL.md',group:'definition'},{path:'.claude/skills/work-001/references/rules.md',group:'definition'},{path:'inputs/memo.md',group:'inputs'}];
const context={employee:'sales',path:'AGENTS.md',files,connections:[{from:'.agents/skills/work-001',to:'../../.claude/skills/work-001'}]};
const render=text=>MarkdownView.render(text,context,document,Parser);
function all(node){return [node,...node.children.flatMap(all)];}
const tags=node=>all(node).map(x=>x.tag);
test('legacy fictional interviews fold audit details and retain their complete source and conversation',()=>{
 const fs=require('node:fs'),path=require('node:path');
 for(const employee of ['sales','minutes','reconciliation']){
  const file=process.env.EMPLOYEE_LEGACY_SAMPLE_ROOT ? path.join(process.env.EMPLOYEE_LEGACY_SAMPLE_ROOT,employee,'interview.md') : null;
  const before=file ? fs.readFileSync(file) : Buffer.from(`# 試験用の仕事を聞き取る模擬対話\n\n実際の利用者の発言ではありません。proposed（模擬条件）\n\n[出所](records/dialogue.json)・[42項目](records/answers.json)・[定義](records/definition.md)\n\n## 質問\n\n**AI（${employee}-Q01）：** 何を頼みますか？\n\n**担当者役（${employee}-A01）：** 確認するものを見せてください。\n`);
  const source=before.toString('utf8'),audit=source.split('\n\n').slice(1,3).join('\n\n');
  const c={...context,employee,path:'interview.md',files:[...files,...['dialogue.json','answers.json','definition.md'].map(name=>({path:'records/'+name,group:'reference'}))]};
  const root=MarkdownView.render(source,c,document,Parser),details=root.children.find(x=>x.tag==='details');
  assert.ok(details,employee);assert.equal(details.attrs.open,undefined);assert.notEqual(details.open,true);
  assert.equal(details.children[0].textContent,'この会話について・確認記録');
  assert.equal(details.children.slice(1).map(x=>x.textContent).join(''),render(audit).textContent);
  assert.equal(all(details).filter(x=>x.tag==='a').length,3);
  assert.equal(root.children[0].tag,'h1');
  assert.equal(root.children[1].textContent,'架空の担当者とAIによる例です。実際の人の承認ではありません。');
  assert.equal(root.children[3].tag,'h2');
  const visible=root.children.filter(x=>x!==details).map(x=>x.textContent).join('');
  assert.ok(!visible.includes('proposed'));assert.ok(!visible.includes('42項目'));
  assert.ok(visible.includes('AI：'));assert.ok(visible.includes('担当者役（架空）：'));
  assert.ok(all(root).some(x=>x.attrs['data-md-anchor']===employee+'-A01'));
  assert.ok(!all(details).some(x=>x.attrs['data-md-anchor']===employee+'-A01'));
  if(file)assert.deepEqual(fs.readFileSync(file),before);
  assert.ok(!tags(MarkdownView.render(source,{...c,path:'AGENTS.md'},document,Parser)).includes('details'));
 }
});
test('ordinary interview introductions remain expanded',()=>{
 const root=MarkdownView.render('# 仕事を聞き取る模擬対話\n\n大事な業務条件です。\n\n## 質問\n\n何を頼みますか？',{...context,path:'interview.md'},document,Parser);
 assert.ok(!tags(root).includes('details'));assert.ok(root.textContent.includes('大事な業務条件です。'));
});
test('fictional speaker labels hide audit IDs while keeping original utterance anchors',()=>{
 const source='**AI（sales-Q07b）：** 表の金額の集計にします。\n\n**担当者役（sales-A07b）：** 税の扱いは経理に確認します。';
 const root=MarkdownView.render(source,{...context,path:'interview.md'},document,Parser);
 assert.ok(root.textContent.includes('AI：'));assert.ok(root.textContent.includes('担当者役（架空）：'));
 assert.ok(!root.textContent.includes('sales-Q07b'));assert.ok(!root.textContent.includes('sales-A07b'));
 assert.ok(all(root).some(x=>x.attrs['data-md-anchor']==='sales-Q07b'));
 assert.ok(all(root).some(x=>x.attrs['data-md-anchor']==='sales-A07b'));
 assert.ok(source.includes('sales-Q07b'));
 assert.ok(render(source).textContent.includes('sales-Q07b'));
 const other=MarkdownView.render('**AI（minutes-Q01）：** 原文を保持。',{...context,path:'interview.md'},document,Parser);
 assert.ok(other.textContent.includes('minutes-Q01'));
});
test('headings, nested lists, table, quote, inline/fenced code, emphasis, strike',()=>{
 const root=render('# Title\n\n- one\n  - two\n\n1. first\n\n| a | b |\n| --- | ---: |\n| **bold** | `code` |\n\n> quote *em* ~~old~~\n\n```js\n<script>raw</script>\n```');
 for(const tag of ['h1','ul','ol','li','table','th','td','strong','em','s','blockquote','pre','code'])assert.ok(tags(root).includes(tag),tag);
 assert.equal(all(root).filter(x=>x.tag==='ul').length,2);
 assert.ok(root.textContent.includes('<script>raw</script>'));
});
test('raw HTML never creates executable or styled elements',()=>{
 const root=render('<script>alert(1)</script>\n\n<img src=x onerror=alert(1)>\n\n<iframe src="https://evil"></iframe>\n\n<span style="color:red" onclick="bad()">raw</span>');
 for(const tag of ['script','img','iframe','style'])assert.ok(!tags(root).includes(tag));
 assert.ok(root.textContent.includes('<script>'));
 assert.ok(all(root).every(x=>Object.keys(x.attrs).every(k=>!/^on|style/.test(k))));
});
test('images never load remote, data, or local sources',()=>{
 const root=render('![remote](https://evil/x.png) ![local](inputs/a.png) ![data](data:image/png;base64,AA==)');
 assert.ok(!tags(root).includes('img'));assert.ok(all(root).every(x=>!x.attrs.src));
});
test('dangerous protocols, controls, encoded traversal and unlisted paths blocked',()=>{
 for(const href of ['javascript:alert(1)','JaVaScRiPt:alert(1)','data:text/html,a','vbscript:x','file:///tmp/a','//evil/x','https://a/\nfoo','https://a\\b','%6aavascript%3aalert(1)','%2f%2fevil/x','%2e%2e/AGENTS.md','../minutes/AGENTS.md','private.md','inputs/a%00.md','?file=private'])assert.equal(MarkdownView.resolveLink(href,context),null,href);
});
test('entity-encoded unsafe links do not become anchors',()=>{
 const root=render('[bad](javascript&#58;alert%281%29) [bad2](data:text/html,evil)');
 assert.ok(all(root).every(x=>x.tag!=='a'));
});
test('relative links resolve from the actual Skill directory',()=>{
 const c={...context,path:'.claude/skills/work-001/SKILL.md'};
 assert.equal(MarkdownView.resolveLink('../../../AGENTS.md#emp-001',c).file.path,'AGENTS.md');
 assert.equal(MarkdownView.resolveLink('references/rules.md',c).file.path,'.claude/skills/work-001/references/rules.md');
 assert.equal(MarkdownView.resolveLink('../../../../AGENTS.md',c),null);
});
test('Codex Skill alias maps only to catalogued canonical files',()=>{
 assert.equal(MarkdownView.resolveLink('.agents/skills/work-001/SKILL.md',context).file.path,'.claude/skills/work-001/SKILL.md');
 assert.equal(MarkdownView.resolveLink('.agents/skills/work-001/private.md',context),null);
});
test('directory links route to the group of actual files',()=>{
 assert.deepEqual(MarkdownView.resolveLink('inputs/',context),{kind:'directory',group:'inputs'});
 assert.equal(MarkdownView.resolveLink('unknown/',context),null);
});
test('explicit anchors and heading anchors cannot collide with app IDs',()=>{
 const root=render('<a id="main"></a>\n\n# 日本語の見出し\n\n<a id="main" onclick="bad()"></a>');
 assert.ok(all(root).some(x=>x.attrs['data-md-anchor']==='main'));
 assert.ok(all(root).some(x=>x.attrs['data-md-anchor']==='日本語の見出し'));
 assert.ok(all(root).every(x=>!x.attrs.id));
 assert.equal(all(root).filter(x=>x.attrs['data-md-anchor']==='main').length,1);
});
test('internal link uses viewer route, preserving fragment',()=>{
 const root=render('[go](interview.md#質問)');const a=all(root).find(x=>x.tag==='a');
 assert.equal(a.attrs.href,'#sales/interview?file=interview.md&anchor=%E8%B3%AA%E5%95%8F');
});
test('external links require HTTP(S) and isolate the opened tab',()=>{
 const root=render('[site](https://example.com/a)');const a=all(root).find(x=>x.tag==='a');
 assert.equal(a.attrs.href,'https://example.com/a');assert.equal(a.attrs.target,'_blank');assert.equal(a.attrs.rel,'noopener noreferrer');
 assert.equal(MarkdownView.resolveLink('https://user:pass@example.com',context),null);
});
test('YAML frontmatter remains visible as plain data',()=>{
 const root=render('---\nname: work\ndescription: <script>evil</script>\n---\n\n# Skill');
 assert.ok(tags(root).includes('details'));assert.ok(tags(root).includes('h1'));assert.ok(root.textContent.includes('description: <script>evil</script>'));assert.ok(!tags(root).includes('script'));
});
test('reference links, escaped pipes and raw inline HTML retain readable content',()=>{
 const root=render('[manual][ref]\n\n[ref]: interview.md\n\n| name | note |\n| --- | --- |\n| a\\|b | `<x>` |\n\nHello <b>bold</b>.');
 assert.ok(all(root).some(x=>x.tag==='a'&&x.attrs.href.includes('interview')));assert.ok(root.textContent.includes('a|b'));assert.ok(root.textContent.includes('<b>'));
});

test('sequential conversation shows every original byte as text, in order, without audit metadata',()=>{
 const questions=[{question:'いつもの仕事を教えてください。\nまず一つで大丈夫です。',answer:'会議の引継ぎです。\n<script>test</script>を含む記録もあります。',question_id:'case02:question:001',answer_id:'case02:answer:001'}, {question:'どこが分かりにくいですか？',answer:'未決のものを知りたいです。',question_id:'case02:question:002',answer_id:'case02:answer:002'}];
 const before=JSON.stringify(questions),root=MarkdownView.renderConversation(questions,document,'販売会の事務担当');
 const bodies=all(root).filter(x=>x.className==='conversation-utterance');
 assert.deepEqual(bodies.map(x=>x.textContent),questions.flatMap(q=>[q.question,q.answer]));
 assert.equal(JSON.stringify(questions),before);
 assert.ok(!tags(root).includes('script'));assert.ok(!root.textContent.includes('case02:answer'));
 assert.ok(all(root).some(x=>x.attrs['data-md-anchor']==='case02:answer:002'));
 assert.ok(root.textContent.includes('模擬インタビュー'));
 assert.deepEqual(all(root).filter(x=>x.tag==='h2').map(x=>x.textContent),['1 · 聞き手','1 · 販売会の事務担当','2 · 聞き手','2 · 販売会の事務担当']);
});
