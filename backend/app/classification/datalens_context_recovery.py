"""Recover unresolved meanings from measured content and contextual terminology.
No benchmark answers, provider calls, assumed units, or automatic approval.
"""
from collections import defaultdict
import re
from .context import words, tokens, domain_mentions
from .taxonomy import TYPES
from .datalens_decision import conflict, profile_fit
from .datalens_evidence import number
from .datalens_privacy_evidence import CLINICAL, MEDICAL_TEXT, HEALTH_CONTEXT, person_key

BLOOD = re.compile(r'(?:AB|A|B|O)[+-]')
ICD = re.compile(r'[A-Z][0-9][0-9A-Z](?:\.[0-9A-Z]{1,4})?')
GENDER = {words(s) for s in ('male','female','m','f','man','woman','nonbinary','non-binary','other','ذكر','انثى','أنثى','رجل','امرأة')}
GENDER_LABEL = {words(s) for s in ('gender','sex','biological sex','patient gender','الجنس','النوع الاجتماعي')}
BALANCE_LABEL = {words(s) for s in ('balance','account balance','outstanding balance','balance amount','bal','الرصيد','رصيد الحساب')}
CONTACT_LABEL = {words(s) for s in ('hotline','helpline','switchboard','telephone','telephone number','contact number','phone','phone number','mobile number','الخط الساخن','رقم الهاتف','رقم الجوال')}
MASS_KG = {words(s) for s in ('weight kg','body weight kg','mass kg','weight kilograms','الوزن بالكيلوغرام')}
PERSON_VISIT = {'visit','encounter','consultation','appointment','patient','clinical','medical','clinic','healthcare','زيارة','مريض','عيادة'}
FINANCE_CONTEXT = {'account','ledger','bank','banking','finance','billing','invoice','payment','حساب','بنك','مالية','فاتورة'}


def _values(raw):
    return [str(v).strip() for v in raw if v is not None and str(v).strip()]


def _hits(vals, pred):
    return sum(bool(pred(v)) for v in vals)


def clinical_candidate(label, vals):
    """Specific header and measured representation; no range/unit assumptions."""
    n = len(vals)
    if n < 5: return None
    if label in CLINICAL['blood_group']:
        h = _hits(vals, lambda v: BLOOD.fullmatch(v.upper().replace(' ', '')))
        if h/n >= .9: return ('blood_type', h, n, .85, 'ABO/Rh blood-group representation', True)
    if label in CLINICAL['diagnosis']:
        h = _hits(vals, lambda v: ICD.fullmatch(v.upper()))
        if h/n >= .9: return ('clinical_code', h, n, .65, 'diagnosis-code shaped values; no coding-system validation', True)
    if label in CLINICAL['measurement'] | MASS_KG:
        h = _hits(vals, lambda v: number(v) is not None)
        if h/n >= .9: return ('weight_kg' if label in MASS_KG else 'clinical_measurement', h, n, .35, 'numeric clinical measurement; specific units not inferred', False)
    if label in CLINICAL['clinical_text']:
        h = _hits(vals, lambda v: MEDICAL_TEXT.search(v))
        if h/n >= .6: return ('free_text', h, n, .45, 'clinical terminology in written notes', False)
    return None


def recover_contextual(rows, profiles, samples, schema):
    declared = set()
    for t in schema.get('tables', []):
        declared.update((t['name'], c) for c in t.get('primary_key',{}).get('constrained_columns',[]))
        declared.update((t['name'], c) for fk in t.get('foreign_keys',[]) for c in fk.get('constrained_columns',[]))
    tables=defaultdict(list)
    for r in rows: tables[r['table_name']].append(r)
    for t, peers in tables.items():
        vals = {r['column_name']:_values(samples.get(t,{}).get(r['column_name'],[])) for r in peers}
        candidates = {c:clinical_candidate(words(c), v) for c,v in vals.items()}
        # Diagnostic peer patterns corroborate encounter context; never use the target itself.
        for r in peers:
            c=r['column_name']; label=words(c); v=vals[c]; n=len(v)
            if ((t,c) in declared or r.get('semantic_type') not in {'unknown','unknown_field',None,''}
                    or r.get('semantic_verified') or conflict(r) or r.get('personal_linkage')=='direct' or n<5): continue
            p=profiles.get(t,{}).get(c,{})
            explicit_health=bool(tokens(t)&HEALTH_CONTEXT or 'healthcare' in domain_mentions(t))
            other_patterns=sum(bool(x and x[-1]) for k,x in candidates.items() if k!=c)
            other_clinical=sum(bool(x) for k,x in candidates.items() if k!=c)
            encounter=bool(tokens(t)&PERSON_VISIT or any(person_key(x['column_name']) for x in peers if x is not r))
            peer_health=encounter and other_patterns>=1 and other_clinical>=2
            chosen=None; context_detail=None
            if candidates[c] and (explicit_health or peer_health):
                chosen=candidates[c]; context_detail='Explicit clinical table metadata' if explicit_health else 'Encounter metadata and other independently measured clinical fields'
            elif label in GENDER_LABEL:
                h=_hits(v,lambda x:words(x) in GENDER)
                if h/n>=.9 and len(set(map(words,v)))>=2:
                    chosen=('gender',h,n,.60,'recognized demographic categories',False)
            elif label in BALANCE_LABEL and tokens(t)&FINANCE_CONTEXT:
                h=_hits(v,lambda x:number(x) is not None)
                if h/n>=.9:
                    chosen=('financial_amount',h,n,.35,'numeric amounts; currency not inferred',False); context_detail='Financial table terminology'
            elif label in CONTACT_LABEL:
                fit=profile_fit({'semantic_type':'phone_number'},p)
                if fit is not None and fit>=.9:
                    chosen=('phone_number',round(fit*(p.get('sample_count') or n)),p.get('sample_count') or n,.95,'existing phone format validation',True)
            if not chosen: continue
            kind,h,m,rel,detail,_=chosen
            category=TYPES[kind].category if kind in TYPES else 'category'
            # All recoveries are deliberately provisional, and use the existing fusion formula.
            original={k:r.get(k) for k in ('semantic_type','confidence','supporting_evidence')}
            r.update(semantic_type=kind,semantic_category=category,semantic_path=list(dict.fromkeys([category,kind])),semantic_verified=False,subtype_status='provisional',classification_resolution='provisional',confidence=None,review_required=True,explanation='Provisional meaning from field terminology and measured content; confirm exact interpretation.')
            r['v05_recovery_original']=original  # existing automation guard
            r['v11_recovery_observation']={'kind':kind,'matched_count':h,'sample_count':m,'reliability':rel,'detail':detail}
            r['supporting_evidence']=[dict(source='v11_contextual_metadata',family='metadata',weight=.65,detail='Field terminology is compatible with the provisional interpretation.')]
            if context_detail:
                r['supporting_evidence'].append(dict(source='v11_contextual_scope',family='table_context',weight=.40,detail=context_detail+'. Context does not establish exact meaning alone.'))
            r['review_dimensions']=sorted(set(r.get('review_dimensions') or [])|{'semantic','privacy'})
    return rows
