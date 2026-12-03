// Governance 10: show original scanner output, never change the scanner or a decision.
(() => {
  const arr = x => Array.isArray(x) ? x : [];
  const pdpl = v => ({not_personal:L('Non-personal','غير شخصية'),personal_direct:L('Direct personal','شخصية مباشرة'),personal_indirect:L('Indirect personal','شخصية غير مباشرة'),sensitive_personal:L('Sensitive personal','شخصية حساسة'),review_required:L('Review required','تحتاج مراجعة')})[v] || L('Not assessed','لم يُقيّم');
  const ndmo = v => ({Public:L('Public','عام'),Restricted:L('Restricted','مقيّد'),Secret:L('Secret','سري'),'Top Secret':L('Top Secret','سري للغاية'),review_required:L('Impact review required','يتطلب تقييم الأثر')})[v] || L('Not assessed','لم يُقيّم');
  const has = x => typeof x?.pdpl_category==='string' && typeof x?.ndmo_level==='string';
  const heading = (en,ar) => `<h3>${L(en,ar)}</h3>`;
  const note = () => L('Original scan; provisional guidance, not legal approval or permission to disclose. Corrections require reassessment.','نتائج الفحص الأصلي؛ تصنيف مبدئي وليس اعتمادًا نظاميًا أو تصريحًا بالإفصاح. التصحيحات تتطلب إعادة التقييم.');
  const cell = (label,value) => `<div class="gov10fact"><small>${label}</small><strong>${esc(value)}</strong></div>`;
  const fieldReview = x => x.governance_review_required===true || x.governance_possible_sensitive===true || x.ndmo_level==='review_required' || x.pdpl_category==='review_required';
  const detailHTML = x => {
    if(!has(x)) return `<p class="muted">${L('Governance assessment not available. Rescan using the current engine.','التقييم النظامي غير متاح. أعيدي الفحص باستخدام المحرك الحالي.')}</p>`;
    const reasons=arr(x.governance_review_reasons);
    return `<div class="gov10facts">${cell(L('PDPL privacy','الخصوصية (PDPL)'),pdpl(x.pdpl_category))}${cell(L('NDMO classification','مستوى السرية (NDMO)'),ndmo(x.ndmo_level))}${cell(L('Handling level','مستوى الحماية'),ndmo(x.ndmo_handling_level))}${cell(L('Governance review','مراجعة الحوكمة'),fieldReview(x)?L('Required','ضرورية'):L('Not flagged','لم يُسجل تنبيه'))}</div>
    ${x.governance_possible_sensitive?`<div class="notice">${L('Possible sensitive content: verify before use.','محتوى حساس محتمل: تحققي منه قبل الاستخدام.')}</div>`:''}
    <details class="fold18"><summary>${L('Classification basis & references','أساس التصنيف والمراجع')}</summary><div class="gov10basis"><b>PDPL</b><p dir="auto">${esc(x.pdpl_basis)}</p><small dir="auto">${esc(x.pdpl_reference)}</small><b>NDMO</b><p dir="auto">${esc(x.ndmo_basis)}</p><small dir="auto">${esc(x.ndmo_reference)}</small>${reasons.length?`<b>${L('Review reasons','أسباب المراجعة')}</b><ul>${reasons.map(r=>`<li dir="auto">${esc(r)}</li>`).join('')}</ul>`:''}</div></details><small>${note()}</small>`;
  };
  const oldDetail = detail;
  detail = function(i){
    oldDetail(i);const x=rows()[i],host=$('drawer')?.querySelector('.detail18');if(!x||!host)return;
    const headings=host.querySelectorAll('h4'),h=headings[3];if(!h)return;
    const old=h.nextElementSibling;if(old?.tagName==='P')old.remove();
    h.innerHTML=uiIcon('shield')+`<span>${L('Privacy & data classification','الخصوصية وتصنيف البيانات')}</span>`;
    const section=document.createElement('div');section.className='gov10detail';section.innerHTML=detailHTML(x);h.after(section);
  };
  const oldUpdate=updateTable;
  updateTable=function(){oldUpdate();const host=$('results');if(!host)return;
    host.querySelectorAll('tbody tr').forEach(tr=>{const m=tr.querySelector('button[onclick]')?.getAttribute('onclick')?.match(/^detail\((\d+)\)$/);const x=m&&rows()[Number(m[1])];if(!x||!has(x))return;
      const target=tr.cells[4];if(!target)return;
      const span=document.createElement('small');span.className='gov10row';span.textContent=L('Privacy','الخصوصية')+': '+pdpl(x.pdpl_category);target.append(span);
      if(fieldReview(x)){const flag=document.createElement('small');flag.className='gov10row gov10review';flag.textContent=L('Governance review','مراجعة الحوكمة');target.append(flag);}
    });
  };
  // Non-interactive summary cards; counts remain original scanner output.
  function overview(){
    const fs=rows().filter(has);if(!fs.length)return;
    const cards=[
      [pdpl('personal_direct'),fs.filter(x=>x.pdpl_category==='personal_direct').length,'shield','direct'],
      [pdpl('personal_indirect'),fs.filter(x=>x.pdpl_category==='personal_indirect').length,'link','indirect'],
      [pdpl('sensitive_personal'),fs.filter(x=>x.pdpl_category==='sensitive_personal').length,'shield','sensitive'],
      [pdpl('not_personal'),fs.filter(x=>x.pdpl_category==='not_personal').length,'check','nonpersonal'],
      [L('Privacy unresolved','خصوصية غير محسومة'),fs.filter(x=>x.pdpl_category==='review_required').length,'search','unresolved'],
      [L('Governance review flags','تنبيهات مراجعة الحوكمة'),fs.filter(fieldReview).length,'alert','flagged']
    ];
    const el=document.createElement('section');el.className='panel gov10summary';el.id='gov10summary';
    el.innerHTML=heading('Privacy & governance (original scan)','الخصوصية والحوكمة (الفحص الأصلي)')+
      `<div class="gov12grid">${cards.map(([label,value,icon,tone])=>`<div class="gov12metric ${tone}"><span class="metric-icon">${uiIcon(icon)}</span><div><small>${esc(label)}</small><b>${value}</b></div></div>`).join('')}</div>`+
      `<p class="muted">${L('Semantic auto-classification is separate from governance approval.','الاعتماد الدلالي التلقائي منفصل عن اعتماد الحوكمة.')} ${note()}</p>`;
    $('content').append(el);
  }
  // Reuse the upload state (busy) rather than simulated percentages or timers.
  const progress=$('progress17');
  document.body.append(progress); // independent of scroll position and upload panel visibility
  progress.innerHTML=`<div class="scan12box"><i aria-hidden="true"></i><strong id="progressText17"></strong><span id="scan12filename" dir="auto"></span><small id="scan12hint"></small></div>`;
  function syncScan12(){
    progress.hidden=!busy;
    $('upload17').setAttribute('aria-busy',String(busy));
    $('analyze17').textContent=busy?L('Analyzing…','جارٍ التحليل…'):L('Analyze data','تحليل البيانات');
    if(busy){
      $('progressText17').textContent=L('Analyzing your data…','جارٍ تحليل بياناتك…');
      $('scan12filename').textContent=selected17?.name||'';
      $('scan12hint').textContent=L('Reading the workbook, discovering fields and preparing your results. Keep this page open.','جارٍ قراءة الملف واكتشاف الحقول وتجهيز النتائج. اتركي الصفحة مفتوحة.');
    }
  }
  function relationships(){const inv=data.datalens_relationship_inventory,p=$('relationshipCandidates12');if(!p||!inv)return;
    const declared=arr(inv.declared),pk=arr(inv.primary_keys),cands=arr(inv.candidates),limits=arr(inv.limitations);
    const path=(t,cs)=>esc(t)+'.('+arr(cs).map(esc).join(', ')+')';
    const status=v=>({passed:L('Check passed','اجتاز الفحص'),issue:L('Integrity issue','مشكلة سلامة الربط'),not_evaluated:L('Not evaluated','لم يُفحص')})[v]||L('Not evaluated','لم يُفحص');
    const section=document.createElement('div');section.id='gov10relationships';section.innerHTML=`<div class="gov10facts">${cell(L('Declared PK constraints','قيود PK المعلنة'),pk.length)}${cell(L('Declared FK constraints','قيود FK المعلنة'),declared.length)}${cell(L('Candidate links','علاقات محتملة'),cands.length)}</div><details class="fold18"><summary>${L('Declared keys & integrity','المفاتيح المعلنة وسلامة الربط')}</summary><h4>${L('Primary keys','المفاتيح الأساسية')}</h4>${pk.length?`<ul>${pk.map(r=>`<li dir="auto">${path(r.table,r.columns)}</li>`).join('')}</ul>`:`<p class="muted">${L('No declared primary key in source metadata. Excel does not carry SQL constraints.','لا توجد مفاتيح أساسية معلنة في بيانات المصدر الوصفية. Excel لا يحمل قيود SQL.')}</p>`}<h4>${L('Foreign keys','المفاتيح الأجنبية')}</h4>${declared.length?`<ul>${declared.map(r=>`<li><span dir="auto">${path(r.source_table,r.source_columns)} → ${path(r.target_table,r.target_columns)}</span><br><small>${status(r.integrity?.status)}${Number.isFinite(r.integrity?.orphan_count)?` · ${L('Unmatched rows','صفوف غير مطابقة')}: ${esc(r.integrity.orphan_count)} / ${esc(r.integrity.examined_count)}`:''}</small></li>`).join('')}</ul>`:`<p class="muted">${L('No declared foreign key in source metadata.','لا توجد مفاتيح أجنبية معلنة في بيانات المصدر الوصفية.')}</p>`}</details><details class="fold18"><summary>${L('Candidate evidence & limitations','أدلة العلاقات المحتملة وحدودها')}</summary>${cands.length?`<ul>${cands.map(r=>`<li><span dir="auto">${esc(r.source_table)}.${esc(r.source_column)} → ${esc(r.target_table)}.${esc(r.target_column)}</span><br><small>${esc(r.matched_distinct)} / ${esc(r.source_distinct)} · ${L('Distinct overlap','تطابق القيم الفريدة')}: ${esc(preciseCoverage(r))} · ${r.ambiguous_overlap?L('Ambiguous — competing links','ملتبسة — روابط متنافسة'):L('Unverified — review required','غير مؤكدة — تحتاج مراجعة')}</small></li>`).join('')}</ul>`:`<p>${L('No candidates reported.','لا توجد علاقات محتملة مسجلة.')}</p>`}<p class="muted">${L('Value overlap is not proof of a relationship; the bounded search is not exhaustive.','تطابق القيم لا يثبت العلاقة؛ البحث محدود وليس شاملًا.')}</p>${limits.map(v=>`<p dir="auto">${esc(v)}</p>`).join('')}</details>`;
    p.prepend(section);
  }
  const oldRender=render;
  render=function(){oldRender();if(screen17!=='results')return;if(page===0&&!$('gov10summary'))overview();if(page===1&&!$('gov10relationships'))relationships();};
  const oldSync=syncControls;
  syncControls=function(){oldSync();syncScan12();if(screen17==='results'&&page===1&&!$('gov10relationships'))relationships();};
  render();
})();
