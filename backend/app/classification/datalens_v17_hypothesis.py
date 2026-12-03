"""Conservative general semantic corroboration. No truth files or provider scores.
A hypothesis is not a separate independent evidence family.
"""
from collections import defaultdict
from .context import words, tokens, domain_mentions, DOMAIN_ANCHORS
from .taxonomy import TYPES
from .datalens_decision import conflict, profile_fit, NUMERIC, FORMATS
from .datalens_evidence import additional_observation, number, boolean, placeholder
from .datalens_v17_names import NAME_LABELS, PERSON_TABLES, NON_PERSON, name_shape

# Semantic names and existing aliases, not a lookup of benchmark fields.
# These vocabulary additions apply equally to unseen tables and languages.
ALIASES = defaultdict(set)
for kind, item in TYPES.items():
    if kind != 'unknown':
        for alias in (*item.aliases, kind):
            ALIASES[words(alias)].add(kind)
for kind, aliases in {
    'person_name': ('patient name','student name','applicant name','member name','اسم المريض','اسم الطالب','اسم المتقدم','اسم العضو'),
    'phone_number': ('contact number','telephone number','mobile number','رقم الهاتف','رقم الجوال'),
    'email_address': ('email address','e mail','البريد الالكتروني','عنوان البريد الالكتروني'),
    'category': ('account type','account category','نوع الحساب','فئة الحساب','classification type','نوع التصنيف'),
    'boolean_flag': ('is active','is valid','is enabled','is available','is completed','has consent'),
    'academic_grade': ('grade point average','gpa','academic score','المعدل التراكمي'),
    'clinical_code': ('diagnostic code','diagnosis','icd code','رمز المرض','كود التشخيص'),
    'clinical_measurement': ('body temperature','heart rate','systolic blood pressure','diastolic blood pressure','pulse rate','oxygen saturation','ضغط الدم','نبض القلب'),
    'financial_amount': ('account balance','balance amount','outstanding balance','الرصيد','رصيد الحساب'),
    'duration_minutes': ('duration in minutes','elapsed minutes'),
    'count': ('number of items','item count','number of records','record count'),
    'display_label': ('display name','label','اسم العرض'),
}.items():
    for alias in aliases: ALIASES[words(alias)].add(kind)


def observation(kind, p, vals, label):
    """Return measured compatibility, not type certainty; missing is not contradiction."""
    n=len(vals)
    if not n: return None
    fit=profile_fit({'semantic_type':kind},p)
    if fit is not None:
        return fit, n, .95 if kind in FORMATS else .35
    if kind=='academic_grade':
        # Numeric scores or conventional grade bands; no assumption about grading scale.
        h=sum(number(v) is not None or str(v).strip().upper() in {'A','A+','A-','B','B+','B-','C','C+','C-','D','D+','D-','F','P','PASS','FAIL'} for v in vals)
        return h/n,n,.35
    if kind=='clinical_code':
        import re
        h=sum(bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.\-]{0,23}',str(v).strip())) for v in vals)
        return h/n,n,.25
    if kind in {'category','customer_segment','service_category','activity_channel','sales_channel','department','device_category'}:
        # Recurring compact categories, not arbitrary free text or unique record IDs.
        h=sum(isinstance(v,str) and 0<len(v.strip())<=80 for v in vals)
        unique=len({str(v).strip().casefold() for v in vals})
        return (h/n if unique<=max(2,min(50,n//2)) else 0.),n,.30
    if kind in {'display_label','free_text','service_name','job_title'}:
        return sum(isinstance(v,str) and bool(v.strip()) for v in vals)/n,n,.25
    extra=additional_observation(kind,p,vals,label)
    if extra:
        h,n,rel=extra
        return h/n,n,rel
    return None


def metadata_support(kind, column):
    label=words(column)
    if ALIASES.get(label)=={kind}: return .72
    return 0.


def recover_meanings(rows,profiles,samples,schema):
    """Only recover unresolved labels with unique vocabulary and measured corroboration.
    Never reinterpret a declared constraint, direct identity or verified meaning.
    New decisions remain provisional and cannot clear review on this evidence alone.
    """
    declared=set()
    for t in schema.get('tables',[]):
        declared.update((t['name'],c) for c in t['primary_key']['constrained_columns'])
        declared.update((t['name'],c) for fk in t['foreign_keys'] for c in fk['constrained_columns'])
    for r in rows:
        t,c=r['table_name'],r['column_name']; label=words(c)
        if ((t,c) in declared or r.get('semantic_type') not in {'unknown','unknown_field','identifier'}
                or r.get('semantic_verified') or conflict(r) or r.get('personal_linkage')=='direct'): continue
        kinds=ALIASES.get(label,set())
        if len(kinds)!=1: continue
        k=next(iter(kinds)); p=profiles.get(t,{}).get(c,{})
        if k in {'record_id','reference_id','identifier','business_identifier','service_code'}: continue
        vals=[v for v in samples.get(t,{}).get(c,[]) if v is not None and str(v).strip()]
        obs=observation(k,p,vals,label)
        if not obs or obs[1]<5 or obs[0]<.90: continue
        domain=DOMAIN_ANCHORS.get(k)
        if k=='person_name' and (not tokens(t)&PERSON_TABLES or tokens(t)&NON_PERSON): continue
        if k in NUMERIC|{'academic_grade','clinical_code'} and (not domain or domain not in domain_mentions(t)): continue
        r['v05_recovery_original']={x:r.get(x) for x in ('semantic_type','confidence','supporting_evidence')}
        r.update(semantic_type=k,semantic_category=TYPES[k].category,semantic_path=list(dict.fromkeys([TYPES[k].category,k])),semantic_verified=False,subtype_status='provisional',classification_resolution='provisional',confidence=None,supporting_evidence=[],review_required=True,explanation='General semantic vocabulary and observed representation support a provisional interpretation.')
        r['review_dimensions']=sorted(set(r.get('review_dimensions') or [])|{'semantic','privacy'})
    return rows


def model_hypothesis(row,p,vals,local_support):
    """An accepted contextual proposal is weak, correlated support, never verification.
    No provider confidence, raw values, or assumed agreement is imported.
    """
    k=row.get('semantic_type')
    if (row.get('context_status')!='completed' or row.get('context_semantic_hypothesis')!=k
            or k in {None,'','unknown','unknown_field','identifier'} or conflict(row)
            or len(vals)<5): return 0.
    obs=observation(k,p,vals,words(row['column_name']))
    if (obs is None and k in FORMATS) or (obs is not None and obs[0]<.75): return 0.
    # No measured representation: very weak prior, not an independently observed fact.
    # Discount correlated information already used by the provider. No model-only auto.
    factor=.5 if obs is None else obs[0]
    return .25*factor*len(vals)/(len(vals)+5)/(1+max(0.,local_support))
