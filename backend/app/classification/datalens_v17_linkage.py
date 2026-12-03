"""DataLens opt-in: conservative same-record workforce linkage and review triage.
Scores are heuristic. No raw values or identities are exported.
"""
import re
from collections import defaultdict
from .context import words, tokens
from .taxonomy import TYPES
from .datalens_refinement import numeric
from .datalens_v15 import date_like
from .datalens_v17_names import PLACEHOLDER, independent_families

WORKFORCE={'employee','staff','personnel','worker','workforce','موظف','موظفين','الموظفين','الموظف'}
OTHER_SCOPE={'department','company','product','budget','summary','aggregate','team','policy','band','grade','catalog','cost','forecast','template','history','log','audit','report','transaction','payroll','division','organization'}
KEY_LABELS={'employee id','staff id','worker id','personnel id','employee number','staff number','رقم الموظف','معرف الموظف'}
STATUS_LABELS={'employment status','employee status','staff status','worker status','حاله التوظيف','حالة التوظيف','حاله الموظف','حالة الموظف'}
STATUSES={'active','inactive','terminated','resigned','retired','on leave','leave','suspended','probation','employed','unemployed','full time','part time','نشط','غير نشط','مستقيل','متقاعد','موقوف','علي اجازه','على اجازه'}
SALARY_LABELS={'salary','employee salary','staff salary','base salary','basic salary','monthly salary','annual salary','wage','compensation','راتب','الراتب','راتب الموظف','الراتب الاساسي'}
DATE_LABELS={'hire date','hiring date','employment start date','date hired','joining date','start date','termination date','resignation date','تاريخ التوظيف','تاريخ التعيين','تاريخ المباشره'}

def conflict(row):
    return any(x.get('contradictory_evidence') for x in (row,row.get('datalens_original_classification') or {},row.get('v17_name_original') or {}))

def nonempty(vals):
    return [v for v in vals if v is not None and str(v).strip()]

def complete_key(p):
    n=p.get('total_count',0)
    return n>=3 and n==p.get('non_null_count')==p.get('distinct_count')

def triage_name(row):
    if not row.get('v17_name_original') or row.get('semantic_type')!='person_name' or conflict(row): return
    dims=set(row.get('review_dimensions') or [])
    if dims-{'semantic','privacy'} or row.get('sensitivity') in {'restricted','undetermined'} or row.get('independent_evidence_families',0)<3: return
    if row.get('personal_data')!='yes' or row.get('personal_linkage')!='direct': return
    if row.get('data_quality_warnings'): return
    # This is still a review flag for downstream safety; the UI distinguishes priority.
    row['review_priority']='recommended'
    row['review_priority_reason']='Person-name meaning is supported by field metadata, person context and sampled values. Confirm whether the source contains real personal data; no semantic correction is suggested.'

def improve_workforce_linkage(rows,samples,profiles):
    grouped=defaultdict(dict)
    for row in rows:
        triage_name(row)
        grouped[row['table_name']][row['column_name']]=row
    for t,fields in grouped.items():
        tt=tokens(t)
        if not tt&WORKFORCE or tt&OTHER_SCOPE: continue
        table=samples.get(t,{})
        keys=[c for c,r in fields.items() if words(c) in KEY_LABELS and r.get('semantic_type') in {'identifier','record_id'} and not conflict(r) and complete_key(profiles.get(t,{}).get(c,{}))]
        if len(keys)!=1: continue
        key=keys[0]
        # Require person-specific name evidence, not merely a table name or email syntax.
        anchors=[c for c,r in fields.items() if r.get('semantic_type')=='person_name' and r.get('personal_linkage')=='direct' and r.get('personal_data')=='yes' and not conflict(r) and (r.get('semantic_verified') or r.get('independent_evidence_families',0)>=3)]
        if not anchors: continue
        for c,row in fields.items():
            if conflict(row) or row.get('personal_linkage')=='direct' or row.get('privacy_role') in {'organizational_contact','unresolved_shared_contact'}: continue
            label=words(c); kind=row.get('semantic_type'); vals=nonempty(table.get(c,[])); n=len(vals)
            if n<3: continue
            if label in SALARY_LABELS and kind in {'salary','financial_amount','unknown'} and all(numeric(v) for v in vals): new='salary'
            elif label in DATE_LABELS and kind in {'date','unknown'} and all(date_like(v) for v in vals): new='date'
            elif label in STATUS_LABELS and kind in {'status','category','unknown','employment_status'} and {words(str(v)) for v in vals} <= {words(v) for v in STATUSES}: new='employment_status'
            else: continue
            dims=set(row.get('review_dimensions') or [])
            prior={k:row.get(k) for k in ('personal_data','personal_linkage','privacy_role','sensitivity','semantic_type','confidence','review_priority','review_dimensions','personal_linkage_evidence')}
            row['v17_linkage_original']=prior
            if new!=kind:
                row.update(semantic_type=new,semantic_category=TYPES[new].category,semantic_path=list(dict.fromkeys([TYPES[new].category,new])),semantic_verified=False,subtype_status='provisional',classification_resolution='provisional')
                evidence=[{'source':'v17_workforce_metadata','family':'field_metadata','weight':.25,'detail':'Employment-specific field label and employee-record context.'},{'source':'v17_workforce_values','family':'value_pattern','weight':.20,'detail':f'{n}/{n} inspected non-empty sample values fit the proposed type.'}]
                # Replace previous generic semantic support only for the changed classification.
                row['v17_previous_semantic_evidence']=row.get('supporting_evidence') or []
                row['supporting_evidence']=evidence
                row['independent_evidence_families']=independent_families(evidence)
                row['confidence']=None
            p=profiles[t][key]
            synthetic=any(PLACEHOLDER.fullmatch(str(v).strip()) for a in anchors for v in table.get(a,[]))
            row.update(personal_data='yes',personal_linkage='linked',privacy_role='person_linked_attribute',sensitivity='restricted' if row.get('sensitivity')=='restricted' else 'confidential',personal_linkage_evidence={'method':'same_record_person_context','relationship_ids':[],'anchor_table':t,'anchor_column':key,'person_name_fields':anchors,'source_rows':p['total_count'],'matched_source_rows':p['non_null_count'],'distinct_anchor_values':p['distinct_count'],'synthetic_name_samples':synthetic,'detail':'Unique non-null employee identifier in inspected table and person-name evidence support linkage by record; actual identity is not verified.'})
            dims.add('privacy')
            row['review_dimensions']=sorted(dims)
            row['review_required']=True
            hard=bool(dims-{'semantic','privacy'}) or row['sensitivity']=='restricted' or bool(row.get('data_quality_warnings'))
            row['review_priority']='required' if hard else 'recommended'
            row['review_priority_reason']='Employee-level attribute linked by a unique, non-null employee identifier. Confirm source privacy and intended use; sample evidence does not establish real identity.'+(' Other unresolved review dimensions: '+', '.join(sorted(dims-{'semantic','privacy'}))+'.' if dims-{'semantic','privacy'} else '')
    return rows
