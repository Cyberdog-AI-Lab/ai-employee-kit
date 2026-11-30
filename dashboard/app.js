'use strict';

const $ = id => document.getElementById(id);
const guides = {
  'plumbing-billing': {
    name: '水道設備の請求準備', purpose: '桜館の月末締め。東町設備の事務員が部屋ごとの工事を見直し、未請求の追加工事を今月の請求下書きに移します。',
    role: '事務員・職長', task: '完了した作業を注文・見積・既発行控え・下書きと突き合わせ、転記できる行を揃える。', decision: '事務員が転記を決め、現場の範囲は職長に確認。代表が金額と発行を決裁する。',
    materials: '11月24日の日報写真、追加注文書2号、当初見積、既発行の請求控え、作業中の請求Excel。',
    steps: ['日報で各部屋の作業と完了を確認する。','見積と注文書で別料金の範囲を読み、発行控え・今月の下書きの両方を照合する。','転記候補だけを別のExcelにまとめ、工事代に含むか判断できない分を職長に聞く。'],
    result: '桜館 11月の請求転記用明細', outcome: '201号室の混合栓交換1台・税別18,000円を転記候補とし、止水栓2個は職長の回答を待ちます。'
  },
  'metal-quotes': {
    name: '町工場の見積受付', purpose: '凪野機械から届いた取付金具の再見積依頼を、汐路板金の受付が社長へ引き継ぎます。',
    role: '汐路板金の受付', task: '製作に使った図面を特定し、前回と今回の条件・根拠・確認先を並べる。', decision: '受付が先方に仕上げを確認し、社長が加工可否と見積価格を決める。',
    materials: '依頼メールと添付図面、前回の見積Excel、製作に使った図面の控え、受注時の製作指示控え。',
    steps: ['メールの添付名と、受注控えに記録された図番・版・控え番号を照合する。', '数量は見積とメール、仕様は前回の製作図と今回の図面から読み、欄・セルを根拠に残す。', '比較できた差と未確認の条件を社長に渡し、取引先への質問を下書きする。'],
    result: '取付金具 K-17 の見積条件比較表', outcome: '前回20個から今回は50個。B版では板厚が2.0 mmに変わり、仕上げは受付から取引先に確認します。'
  },
  'bento-orders': {
    name: 'お弁当の受注', purpose: 'こよみ弁当の受付で、前日のFAXと電話メモから、翌日いくつ作り、どの会社に何を届けるかをまとめます。',
    role: 'こよみ弁当', task: '指定された原票を読み、注文変更を一度だけ反映して厨房票と積込票を作る。', decision: '数量の変更は店主が照合し、受渡場所の空欄は配達担当が出発前に先方へ聞く。',
    materials: '11月18日納品の注文FAXが10社から各1枚。11月17日の電話変更は手書きメモ4枚です。',
    steps: ['FAXの納品日・会社・品名・注文数・受渡場所を読む。','受付時刻順に元のFAXと直前の数量を照らし、該当する品だけを変更する。','厨房と積込の合計を突き合わせ、未確認の場所には確認先を添える。'],
    result: '11月18日の厨房票・積込票', outcome: 'FAX時点の138食から4件の変更で140食に。厨房と10社の積込みが一致し、配達前の確認はB社の受渡場所1件です。',
    earlier: {name: 'fax-only.html', label: '変更前の票を見る（10社のFAXのみ）'}
  }
};

let employees = [];
let current;
let readers = {};
let sampleLoad, catalogLoad;

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
function notice(message) {
  $('notice').textContent = message;
  $('notice').hidden = !message;
}
async function fetchOK(url, options) {
  const response = await fetch(url, {cache:'no-store', ...options});
  if (!response.ok) throw new Error(`読み込めませんでした（${response.status}）。`);
  return response;
}

function showChoices() {
  const labels = employees.map(person => {
    const label = node('label', undefined, 'choice');
    const radio = node('input');
    radio.type = 'radio';
    radio.name = 'employee';
    radio.value = person.id;
    radio.addEventListener('change', () => {
      if (radio.checked) location.hash = person.id;
    });
    label.append(radio, node('span', guides[person.id]?.name || person.title));
    return label;
  });
  $('employees').replaceChildren(...labels);
}

function makeTurn(turn, role) {
  const pair = node('dl', undefined, 'turn');
  for (const [label, text, id] of [['聞き手',turn.question,turn.question_id],[turn.respondent || role,turn.answer,turn.answer_id]]) {
    const speaker = node('dt', label);
    if (id) speaker.dataset.mdAnchor = id;
    pair.append(speaker, node('dd', text));
  }
  return pair;
}

async function preview(target, file, signal, title) {
  target.replaceChildren();
  if (!file) {
    target.append(node('p', 'このサンプルの成果物を読み込めません。'));
    return;
  }
  const link = node('a', file.paper_type ? '原票を開く（別タブ）' : '広い画面で読む（別タブ）', 'report-link');
  link.href = file.preview_url;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  target.append(link);
  if (file.paper_type) {
    if (file.paper_type.startsWith('image/')) {
      const img = node('img');
      img.alt = file.label || file.name;
      img.src = file.preview_url;
      img.className = 'paper-photo';
      target.append(img);
    }
    return;
  }
  try {
    await fetchOK(file.preview_url, {method:'HEAD',signal});
    if (signal.aborted) return;
    const frame = node('iframe');
    frame.title = title;
    frame.setAttribute('sandbox', file.links_to_papers ? 'allow-popups allow-popups-to-escape-sandbox allow-downloads' : 'allow-scripts');
    frame.referrerPolicy = 'no-referrer';
    frame.loading = 'lazy';
    frame.src = file.preview_url;
    target.append(frame);
  } catch (err) {
    if (!signal.aborted) target.append(node('p', err.message));
  }
}

// Each disclosure owns its viewer. Opening one leaves other sections, scroll
// position and the sample selection intact.
function makeReader(host, caption, files, person, sampleSignal) {
  host.replaceChildren();
  if (!files.length) return null;
  const details = $('file-reader').content.firstElementChild.cloneNode(true);
  const find = selector => details.querySelector(selector);
  const action = name => find(`[data-action="${name}"]`);
  find('summary').textContent = caption;
  const select = find('select');
  const chooseFirst = host.id !== 'output-files';
  if (!chooseFirst) {
    const placeholder = new Option('ファイルを選ぶ', '');
    placeholder.disabled = true;
    select.add(placeholder);
    find('.reader-tools').hidden = true;
  }
  files.forEach(file => select.add(new Option(file.label || file.path, file.path)));
  if (!chooseFirst) select.value = '';
  host.append(details);
  let chosen, mode, request, text = '', pages = [], page = 0, hit = null;
  const search = find('input'), raw = find('.raw'), markdown = find('.markdown-body');
  const status = find('.reader-status'), report = find('.file-preview');

  function paintPage() {
    const part = pages[page];
    if (!part) return;
    const pre = find('pre');
    if (hit && hit.offset >= part.start && hit.offset < part.end) {
      const end = Math.min(part.end, hit.offset + hit.length);
      const mark = node('mark', text.slice(hit.offset,end));
      pre.replaceChildren(text.slice(part.start,hit.offset),mark,text.slice(end,part.end));
      pre.scrollTop += mark.getBoundingClientRect().top - pre.getBoundingClientRect().top - pre.clientHeight / 3;
    } else { pre.textContent = text.slice(part.start,part.end); pre.scrollTop = 0; }
    find('[data-role="page"]').textContent = `${page+1} / ${pages.length} ページ`;
    action('previous-page').disabled = page === 0;
    action('next-page').disabled = page === pages.length-1;
    action('previous-hit').disabled = action('next-hit').disabled = !hit;
    find('[data-role="match"]').textContent = search.value && !hit ? '一致なし' : '';
  }
  function searchText(direction) {
    hit = direction < 0 ? SourcePages.findPrevious(text,search.value,hit?.offset)
      : SourcePages.findNext(text,search.value,direction && hit ? hit.offset + hit.length : 0);
    if (hit) page = SourcePages.pageAt(pages,hit.offset);
    paintPage();
  }

  async function show(file, requestedMode, anchor) {
    request?.abort();
    request = new AbortController();
    const {signal} = request;
    chosen = file;
    find('.reader-tools').hidden = false;
    select.value = file.path;
    const isMarkdown = /\.(md|markdown)$/i.test(file.path);
    mode = requestedMode === 'source' ? 'source' : file.preview_url ? 'preview' : isMarkdown ? 'markdown' : 'source';
    const toggle = action('mode');
    toggle.hidden = !file.text || !(isMarkdown || file.preview_url);
    toggle.textContent = mode === 'source' ? '読みやすく表示' : '原文を表示';
    action('download').href = file.download_url;
    action('download').download = file.name;
    raw.hidden = markdown.hidden = true;
    markdown.replaceChildren(); report.replaceChildren();
    search.value = ''; hit = null; pages = []; page = 0; text = '';
    status.textContent = '';
    if (mode === 'preview') return preview(report,file,signal,file.name);
    if (!file.text) { status.textContent = 'この資料は原本を保存して確認できます。'; return; }
    status.textContent = '読み込み中です…';
    try {
      const bytes = await (await fetchOK(file.source_url,{signal})).arrayBuffer();
      if (signal.aborted) return;
      text = new TextDecoder('utf-8',{fatal:true}).decode(bytes);
      status.textContent = '';
      if (mode === 'markdown') {
        const context = {employee:person.id,path:file.path,files:person.files,connections:person.connections};
        markdown.replaceChildren(MarkdownView.render(text,context,document,markdownit));
        markdown.hidden = false;
        if (anchor) {
          const heading = [...markdown.querySelectorAll('[data-md-anchor]')].find(el => el.dataset.mdAnchor === anchor);
          if (heading) markdown.scrollTop += heading.getBoundingClientRect().top - markdown.getBoundingClientRect().top;
        }
      } else {
        pages = SourcePages.paginate(text); raw.hidden = false; paintPage();
      }
    } catch (err) {
      if (!signal.aborted) status.textContent = '原文を読み込めません。「原本を保存」からも確認できます。';
    }
  }
  select.onchange = () => show(files.find(f => f.path === select.value));
  action('mode').onclick = () => show(chosen,mode === 'source' ? null : 'source');
  action('previous-page').onclick = () => { page--; paintPage(); };
  action('next-page').onclick = () => { page++; paintPage(); };
  search.oninput = () => searchText(0);
  search.onkeydown = event => { if (event.key === 'Enter') { event.preventDefault(); searchText(event.shiftKey ? -1 : 1); } };
  action('previous-hit').onclick = () => searchText(-1);
  action('next-hit').onclick = () => searchText(1);
  details.ontoggle = () => { if (details.open && !chosen && chooseFirst) show(files[0]); };
  sampleSignal.addEventListener('abort', () => request?.abort(), {once:true});
  return { open(file, requestedMode, anchor) {
    details.open = true;
    show(file || files[0], requestedMode, anchor);
    return details;
  }};
}

// The plain entry (no hash, or #compare) shows the 3-business comparison.
// Sample hashes keep opening the same sections as before.
function showView(name) {
  document.body.dataset.view = name;
  $('compare').hidden = name !== 'compare';
  $('proposal').hidden = name !== 'proposal';
  if (name !== 'sample') {
    $('employee').hidden = true;
    notice('');
  }
}
function showCompare() {
  sampleLoad?.abort();
  current = undefined;
  readers = {};
  for (const radio of $('employees').querySelectorAll('input')) radio.checked = false;
  showView('compare');
  document.title = '3業務の比較 | AI社員の仕事サンプル';
}

let proposalText;
// Static map from comparison cells to the planning document: s = section, part = block in it.
async function showProposal(query) {
  sampleLoad?.abort();
  current = undefined;
  readers = {};
  showView('proposal');
  document.title = '企画書 | AI社員の仕事サンプル';
  const params = new URLSearchParams(query);
  const body = $('proposal-body');
  try {
    if (proposalText === undefined) {
      proposalText = await (await fetchOK('/docs/small-business-sample-proposals.md')).text();
      body.replaceChildren(MarkdownView.render(proposalText,{employee:'compare',path:'docs/small-business-sample-proposals.md',files:[],connections:[]},document,markdownit));
    }
    $('proposal-status').textContent = '';
  } catch (err) {
    $('proposal-status').textContent = '企画書を読み込めません。再読込してください。';
    return;
  }
  const s = params.get('s');
  const heading = [...body.querySelectorAll('h2')].find(h => s === 'input' ? h.textContent.startsWith('入力') : h.textContent.startsWith(s + '\u3000'));
  let target = heading || body;
  if (heading && params.get('part')) {
    let el = heading.nextElementSibling, blocks = [];
    while (el && el.tagName !== 'H2') { blocks.push(el); el = el.nextElementSibling; }
    const out = blocks.findIndex(b => b.matches('blockquote, table, .md-table-scroll'));
    target = params.get('part') === 'out' ? blocks[out] || heading : blocks[out + 1] || heading;
  }
  body.querySelectorAll('.plan-hit').forEach(el => el.classList.remove('plan-hit'));
  if (target !== body) target.classList.add('plan-hit');
  target.scrollIntoView({block:'start'});
}

function showSample(person) {
  sampleLoad?.abort();
  sampleLoad = new AbortController();
  current = person;
  showView('sample');
  document.title = `${guides[person.id]?.name || person.title} | AI社員の仕事サンプル`;
  readers = {};
  for (const radio of $('employees').querySelectorAll('input')) radio.checked = radio.value === person.id;
  $('employee').hidden = Boolean(person.error);
  notice(person.error || (person.problems || []).join(' / '));
  if (person.error) return;
  const guide = guides[person.id];
  $('title').textContent = guide.name;
  $('purpose').textContent = guide.purpose;
  $('responsibilities').replaceChildren(node('dt','AIに任せること'),node('dd',guide.task),node('dt','人が決めること'),node('dd',guide.decision));
  $('materials').textContent = guide.materials;
  $('steps').replaceChildren(...guide.steps.map(step => node('li',step)));
  const [first, ...rest] = person.questions;
  $('first-turn').replaceChildren(...(first ? [makeTurn(first,guide.role)] : []));
  $('other-turns').replaceChildren(...rest.map(turn => makeTurn(turn,guide.role)));
  $('more-turns').open = false;
  $('more-turns').hidden = !rest.length;
  $('turn-count').textContent = `残りの${rest.length}往復を読む`;
  $('interview-file').replaceChildren();
  $('result-title').textContent = guide.result;
  $('result-description').textContent = guide.outcome;
  const group = name => person.files.filter(f => f.group === name);
  const earlier = group('outputs').find(f => f.path === `outputs/${person.run_id}/${guide.earlier?.name}` && f.preview_url);
  if (earlier) {
    const link = node('a', guide.earlier.label);
    link.href = earlier.preview_url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    $('result-description').append(' ', link);
  }
  const primary = group('outputs').find(f => f.path === person.primary_output && f.preview_url) || group('outputs').find(f => f.preview_url);
  if (earlier && primary) {
    const save = node('a', '変更後の票を保存して印刷');
    save.href = primary.download_url;
    save.download = primary.name;
    $('result-description').append(' ／ ', save);
  }
  preview($('report'),primary,sampleLoad.signal,guide.result);
  readers.inputs = makeReader($('input-files'),'渡した資料の原文を読む',group('inputs'),person,sampleLoad.signal);
  readers.definition = makeReader($('definition-files'),'社員の役割・手順の原文を読む',group('definition'),person,sampleLoad.signal);
  readers.outputs = makeReader($('output-files'),'成果のファイルを確認する',group('outputs'),person,sampleLoad.signal);
  if (!first) readers.interview = makeReader($('interview-file'),'ヒアリングの原文を読む',group('interview'),person,sampleLoad.signal);
  $('linked-record').hidden = true;
  $('linked-record').replaceChildren();
}

// Existing bookmarks and relative links in saved Markdown resolve into the
// corresponding section of this same document.
function readRoute() {
  const [path, query] = location.hash.slice(1).split('?');
  if (path === '' || path === 'compare') { showCompare(); if (path) window.scrollTo({top:0}); return; }
  if (path === 'proposal') { showProposal(query); return; }
  if (path === 'main') { if (!document.body.dataset.view) showCompare(); $('main').focus(); return; }
  if (!employees.length) return;
  const [id, section] = path.split('/');
  const person = employees.find(item => item.id === id);
  if (!person) { showCompare(); return; }
  if (person !== current) showSample(person);
  if (section !== 'reference') $('linked-record').hidden = true;
  if (!section && id === person.id) window.scrollTo({top:0});
  if (person.error || !['overview','inputs','interview','definition','outputs','reference'].includes(section)) return;
  const params = new URLSearchParams(query);
  const file = person.files.find(f => f.group === section && f.path === params.get('file'));
  const anchor = params.get('anchor');
  let target = section === 'reference' ? $('linked-record') : $(section);
  if (section === 'reference') {
    target.hidden = false;
    readers.reference ||= makeReader(target,'リンク先の検証資料を読む',person.files.filter(f => f.group === section),person,sampleLoad.signal);
  }
  // mode=read opens the hearing file itself as rendered Markdown; source keeps the raw view.
  const fileMode = params.get('mode');
  const interviewFile = section === 'interview' && file && (fileMode === 'source' || fileMode === 'read');
  if (interviewFile) {
    readers.interview ||= makeReader($('interview-file'),'ヒアリングの原文を読む',[file],person,sampleLoad.signal);
  }
  if (section === 'outputs' && file && file.path === person.primary_output && params.get('mode') !== 'source') {
    target = $('outputs');
  } else if (section === 'interview' && anchor && !interviewFile) {
    const speaker = [...target.querySelectorAll('[data-md-anchor]')].find(el => el.dataset.mdAnchor === anchor);
    if (speaker?.closest('details')) $('more-turns').open = true;
    target = speaker || target;
  } else if (section === 'interview' && !interviewFile && current.questions.length > 1) {
    $('more-turns').open = true;
  } else if ((file || section === 'reference') && readers[section]) {
    target = readers[section].open(file,fileMode === 'read' ? null : fileMode,anchor);
  }
  target.scrollIntoView({block:'start'});
}

async function loadCatalog() {
  catalogLoad?.abort();
  catalogLoad = new AbortController();
  $('refresh').disabled = true; $('loading').hidden = Boolean(current) || document.body.dataset.view === 'compare';
  try {
    const data = await (await fetchOK('/api/catalog',{signal:catalogLoad.signal})).json();
    employees = data.employees; showChoices(); readRoute();
  } catch (err) {
    if (err.name !== 'AbortError') notice(location.protocol === 'file:' ? 'ローカルサーバーからダッシュボードを開いてください。' : '一覧を読み込めません。再読込してください。');
  } finally { $('loading').hidden = true; $('refresh').disabled = false; }
}
$('refresh').onclick = loadCatalog;
$('present').onclick = () => {
  const on = document.documentElement.classList.toggle('projection');
  $('present').setAttribute('aria-pressed',String(on));
  try { localStorage.setItem('employee-showcase-projection',String(on)); } catch (_) { /* Optional preference. */ }
};
try { if (localStorage.getItem('employee-showcase-projection') === 'true') $('present').click(); } catch (_) { /* Optional preference. */ }
window.addEventListener('hashchange',readRoute);
readRoute();
loadCatalog();
