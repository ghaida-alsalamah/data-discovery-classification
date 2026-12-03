"""Local aggregate evidence for privacy candidates; no raw samples in outputs.
This is a conservative domain-specific heuristic, not a medical coding validator.
"""
import re
from collections import defaultdict
from .context import words, tokens, PERSON, BUSINESS
from .datalens_v17_names import NAME_LABELS, name_shape

HEALTH_CONTEXT={'patient','medical','clinical','clinic','hospital','healthcare','diagnosis','treatment','مريض','مرضى','عياده','عيادة','صحي','طبي','مستشفى'}
PERSON_KEYS={'mrn','medical record number','medical record id','patient file','patient number','patient id','patient key','رقم الملف الطبي','رقم المريض','معرف المريض'}
KEY_WORDS={'id','identifier','number','key','file','ref','record','code','no','معرف','رقم','ملف'}
ORG_CONTACT={'hotline','helpline','switchboard','office phone','support phone','company phone','clinic phone','hospital phone','service phone','customer service phone','الخط الساخن','هاتف المؤسسة','هاتف المستشفى'}
CLINICAL={
 'blood_group':('blood','blood type','blood group','abo','rhesus','فصيلة الدم','زمرة الدم'),
 'diagnosis':('dx','diagnosis','diagnostic code','icd','icd code','icd 10','diagnosis code','التشخيص','رمز التشخيص','كود التشخيص'),
 'measurement':('sys bp','systolic bp','dia bp','diastolic bp','bp','blood pressure','systolic blood pressure','diastolic blood pressure','wt','weight','body weight','height','body temperature','temperature','pulse','heart rate','oxygen saturation','spo2','bmi','glucose','blood glucose','ضغط الدم','الوزن','وزن','الطول','درجة الحرارة','نبض القلب'),
 'clinical_text':('notes','note','clinical notes','medical notes','visit notes','progress notes','patient notes','clinical history','medical history','ملاحظات','ملاحظات طبية','ملاحظات الزيارة'),
 'injury':('injury','inj','injury type','injury status','injury description','اصابة','نوع الاصابة'),
}
CLINICAL={k:{words(x) for x in v} for k,v in CLINICAL.items()}
MEDICAL_TEXT=re.compile(r'\b(?:patient|diagnos\w*|medicat\w*|dosage|dose|treat\w*|symptom\w*|pain|headache|fever|follow[ -]?up|prescri\w*|examin\w*|therapy|clinical|surgery|injur\w*)\b|مريض|المريض|جرعة|الجرعة|علاج|تشخيص|اعراض|أعراض|صداع|الم |ألم|متابعة|فحص|دواء|اصابة|إصابة|عملية|تقييم',re.I)

def person_key(label):
    w=words(label); ts=tokens(label)
    return w in PERSON_KEYS or bool(ts & PERSON and ts & KEY_WORDS and not ts & BUSINESS)

def profile_values(values):
    return [str(x).strip() for x in values if x is not None and str(x).strip()]

def numeric(x):
    try: return abs(float(x)) < float('inf')
    except (ValueError,TypeError): return False

def field_evidence(rows,samples,person_links=None):
    """Attach evidence counts, never sampled text. Does not alter semantic fields."""
    tables=defaultdict(list)
    for r in rows: tables[r['table_name']].append(r)
    health_tables={t for t,rs in tables.items() if tokens(t)&HEALTH_CONTEXT or any(r.get("data_domain")=="healthcare" for r in rs)}
    health_tables.update(e["source_table"] for e in (person_links or []) if e.get("target_table") in health_tables and e.get("status")=="inferred_requires_review")
    for t, peers in tables.items():
        health=t in health_tables
        for r in peers:
            c=r['column_name']; label=words(c); vals=profile_values(samples.get(t,{}).get(c,[])); n=len(vals)
            out={'health_context':health,'sample_count':n}
            def measure(kind, test, threshold=.8):
                m=sum(bool(test(v)) for v in vals)
                if n>=3 and m/n>=threshold: out.update(health_evidence=kind,matched_count=m)
            if health and n:
                if label in CLINICAL['blood_group']: measure('blood_group',lambda v:bool(re.fullmatch(r'(?:AB|A|B|O)[+-]',v.upper().replace(' ',''))))
                elif label in CLINICAL['diagnosis']: measure('diagnosis',lambda v:bool(re.fullmatch(r'[A-Z][0-9][0-9A-Z](?:\.[0-9A-Z]{1,4})?',v.upper())))
                elif label in CLINICAL['measurement']: measure('clinical_measurement',numeric)
                elif label in CLINICAL['clinical_text']: measure('clinical_text',lambda v:bool(MEDICAL_TEXT.search(v)),.5)
                elif label in CLINICAL['injury']: measure('injury',lambda v:bool(MEDICAL_TEXT.search(v)) or v.casefold() in {'yes','no','true','false','0','1','none','minor','major','severe','mild','نعم','لا'},.8)
            # Explicit institutional label plus shared contact-number pattern, never a unique personal contact.
            if label in ORG_CONTACT and n>=3 and len(set(vals))<=2 and sum(bool(re.fullmatch(r'[+\d][\d ()-]{5,20}',v)) for v in vals)/n>=.9:
                out['institutional_contact_candidate']=True
            if (r.get('semantic_type')=='person_name' and label in {words(x) for x in NAME_LABELS} and n>=3
                    and (tokens(t)&PERSON or any(person_key(p['column_name']) for p in peers))
                    and sum(name_shape(v,True) for v in vals)/n>=.85 and len(set(vals))>=2):
                out['direct_name_candidate']=True
            r['governance_content_evidence']=out
    return rows

def inferred_links(connection,schema,profiles,rows,limit=10000):
    """Bounded complete distinct-set comparison; directed, unique, explicit person-key endpoints.
    Overlap supports a provisional candidate, never declares an FK or verifies identity.
    """
    from sqlalchemy import MetaData,Table,select,distinct
    tables=defaultdict(list)
    for r in rows: tables[r['table_name']].append(r)
    anchors={t for t,rs in tables.items() if any((r.get('semantic_type') in {'person_name','saudi_national_id','saudi_residency_id','national_id','passport_number','ssn'} and r.get('personal_data')=='yes' and r.get('personal_linkage')=='direct' and float(r.get('confidence') or 0)>0) or r.get('governance_content_evidence',{}).get('direct_name_candidate') for r in rs)}
    candidates=[]; targets=[]
    for t,rs in tables.items():
        for r in rs:
            c=r['column_name']; p=profiles[t][c]; n=p['non_null_count']; d=p['distinct_count']
            if not person_key(c) or not 5<=d<=limit: continue
            candidates.append((t,c,d))
            if t in anchors and n==d and n==p['total_count']: targets.append((t,c,d))
    if len(candidates)>100 or len(targets)>100: return []
    meta=MetaData(); cache={}
    def vals(t,c):
        if (t,c) not in cache:
            table=meta.tables[t] if t in meta.tables else Table(t,meta,autoload_with=connection,resolve_fks=False)
            col=table.c[c]; cache[t,c]=set(connection.scalars(select(distinct(col)).where(col.is_not(None)).limit(limit+1)))
        return cache[t,c]
    out=[]
    for s,c,d in candidates:
        if s in anchors: continue
        hits=[]
        for t,k,e in targets:
            if s==t: continue
            a,b=vals(s,c),vals(t,k)
            matched=len(a & b)
            # Partial links can still disclose personal records; unmatched values remain unresolved.
            if len(a)==d and len(b)==e and matched>=5 and matched/d>=.90:
                hits.append({'source_table':s,'source_column':c,'target_table':t,'target_column':k,'matched_distinct':matched,'source_distinct':d,'target_distinct':e,'coverage':matched/d,'unmatched_distinct':d-matched,'status':'inferred_requires_review'})
        if len(hits)==1: out.extend(hits)
    return out
