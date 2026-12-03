"""Conservative name-field recovery for DataLens only; no raw samples exported."""
import re
import unicodedata
from .context import words, tokens, PERSON, BUSINESS
from .taxonomy import TYPES

PERSON_TABLES = PERSON | {'person', 'people', 'personnel', 'user', 'worker', 'driver', 'crew', 'contact', 'candidate', 'doctor', 'nurse', 'applicant', 'الموظفين', 'موظفين', 'العملاء', 'عملاء', 'المرضى', 'مرضى', 'الطلاب', 'طلاب'}
NON_PERSON = BUSINESS | {'company','department','organization','organisation','team','service','project','location','branch','hospital','school','address','file','table','database','account','group','اسماء','شركة','قسم','ادارة','منتج','خدمة'}
NAME_LABELS = {'full name','person name','employee name','customer name','patient name','student name','user name','staff name','first name','last name','given name','family name','surname','name','اسم','الاسم','الاسم الكامل','اسم الموظف','اسم العميل','اسم المريض','اسم الطالب','اسم الشخص'}
ID_ROLES = PERSON_TABLES | {'person','employee','customer','patient','student','user','staff','member','contact'}
CONTACT_LABELS = {'email','email address','work email','personal email','contact email','phone','phone number','mobile','mobile number','البريد الالكتروني','بريد الكتروني','رقم الجوال'}
PLACEHOLDER = re.compile(r'(?i)^(?:test|sample|demo|synthetic|mock)\s+(?:person|employee|customer|patient|student|user|name|member|contact)\s+\d{1,8}$')

def name_shape(v, multi=False):
    if not isinstance(v,str): return False
    s=unicodedata.normalize('NFC',v.strip())
    if not 2<=len(s)<=100: return False
    if any(not (c.isalpha() or unicodedata.category(c).startswith('M') or c in " .'-’") for c in s): return False
    parts=[p for p in s.split() if sum(c.isalpha() for c in p)>=1]
    return len(parts)>=(2 if multi else 1) and len(parts)<=8 and sum(c.isalpha() for c in s)>=2

def independent_families(items):
    return len({e['family'] for e in items if e.get('family') and e.get('weight',0)>=.15})

def improve_names(rows, samples):
    """Recover only unresolved name fields with person context and compatible values.
    Synthetic labels indicate intended field type, not real person identities.
    All new decisions remain provisional and require review.
    """
    for row in rows:
        if row.get('semantic_type') not in {'unknown','person_name'} or row.get('semantic_verified') or row.get('personal_linkage')=='direct': continue
        if row.get('contradictory_evidence'): continue
        t,c=row['table_name'],row['column_name']; label=words(c); tt=tokens(t)
        if label not in NAME_LABELS or tt & NON_PERSON: continue
        table=samples.get(t,{})
        neighbors=[words(k) for k in table if k!=c]
        id_context=any(set(n.split()) & {'id','identifier','number','code'} and set(n.split()) & ID_ROLES for n in neighbors)
        # A person-scoped table plus a role ID or independently email-shaped neighboring field.
        contact_context=any(words(k) in CONTACT_LABELS and len(v)>=3 and sum(bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',str(x).strip())) for x in v)/len(v)>=.85 for k,v in table.items() if k!=c)
        if not (tt & PERSON_TABLES and (id_context or contact_context) or id_context and contact_context): continue
        vals=[v for v in table.get(c,[]) if v is not None and str(v).strip()]
        n=len(vals)
        if n<3: continue
        multi=label not in {'first name','last name','given name','family name','surname','name','اسم','الاسم'}
        natural=sum(name_shape(v,multi) for v in vals)
        synthetic=sum(isinstance(v,str) and bool(PLACEHOLDER.fullmatch(v.strip())) for v in vals)
        if (natural+synthetic)/n<.85 or len({str(v).strip().casefold() for v in vals})<2: continue
        # Do not treat free text or arbitrary numeric suffixes as name evidence.
        prior={k:row.get(k) for k in ('semantic_type','confidence','supporting_evidence','independent_evidence_families','personal_data','personal_linkage','review_dimensions')}
        detail=(f'{synthetic}/{n} sampled values are explicit synthetic person-name placeholders; they support intended field meaning, not real identity.' if synthetic else f'{natural}/{n} sampled values have compatible name structure; actual identities are not verified.')
        evidence=[{'source':'v17_name_metadata','family':'field_metadata','weight':.25,'detail':'Name-specific column metadata.'},
                  {'source':'v17_person_context','family':'table_context','weight':.20,'detail':'Person-record context supported by neighboring role identifier or contact evidence.'},
                  {'source':'v17_name_values','family':'value_pattern','weight':.20,'detail':detail}]
        dims=set(row.get('review_dimensions') or [])|{'semantic','privacy'}
        reason='Confirm intended person-name field; synthetic placeholders do not establish real personal data.' if synthetic else 'Confirm that name-shaped values refer to individuals rather than labels or aliases.'
        if dims-{'semantic','privacy'}: reason+=' Additional unresolved dimensions: '+', '.join(sorted(dims-{'semantic','privacy'}))+'.'
        row.update(v17_name_original=prior,semantic_type='person_name',semantic_category=TYPES['person_name'].category,
                   semantic_path=['person_name'],semantic_verified=False,subtype_status='provisional',classification_resolution='provisional',
                   confidence=None, supporting_evidence=evidence,independent_evidence_families=independent_families(evidence),
                   explanation=detail, personal_data='yes',personal_linkage='direct',privacy_role='direct_identifier',sensitivity='confidential',
                   personal_linkage_evidence={'method':'provisional_name_field_context','relationship_ids':[]},
                   review_required=True,review_dimensions=sorted(dims),review_priority='required',review_priority_reason=reason)
    return rows
