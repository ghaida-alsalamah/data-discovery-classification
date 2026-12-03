"""Local measured evidence for the existing confidence formula.
Representation is not business meaning. Never exports raw values or declares keys.
"""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
import re
from .context import words, tokens, domain_mentions
from .taxonomy import TYPES
from .datalens_v17_names import PERSON_TABLES, NON_PERSON, NAME_LABELS, PLACEHOLDER, name_shape
from .datalens_v17_linkage import STATUSES

NUMERIC_TEXT = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?')
KEY_WORDS={'id','identifier','key','ref','reference','code','cd','number','معرف','رمز'}
TRUE={'1','1.0','yes','y','true','t'}; FALSE={'0','0.0','no','n','false','f'}

def number(v):
    if isinstance(v,bool): return None
    s=str(v).strip()
    # Only unambiguous numeric strings; never strip arbitrary punctuation.
    if re.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?',s): s=s.replace(',','')
    if not NUMERIC_TEXT.fullmatch(s): return None
    try:
        d=Decimal(s)
        return d if d.is_finite() else None
    except InvalidOperation: return None

def boolean(v):
    s=str(v).strip().casefold()
    return True if s in TRUE else False if s in FALSE else None

def placeholder(v):
    if PLACEHOLDER.fullmatch(str(v).strip()): return True
    m=re.fullmatch(r'(?:test|sample|demo|synthetic|mock)\s+(.+?)\s+\d{1,8}',str(v).strip(),re.I)
    return bool(m and tokens(m.group(1)) & PERSON_TABLES and not tokens(m.group(1)) & NON_PERSON)

def measure_samples(profiles,samples):
    """Keep original storage statistics; add semantic representation counts on same sample."""
    for t,fields in samples.items():
        for c,raw in fields.items():
            p=profiles.get(t,{}).get(c)
            if p is None: continue
            vals=[v for v in raw if v is not None]
            if len(vals)!=p.get('sample_count'): continue
            nums=[x for v in vals if (x:=number(v)) is not None]
            bits=[b for v in vals if (b:=boolean(v)) is not None]
            p['semantic_value_profile']={'sample_count':len(vals),'numeric':len(nums),
                'negative':sum(x<0 for x in nums),'nonnegative_integer':sum(x>=0 and x==x.to_integral_value() for x in nums),
                'boolean':len(bits),'boolean_states':len(set(bits))}


def additional_observation(kind,p,vals,label=""):
    """Counts compatible representations, not proof of a particular meaning."""
    n=len(vals)
    if not n: return None
    if kind=='person_name':
        multi=label not in {'first name','last name','given name','family name','surname'}
        return sum(name_shape(v,multi=multi) or placeholder(v) for v in vals),n,.45
    if kind in {'identifier','record_id','reference_id','business_identifier','service_code','tracking_code','policy_number','reservation_code'}:
        # Structured compact identifiers are compatible but not diagnostic.
        hits=sum(bool(re.fullmatch(r'[\w.:-]{1,128}',str(v).strip())) and not isinstance(v,bool) and (bool(re.search(r'[\d_:.\-]',str(v))) or bool(tokens(label)&KEY_WORDS)) for v in vals)
        return hits,n,.25
    if kind in {'status','employment_status'}:
        vocab={words(x) for x in STATUSES}|{'open','closed','pending','complete','completed','failed','cancelled','enabled','disabled','running','stopped','available','unavailable','new','resolved','approved','rejected','in progress'}
        return sum(words(str(v)) in vocab for v in vals),n,.55
    if kind in {'city','location','country','service_region'}:
        # No geographic directory: only weak text compatibility, not geographic verification.
        return sum(isinstance(v,str) and 1<=len(v.strip())<=100 and any(x.isalpha() for x in v) and all(x.isalpha() or x in " .'-’" for x in v.strip()) for v in vals),n,.18
    return None


def evidence_inputs(row,p,vals,peers,profiles):
    """New corroboration, each tuple is (source,family,hits,n,reliability,detail)."""
    k=row.get('semantic_type'); t=row['table_name']; c=row['column_name']; label=words(c); ct=tokens(c); tt=tokens(t)
    out=[]
    def add(source,family,h,n,r,detail):
        if h and n: out.append((source,family,h,n,r,detail))
    if k=='person_name' and label in NAME_LABELS:
        add('measured_name_label','metadata',1,1,.65,'Person-name metadata is compatible with the suggested meaning.')
    if k=='person_name' and tt & PERSON_TABLES and not tt & NON_PERSON:
        # Independently measured neighboring contact formats, not the inferred name itself.
        for peer in peers:
            if peer is row: continue
            pp=profiles.get(t,{}).get(peer['column_name'],{}); pn=pp.get('sample_count',0)
            hits=max((pp.get('local_detection',{}).get(x,{}).get('format_valid',0) for x in ('email_address','phone_number')),default=0)
            if pn and hits/pn>=.8:
                add('measured_person_context','table_context',hits,pn,.65,'Person-table metadata plus neighboring contact-format observations.')
    if k in {'financial_amount','transaction_amount','payment_amount','price','tax_amount'}:
        if domain_mentions(t)&{'finance','commerce','catalog'}:
            for peer in peers:
                if peer is row: continue
                pp=profiles.get(t,{}).get(peer['column_name'],{}); pn=pp.get('sample_count',0); h=pp.get('value_indicators',{}).get('currency',0)
                if pn and h/pn>=.8:
                    add('measured_financial_context','table_context',h,pn,.65,'Financial table metadata plus neighboring measured currency codes.')
    if k in {'identifier','record_id','reference_id','business_identifier','service_code'} and ct & KEY_WORDS:
        add('key_metadata','metadata',1,1,.65,'Field metadata contains identifier/reference terminology; role not established by name.')
    if k=='record_id':
        n=p.get('total_count',0); h=p.get('distinct_count',0)
        if n>=3 and h==p.get('non_null_count')==n:
            add('full_column_uniqueness','relationship',h,n,.70,'Full-column non-null uniqueness supports a candidate record identifier; not a declared primary key.')
    return out


def recover_roles(rows,profiles,samples,candidates,schema):
    """Provisional role corrections only; never override declared constraints or privacy."""
    declared=set()
    for t in schema.get('tables',[]):
        declared.update((t['name'],c) for c in t['primary_key']['constrained_columns'])
        declared.update((t['name'],c) for fk in t['foreign_keys'] for c in fk['constrained_columns'])
    outgoing=defaultdict(list)
    for l in candidates: outgoing[l['source_table'],l['source_column']].append(l)
    for row in rows:
        t,c=row['table_name'],row['column_name']; key=t,c; k=row.get('semantic_type'); p=profiles.get(t,{}).get(c,{})
        if key in declared or row.get('personal_linkage')=='direct' or row.get('contradictory_evidence'): continue
        new=None; detail=None
        links=[l for l in outgoing[key] if l.get('target_unique') and l['target_table']!=t and l.get('source_distinct',0)>=3 and l['matched_distinct']/l['source_distinct']>=.9]
        if k in {'record_id','identifier','unknown','service_code','business_identifier'} and len(links)==1 and p.get('duplicate_count',0)>0:
            l=links[0]
            # Same normalized identifier label supplies directional corroboration.
            if words(c)==words(l['target_column']):
                new='reference_id';detail='Repeated source values and matching identifier metadata support a reference to a unique target; unmatched values and relationship require review.'
        b=p.get('semantic_value_profile',{}); n=b.get('sample_count',0)
        if k in {'unknown','identifier','boolean_flag'} and tokens(c)&{'indicator','ind','flag','boolean','bool','is','has'} and n>=5 and b.get('boolean_states')==2 and b.get('boolean',0)/n>=.95:
            new='boolean_flag'; detail='Indicator metadata and both conventional Boolean states are observed; nonmatching values remain a quality issue.'
        if new and new!=k:
            row['evidence_role_original']={x:row.get(x) for x in ('semantic_type','supporting_evidence','confidence','contradictory_evidence')}
            row.update(semantic_type=new,semantic_category=TYPES[new].category,semantic_path=list(dict.fromkeys([TYPES[new].category,new])),semantic_verified=False,subtype_status='provisional',classification_resolution='provisional',confidence=None,supporting_evidence=[],explanation=detail,review_required=True)
            row['review_dimensions']=sorted(set(row.get('review_dimensions') or [])|{'semantic'}|({'relationship'} if new=='reference_id' else {'format'}))
    return rows
