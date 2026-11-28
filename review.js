'use strict';
const labels = {semantic_review_pending:'語意待查證', task_missing:'考點待定位', source_missing:'來源待補',
  english_options_missing:'英文選項待補', fixed_option_order:'固定選項順序', historical_topic:'歷史主題',
  answer_length_cue:'正確選項較長（非錯題判定）', near_duplicate_candidate:'近似題候選',
  missing_source_context:'缺必要上下文', stale_or_blocked_source:'來源失效或遭封鎖', exact_duplicate:'完全重複',
  editorial_review_stale:'內容變動，需重新審核', ambiguous_source:'來源歧義'};
const statusLabels = {approved:'可練習・不代表已獨立查證', provisional:'語意待查證', excluded:'未發布'};
const typeLabels = {calculation:'數值計算', risk_tradeoff:'風險取捨', process_sequence:'處理流程',
  constraint_analysis:'限制條件分析', control_selection:'控制選擇', evidence_evaluation:'證據判讀',
  failure_diagnosis:'失效診斷', role_assignment:'角色權責', model_application:'模型應用',
  architecture_review:'架構審查', assurance_limits:'保障範圍', rule_interpretation:'規則判讀',
  test_design:'測試設計', metric_interpretation:'指標判讀', exception_handling:'例外處理',
  code_review:'實作安全判讀', change_readiness:'變更回復準備', legacy_unclassified:'既有題目（尚未標記思考類型）'};
const el = id => document.getElementById(id);
let page = 0, rows = [], bank = new Map();
const requestedBank = QuizCore.bankConfig(new URLSearchParams(location.search).get('bank'));
const reviewConfig = requestedBank.editorial ? requestedBank : QuizCore.bankConfig('official');
const reviewBank = reviewConfig.id;
el('reviewBank').value = reviewBank;
el('returnToPractice').href = `index.html?bank=${encodeURIComponent(reviewBank)}`;
el('reviewBank').addEventListener('change', () => {
  const url = new URL(location.href);
  url.searchParams.set('bank', el('reviewBank').value);
  location.href = url.href;
});
function sameText(a, b) {
  const norm = s => String(s || '').trim().replace(/\s+/g, ' ').toLowerCase();
  return Boolean(b) && norm(a) === norm(b);
}
function content(q) {
  if (!q) return '<p>無對應版本（新增題或已隔離）。</p>';
  q = QuizCore.prepareQuestion({...q, shuffle_safe:false});
  return `${QuizCore.editorialNote(q)}${q.precision_review ? `<p class="source-note">精確性修訂 ${QuizCore.escape(q.precision_review.reviewed_at)}：${QuizCore.escape(q.precision_review.reason)}<br>${q.precision_review.references.map(url=>QuizCore.escape(url)).join('<br>')}<br>AI 編修，非獨立盲測。</p>` : ''}<p>${QuizCore.format(q.q)}</p><p class="review-en">${QuizCore.escape(q.q_en)}</p>
    <ol type="A">${'abcd'.split('').map(k=>`<li>${QuizCore.escape(q[k])}${sameText(q[k], q[k+'_en']) ? '' : `<br><span class="review-en">${QuizCore.escape(q[k+'_en'] || '此版本未提供英文選項')}</span>`}<details><summary>選項解析</summary>${QuizCore.format(q['opt_'+k+'_exp'] || '此版本未提供逐項解析')}</details></li>`).join('')}</ol>
    <p>答案：${QuizCore.escape(q.ans)}</p><p>${QuizCore.format(q.detailed_exp || q.exp)}</p>
    ${q.editorial_review ? `<details><summary>英文解析</summary><p>${QuizCore.escape(q.exp_en)}</p></details>` : ''}
    <p class="source-note">${q.item_type ? `思考類型：${QuizCore.escape(typeLabels[q.item_type] || q.item_type)} · ` : ''}考點 ${QuizCore.escape(q.task_id || '待查證')} · ${QuizCore.escape(q.source_reference || '此版本未提供來源欄位')}</p>`;
}
function render() {
  const query = el('reviewSearch').value.trim().toLowerCase(), filter = el('reviewFilter').value;
  const selected = rows.filter(row => (filter==='all' || (filter==='precision' && bank.get(row.id)?.precision_review) || row.status===filter || row.issues.includes(filter)) &&
    (!query || String(row.id)===query || [row.original?.q,row.original?.q_en,bank.get(row.id)?.q,bank.get(row.id)?.q_en].join(' ').toLowerCase().includes(query)));
  const pages = Math.max(1,Math.ceil(selected.length/10)); page=Math.max(0,Math.min(page,pages-1));
  el('pageStatus').textContent=`共 ${selected.length} 題，第 ${page+1}/${pages} 頁，每頁 10 題。`;
  el('reviewPrev').disabled=page===0; el('reviewNext').disabled=page===pages-1;
  el('reviewRows').innerHTML=selected.slice(page*10,page*10+10).map(row=>`<article class="card">
    <h2>Q${row.id} · ${statusLabels[row.status] || '待確認'}</h2>
    <p>${row.issues.map(x=>QuizCore.escape(labels[x] || x)).join('；') || '未命中結構性提示，非正確率保證'}</p>
    ${row.related_ids.length?`<p>相關題號：${row.related_ids.join('、')}</p>`:''}
    ${reviewConfig.editorial ? `<section><h3>原創題目與解析</h3>${content(bank.get(row.id))}</section>` : `<div class="compare-grid"><section><h3>修訂前版本</h3>${content(row.original)}</section><section><h3>目前發布版本</h3>${content(bank.get(row.id))}</section></div>`}</article>`).join('');
}
const [questionsFile, manifestFile] = QuizCore.bankConfig(reviewBank).files;
const reportFile = reviewConfig.report;
Promise.all([questionsFile,reportFile,manifestFile].map(path=>fetch(path,{cache:'no-cache'}).then(r=>{if(!r.ok) throw Error('load');return r.json();})))
  .then(([questions,report,manifest])=>{
    QuizCore.validateBank(questions,manifest);
    if (report.bank_version !== manifest.version) throw Error('Mixed review version');
    bank=new Map(questions.map(q=>[q.id,q])); rows=report.items;
    el('reviewSummary').textContent=`版本 ${report.bank_version}；發布 ${questions.length} 題；審查清單 ${rows.length} 筆。${report.notice}`;
    if (report.batches) {
      el('batchReviewPanel').hidden = false;
      el('batchReviewNotes').innerHTML = report.batches.map(batch => `<p>第 ${QuizCore.escape(batch.batch)} 批 · ${QuizCore.escape(batch.reviewed_at)}<br>${QuizCore.escape(batch.notes)}</p>`).join('');
      el('reviewSummary').textContent += ` D1～D8 題數：${Object.values(report.domain_counts).join('／')}。依權重取整數題數，非精確百分比；本批依 2024 考綱編寫，尚未依 2027 改版審查。`;
    }
    el('coverage').textContent='風險分布\n'+Object.entries(report.issue_counts).map(([k,v])=>`${labels[k]||k}: ${v}`).join('\n')+
      '\n\n已定位考點（數量不代表深度或正確率）\n'+Object.entries(report.task_coverage).map(([k,v])=>`${k}: ${v}`).join('\n');
    if (report.item_type_counts) {
      el('coverage').textContent += '\n\n思考類型（介面仍為單選題，不代表官方題型比例）\n' +
        Object.entries(report.item_type_counts).map(([k,v])=>`${typeLabels[k] || k}: ${v}`).join('\n');
    }
    render();
  }).catch(()=>{el('reviewSummary').textContent='審查資料載入失敗或版本不一致，請確認靜態建置完成後重新整理。';});
el('reviewSearch').addEventListener('input',()=>{page=0;render();});
el('reviewFilter').addEventListener('change',()=>{page=0;render();});
el('reviewPrev').addEventListener('click',()=>{page--;render();});
el('reviewNext').addEventListener('click',()=>{page++;render();});
