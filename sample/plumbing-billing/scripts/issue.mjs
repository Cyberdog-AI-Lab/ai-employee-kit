import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import process from 'node:process';

// Prefer the operator's installed dependency, then the standard Codex bundle.
const require = createRequire(import.meta.url);
const depRoots = [process.cwd(),path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node')];
const lib = require.resolve('@oai/artifact-tool',{paths:depRoots});
const {FileBlob,SpreadsheetFile,Workbook} = await import(pathToFileURL(lib));
const body = [];
for await (const part of process.stdin) body.push(part);
const data = JSON.parse(Buffer.concat(body).toString());
function requireThat(value,message){if (!value) throw new Error(message);}
const {site,month,run} = data;
requireThat(site && /^\d{4}-(0[1-9]|1[0-2])$/.test(month) && /^[a-zA-Z0-9-]+$/.test(run),'対象・月・新規実行名を確認');
const sourceNames = (await fs.readdir('inputs',{withFileTypes:true})).map(entry=>{
  requireThat(entry.isFile(),'通常の原票ファイルが必要');return 'inputs/'+entry.name;
}).sort();
const roles = ['daily','order','estimate','issued','draft'];
requireThat(roles.every(k=>sourceNames.includes(data.docs[k]?.path) && data.docs[k]?.scope?.trim()),'5種類の資料・照合範囲を確認');
requireThat(new Set(roles.map(k=>data.docs[k].path)).size===5 && sourceNames.length===5,'原票の追加・欠落は全件性を事務員に確認');
requireThat(data.completeHistory===true,'既発行控えの全件性を確認してから実行');
const columns=['作業日','部屋','工事項目','数量','単位','税別単価','税別金額','注文番号'];
const draftBook=await SpreadsheetFile.importXlsx(await FileBlob.load(data.docs.draft.path));
const draftRows=[];
for (const sheet of draftBook.worksheets.items){
  const used=sheet.getUsedRange();const values=used.values;
  const head=values.findIndex(row=>columns.every((col,i)=>col===row[i]));
  requireThat(head>=0,'請求書の列構成を確認　'+sheet.name);
  for (const [i,row] of values.entries()){
    if(i<=head || (!row[1]&&!row[2]&&!row[3]&&!row[7]))continue;
    const [date,room,item,qty,unit,price,,order]=row;
    requireThat(date && room && item && Number.isFinite(qty) && qty>0 && unit && Number.isFinite(price) && order,'下書きの未完行を確認　'+sheet.name+' '+(i+1));
    draftRows.push({room:String(room),item,qty,unit,price,order,date:String(date),ref:sheet.name+'!A'+(i+1)+':H'+(i+1)});
  }
}
const sets={...data.readings,draft:draftRows};
for(const role of roles){
  requireThat(Array.isArray(sets[role]),'明細配列が必要　'+role);
  const distinct=new Map();
  for(const row of sets[role]){
    requireThat(typeof row.room==='string' && row.room && row.item && row.ref && row.unit && Number.isFinite(row.qty) && row.qty>0,'読取行に不足　'+role);
    if (role==='order') requireThat(row.order && Number.isSafeInteger(row.price) && row.price>=0,'税別合意を確認');
    if(role==='daily')requireThat(/^\d{4}\/\d{2}\/\d{2}$/.test(row.date) && typeof row.done==='boolean','日報の日付・完了欄を確認');
    if(distinct.has(row.ref))requireThat(JSON.stringify(row)===JSON.stringify(distinct.get(row.ref)),'同じ原票箇所の読み取りが不一致');
    distinct.set(row.ref,row);
  }
  sets[role]=[...distinct.values()];
}
const key=row=>JSON.stringify([row.room,row.item]);
const keys=new Set(roles.flatMap(k=>sets[k].map(key)));
const results=[];
for (const id of keys){
 const [room,item]=JSON.parse(id);
 const matches=Object.fromEntries(roles.map(r=>[r,sets[r].filter(row=>key(row)===id)]));
 const {daily,order,estimate,issued,draft}=matches;
 const row=daily[0] || order[0] || issued[0] || draft[0] || estimate[0];
 const every=Object.values(matches).flat();
 const different=every.some(x=>x.qty!==row.qty || x.unit!==row.unit);
 const orders=new Set([...order,...issued,...draft].map(r=>r.order).filter(Boolean));
 const prices=new Set([...order,...issued,...draft].map(r=>r.price).filter(v=>v!=null));
 let state,reason;
 if (different || orders.size>1 || prices.size>1 || Object.values(matches).some(m=>m.length>1) || (issued.length && draft.length) || (daily.length && draft.length && daily[0].date!==draft[0].date)){
   state='事務確認';reason='数量・注文・金額・日付の相違、又は同じ部屋・工事に複数の行。部分請求・重複の有無を確認。';
 }else if(issued.length){state='発行済み';reason='発行控えに同じ部屋と工事の計上あり。';}
 else if(draft.length){state='下書き入力済み';reason='編集中の請求Excelに同じ部屋と工事の計上あり。';}
 else if(estimate.length && order.length){state='事務確認';reason='当初見積と追加注文の範囲が重なる。';}
 else if(estimate.length){state='当初工事内';reason='当初見積の工事範囲に含まれる。';}
 else if(!daily.length || !daily[0].done || daily[0].date.slice(0,7).replace('/','-')!==month){state='事務確認';reason='対象月の完了を示す日報を確認できない。';}
 else if(!order.length){state='職長確認';reason='完了記載はあるが、別途の注文行・合意単価が見当たらない。';}
 else{state='転記候補';reason='対象月に完了し、別途の注文行と一致。見積・発行控え・下書きを照合した。';}
 const refs=roles.map(r=>{const label=path.basename(data.docs[r].path);return label+'　'+(matches[r].map(x=>x.ref).join('、') || data.docs[r].scope+' に該当行なし');});
 results.push({room,item,qty:row.qty,unit:row.unit,state,reason,date:daily[0]?.date??null,order:order[0]?.order??null,price:state==='転記候補'?order[0].price:null,amount:state==='転記候補'?row.qty*order[0].price:null,refs});
}
const candidates=results.filter(r=>r.state==='転記候補');
const total=candidates.reduce((sum,r)=>sum+r.amount,0);
const held=results.filter(r=>r.state==='職長確認');
const memo=['職長へ　'+site+'｜'+month+' 工事範囲の確認',''];
for(const r of held){
 const sibling=sets.order.filter(x=>x.room===r.room);
 memo.push(r.date+'　'+r.room+'号室　'+r.item+' '+r.qty+r.unit,r.refs[0],r.refs[1],
  sibling.length===1?sibling[0].item+'の工事代に含みますか。':'この作業はどの工事代に含まれますか。',
  '別料金の場合、発注者が金額に合意した書類番号と行を教えてください。','');
}
if(!held.length)memo.push('職長への照会事項はありません。');
else memo.push('事務員控え　返答と根拠を確認するまで転記・小計の対象外。');
const book=Workbook.create();
function table(name,title,headers,rows,widths){
 const sheet=book.worksheets.add(name);
 sheet.showGridLines=false;
 const block=(row,col,height,width)=>sheet.getRangeByIndexes(row,col,height,width);
 block(0,0,1,headers.length).merge();sheet.getCell(0,0).values=[[title]];
 const titleFmt=block(0,0,1,headers.length).format;titleFmt.fill='#23525a';titleFmt.rowHeight=34;titleFmt.font.color='#ffffff';titleFmt.font.size=16;
 block(2,0,1,headers.length).values=[headers];
 if(rows.length)block(3,0,rows.length,headers.length).values=rows;
 const hdr=block(2,0,1,headers.length).format;hdr.fill='#d6e5e2';hdr.font.bold=true;hdr.rowHeight=24;
 widths.forEach((w,i)=>block(0,i,Math.max(4,rows.length+3),1).format.columnWidth=w);
 sheet.freezePanes.freezeRows(3);return sheet;
}
const s=table('転記明細',site+'　'+month+'　請求転記候補',columns,candidates.map(r=>[r.date,r.room,r.item,r.qty,r.unit,r.price,null,r.order]),[15,10,26,9,9,14,14,16]);
for(let i=0;i<candidates.length;i++){const n=i+4;s.getRange('G'+n).formulas=[['=D'+n+'*F'+n]];}
const sumRow=candidates.length+5;
s.getRange('F'+sumRow).values=[['今回税別小計']];s.getRange('G'+sumRow).formulas=[[candidates.length?'=SUM(G4:G'+(sumRow-2)+')':'=0']];
s.getRange('F4:G'+sumRow).setNumberFormat('#,##0');s.getRange('F'+sumRow+':G'+sumRow).format.fill='#d6e5e2';
const audit=table('照合控え',site+'　部屋別の照合控え',['部屋','工事項目','数量','単位','判定','理由','原票・照合位置'],results.map(r=>[r.room,r.item,r.qty,r.unit,r.state,r.reason,r.refs.join('\n')]),[10,24,8,8,18,44,68]);
if(results.length){const f=audit.getRange('A4:G'+(3+results.length)).format;f.wrapText=true;f.verticalAlignment='center';f.rowHeight=109;}
book.recalculate();
requireThat(s.getRange('G'+sumRow).values[0][0]===total,'小計の検算に失敗');
const digests=async names=>Object.fromEntries(await Promise.all(names.map(async n=>[n,createHash('sha256').update(await fs.readFile(n)).digest('hex')])));
const report={run_id:run,human_acceptance:false,parameters:{site,month,run},input_sha256:await digests(sourceNames),definition_sha256:await digests(['AGENTS.md','CLAUDE.md','.claude/skills/work-001/SKILL.md','.claude/skills/work-001/references/issue.md','scripts/issue.mjs']),docs:data.docs,readings:sets,results,total};
const workbook=await SpreadsheetFile.exportXlsx(book);
await fs.mkdir('outputs',{recursive:true});
const dir=path.join('outputs',run);
const stage=await fs.mkdtemp(path.join('outputs','.preparing-'));
try {
  const destination=path.join(stage,'transfer.xlsx');
  await workbook.save(destination);
  await fs.rm(destination+'.inspect.ndjson',{force:true});
  await fs.writeFile(path.join(stage,'foreman.txt'),memo.join('\n')+'\n');
  await fs.writeFile(path.join(stage,'report.json'),JSON.stringify(report,null,2)+'\n');
  await fs.mkdir(dir); // Reserve an unused name before publishing the completed set.
  await fs.rename(stage,dir);
} finally {
  await fs.rm(stage,{recursive:true,force:true});
}
console.log(JSON.stringify({run,candidates:candidates.length,total,held:held.length}));
