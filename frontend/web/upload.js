const excelButton = document.getElementById('excelAction');
const picker = document.getElementById('excelInput');
const note = document.getElementById('uploadMessage');
const sidebar = document.querySelector('aside');
const more = document.getElementById('moreNav');
let ready = false, busy = false, message = '', failure = '', lastReply = '';
function syncControls() {
  excelButton.textContent = ar ? 'رفع وتحليل Excel' : 'Upload & analyze Excel';
  excelButton.disabled = !ready || busy || Boolean(exportRequest);
  const overviewButton = document.getElementById('overviewExcel');
  if (overviewButton) overviewButton.disabled = excelButton.disabled;
  const status = data?.datalens_analysis;
  if (!isDemo && status) {
    $('mode').textContent = `${L('Requested','المطلوب')}: ${status.requested_mode === 'ai' ? 'Groq' : L('Local','محلي')} · ${L('Runtime','التشغيل')}: ${status.runtime || '—'}`;
    let panel = $('analysisDiagnostics');
    if (!panel && page === 1) {panel=document.createElement('div');panel.id='analysisDiagnostics';panel.className='panel';$('content').prepend(panel);}
    if(panel) panel.textContent = `${L('Analysis diagnostics','تشخيص التحليل')} — NER: ${status.entity_model_loaded === true ? L('Loaded','محمّل') : L('Not loaded','غير محمّل')} · MiniLM: ${status.minilm_loaded ? L('Loaded','محمّل') : L('Not loaded','غير محمّل')} · ${L('Dictionary','القاموس')}: ${status.dictionary_supplied ? L('Provided','مرفق') : L('None','بدون')}. ${L('Groq runtime does not guarantee every field was AI-assisted; inspect field context status.','تشغيل Groq لا يضمن تحليل كل حقل بالذكاء الاصطناعي؛ راجعي حالة السياق لكل حقل.')}`;
  }
  if (!isDemo && page === 1 && Array.isArray(data.datalens_relationship_candidates)) {
    let panel = $('relationshipCandidates12');
    if (!panel) {panel=document.createElement('div');panel.id='relationshipCandidates12';panel.className='panel';$('content').append(panel);}
    const candidates=data.datalens_relationship_candidates;
    panel.innerHTML=`<h3>${L('Possible relationships','العلاقات المحتملة')} (${candidates.length})</h3><p class="muted">${L('Distinct-value overlap; requires human review. Not declared foreign keys.','تطابق القيم الفريدة؛ يحتاج مراجعة ولا يمثل مفاتيح خارجية معرّفة.')}</p><div class="tablewrap"><table><thead><tr><th>${L('Source','المصدر')}</th><th>${L('Target','الهدف')}</th><th>${L('Distinct overlap','تطابق القيم الفريدة')}</th></tr></thead><tbody>${candidates.map(r=>`<tr><td>${esc(r.source_table)}.${esc(r.source_column)}</td><td>${esc(r.target_table)}.${esc(r.target_column)}</td><td>${esc(r.matched_distinct)}/${esc(r.source_distinct)} (${Math.round(r.coverage*100)}%) ${r.target_unique?'':L('· target duplicates','· تكرار في الهدف')}</td></tr>`).join('')}</tbody></table></div>`;
  }
  const expanded = sidebar.classList.contains('expanded');
  more.hidden = true;
  more.textContent = expanded ? (ar?'أدوات أقل':'Fewer tools') : (ar?'أدوات إضافية':'More tools');
  more.setAttribute('aria-expanded', String(expanded));
  note.textContent = failure || (message === 'wait' ? (ar?'جارٍ تحليل الملف…':'Analyzing workbook…') :
    message === 'done' ? (ar?'اكتمل تحليل الملف':'Scan complete') : '');
}
const renderWorkspace = render;
render = function(){renderWorkspace();syncControls()};
const toggleOriginal = switchLanguage;
switchLanguage = function(){toggleOriginal();syncControls()};
more.onclick = () => {sidebar.classList.toggle('expanded');syncControls()};
let analysisSettings = {mode:'local',dictionary:null,approved:false};
function showAnalysisSettings(){
  const dialog = document.getElementById('analysisDialog');
  $('analysisTitle').textContent = L('Analysis settings','إعدادات التحليل');
  $('localOption').textContent = L('Local analysis (default)','تحليل محلي (افتراضي)');
  $('aiOption').textContent = L('Groq-assisted analysis','تحليل مدعوم بـ Groq');
  $('approvalText').textContent = L('I authorize sending derived evidence to Groq for this approved dataset. Use synthetic data for testing.','أوافق على إرسال الأدلة المستخلصة إلى Groq لهذه البيانات المصرح بها. استخدمي بيانات وهمية للاختبار.');
  $('ownerLabel').textContent = L('Data owner (optional, supplied by user)','مالك البيانات (اختياري، يحدده المستخدم)');
  $('descriptionLabel').textContent = L('Asset description (optional)','وصف الأصل (اختياري)');
  $('assetOwner').value = analysisSettings.owner || ''; $('assetDescription').value = analysisSettings.description || '';
  $('dictionaryLabel').textContent = L('Optional data dictionary (JSON object)','قاموس البيانات الاختياري (JSON)');
  $('dictionaryHelp').textContent = L('Use exact table and field names. Leave blank for an independent test.','استخدمي أسماء الجداول والحقول المطابقة. اتركيه فارغًا للاختبار المستقل.');
  $('chooseWorkbook').textContent = L('Choose Excel file','اختيار ملف Excel');
  $('cancelAnalysis').textContent = L('Cancel','إلغاء');
  $('analysisMode').value = analysisSettings.mode;
  $('cloudApproval').checked = false;
  $('dictionaryInput').value = analysisSettings.dictionary ? JSON.stringify(analysisSettings.dictionary,null,2) : '';
  $('analysisError').textContent = '';
  $('analysisMode').onchange();
  dialog.showModal();
}
$('analysisMode').onchange = () => {$('cloudControls').hidden = $('analysisMode').value !== 'ai';};
$('cancelAnalysis').onclick = () => $('analysisDialog').close();
$('chooseWorkbook').onclick = () => {
  try {
    const mode = $('analysisMode').value, approved = $('cloudApproval').checked;
    const raw = $('dictionaryInput').value.trim();
    const dictionary = raw ? JSON.parse(raw) : null;
    if (raw && (!dictionary || typeof dictionary !== 'object' || Array.isArray(dictionary))) throw Error(L('Dictionary must be a JSON object.','القاموس يجب أن يكون كائن JSON.'));
    if (mode === 'ai' && !approved) throw Error(L('Cloud authorization is required.','يجب الموافقة على التحليل السحابي.'));
    analysisSettings = {mode,dictionary,approved,owner:$('assetOwner').value.trim(),description:$('assetDescription').value.trim()};
    $('analysisDialog').close(); picker.click();
  } catch(e) {$('analysisError').textContent = e.message;}
};
excelButton.onclick = showAnalysisSettings;
function send(type, body={}) {
  window.parent.postMessage({isStreamlitMessage:true,type,...body}, '*');
}
function submitWorkbook(file, settings) {
  if (!file || busy || !ready || exportRequest) return;
  busy=true;message='wait';failure='';syncControls();
  const reader = new FileReader();
  reader.onload = () => send('streamlit:setComponentValue', {
    dataType:'json',value:{id:Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-'),name:file.name,workbook:reader.result.split(',')[1],settings}
  });
  reader.onerror = () => {busy=false;failure=ar?'تعذّرت قراءة الملف':'Could not read file';syncControls()};
  reader.readAsDataURL(file);
}
let exportRequest = '', currentScanId = '';
function exportWorkbook(){
  if (exportRequest || busy || isDemo || data !== excelReport) return;
  const old = document.getElementById('readyDownload');
  if(old){URL.revokeObjectURL(old.href);old.remove();}
  exportRequest = Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-');
  syncControls();
  send('streamlit:setComponentValue', {dataType:'json', value:{
    id:exportRequest, action:'export', scan_id:currentScanId, reviews, arabic:ar
  }});
}
function receiveExport(result){
  if (!exportRequest || result?.id !== exportRequest) return;
  exportRequest = '';
  syncControls();
  if (result.error) {
    alert((ar?'تعذّر تنزيل النسخة: ':'Export failed: ') + result.error);
    return;
  }
  const bytes = Uint8Array.from(atob(result.file), c => c.charCodeAt(0));
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([bytes], {
    type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
  }));
  link.download = result.name;
  document.body.appendChild(link);
  link.textContent = ar ? 'اضغطي هنا لتنزيل ملف Excel' : 'Click here to download Excel';
  link.className = 'download-ready';
  const previous = document.getElementById('readyDownload');
  if (previous) { URL.revokeObjectURL(previous.href); previous.remove(); }
  link.id = 'readyDownload';
  document.querySelector('aside').appendChild(link);
  link.click();
}
window.addEventListener('message', event => {
  if(event.source!==window.parent || event.data?.type!=='streamlit:render')return;
  receiveExport(event.data.args?.export);
  ready=true;const response=event.data.args?.reply;
  if(response?.id && response.id!==lastReply){
    lastReply=response.id;busy=false;
    if(response.error){failure=response.error;message=''}
    else {currentScanId=response.id;workbookPreview=response.preview||{};excelReport=response.catalog;data=excelReport;isDemo=false;reviews=[];failure='';message='done';if(typeof scanComplete17==='function')scanComplete17();go(0)}
  }
  syncControls();send('streamlit:setFrameHeight',{height:960});
});
syncControls();
send('streamlit:componentReady',{apiVersion:1});
send('streamlit:setFrameHeight',{height:960});
