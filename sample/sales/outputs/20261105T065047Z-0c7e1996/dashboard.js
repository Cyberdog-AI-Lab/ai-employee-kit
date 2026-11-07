'use strict';
function matchesPeriod(roles, selected) {
  return selected === 'all' || (selected === 'current' ? roles.some(x => x === '対象月' || x === '比較月') : roles.includes(selected));
}
function matchesQuestion(item, query, period, store) {
  const inStore = store === 'all' || item.stores.includes(store) || (store.startsWith('S') && item.stores.includes('shared'));
  return matchesPeriod(item.periods, period) && inStore && item.text.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase());
}
function filterRows(rows, query, period, kind) {
  const needle = query.trim().toLocaleLowerCase();
  return rows.filter(r => matchesPeriod([r.period_role], period) && (kind === 'all' || r.kind === kind) && Object.values(r.values).join(' ').toLocaleLowerCase().includes(needle));
}
function sourceId(ref) { return 'src-' + ref.replace(/[^a-zA-Z0-9_-]/g, '-'); }
if (typeof module !== 'undefined') module.exports = { matchesPeriod, matchesQuestion, filterRows, sourceId };
if (typeof document !== 'undefined') {
  const byId = id => document.getElementById(id);
  const questionNodes = Array.from(document.querySelectorAll('.question'));
  const questions = questionNodes.map(el => ({ el, periods: el.dataset.periods.split('|'), stores: el.dataset.stores.split('|'), text: el.dataset.search }));
  function showQuestions() {
    const query = byId('question-search').value, period = byId('question-period').value, store = byId('question-store').value;
    let visible = 0;
    questions.forEach(q => { const show = matchesQuestion(q, query, period, store); q.el.hidden = !show; if (show) visible++; });
    byId('question-count').textContent = `${visible}件を表示（全${questions.length}件）。項目を開くと質問と元の数字を確認できます。`;
    byId('question-empty').hidden = visible !== 0;
  }
  byId('question-filters').addEventListener('submit', e => e.preventDefault());
  byId('question-search').addEventListener('input', showQuestions);
  byId('question-period').addEventListener('change', showQuestions);
  byId('question-store').addEventListener('change', showQuestions);
  byId('question-filters').addEventListener('reset', () => setTimeout(showQuestions, 0));
  showQuestions();
  const rows = JSON.parse(byId('raw-row-data').textContent);
  let page = 0, filtered = [];
  const pageSize = 50;
  function addCell(tr, value, label) {
    const td = document.createElement('td');
    if (label) { const small = document.createElement('span'); small.className = 'small muted'; small.textContent = label; td.append(small, document.createElement('br')); }
    const text = document.createElement('span'); text.textContent = value === '' ? '空欄（原記載）' : value;
    if (value === '') text.className = 'blank'; td.append(text); tr.append(td); return td;
  }
  function drawRows() {
    const start = page * pageSize, end = Math.min(start + pageSize, filtered.length), body = byId('rows-body');
    body.replaceChildren();
    filtered.slice(start, end).forEach(r => {
      const tr = document.createElement('tr'), d = r.values, sale = r.kind === '売上';
      addCell(tr, sale ? d.transaction_id : d.return_id, r.kind);
      addCell(tr, sale ? d.date : d.return_date, r.period_role);
      addCell(tr, sale ? d.store_label : d.original_transaction_id, sale ? '原記載の店舗名' : '元売上ID');
      addCell(tr, sale ? d.product_label : d.reason, sale ? '原記載の商品名' : '返品理由');
      addCell(tr, d.quantity);
      addCell(tr, sale ? d.unit_price_jpy : d.refund_jpy, sale ? '販売時単価' : '記載返金額');
      addCell(tr, sale ? d.discount_jpy : '該当欄なし');
      const td = document.createElement('td'), a = document.createElement('a');
      a.href = 'sources.html#' + sourceId(r.source_ref); a.textContent = r.source_ref.replace('inputs/', ''); td.append(a); tr.append(td); body.append(tr);
    });
    if (filtered.length === 0) {
      const tr = document.createElement('tr'), td = document.createElement('td'); td.colSpan = 8;
      td.textContent = '一致する原行はありません。キーワードや期間を変えるか、絞り込みを戻してください。'; tr.append(td); body.append(tr);
    }
    byId('row-count').textContent = filtered.length ? `${filtered.length.toLocaleString('ja-JP')}行中 ${start + 1}〜${end}行を表示。数字はすべて原記載です。` : '検索結果は0行です。';
    byId('row-page').textContent = filtered.length ? `${page + 1} / ${Math.ceil(filtered.length / pageSize)}ページ` : '';
    byId('row-prev').disabled = page === 0;
    byId('row-next').disabled = end >= filtered.length;
  }
  function refreshRows() {
    filtered = filterRows(rows, byId('row-search').value, byId('row-period').value, byId('row-kind').value); page = 0; drawRows();
  }
  byId('row-filters').addEventListener('submit', e => e.preventDefault());
  byId('row-search').addEventListener('input', refreshRows);
  byId('row-period').addEventListener('change', refreshRows);
  byId('row-kind').addEventListener('change', refreshRows);
  byId('row-filters').addEventListener('reset', () => setTimeout(refreshRows, 0));
  byId('row-prev').addEventListener('click', () => { if (page > 0) { page--; drawRows(); } });
  byId('row-next').addEventListener('click', () => { if ((page + 1) * pageSize < filtered.length) { page++; drawRows(); } });
  refreshRows();
  function revealAnchor() {
    const id = decodeURIComponent(location.hash.slice(1)), target = byId(id);
    if (!target) return;
    if (target.classList.contains('question') && target.hidden) {
      byId('question-search').value = ''; byId('question-period').value = 'all'; byId('question-store').value = 'all'; showQuestions();
    }
    let el = target;
    while (el) { if (el.tagName === 'DETAILS') el.open = true; el = el.parentElement; }
  }
  window.addEventListener('hashchange', revealAnchor); revealAnchor();
}
