"""Independent sample corroboration and review triage; scores are not calibrated probabilities."""
import re
from datetime import datetime, date
from .datalens_refinement import numeric
from .taxonomy import TYPES
from .context import words

BOOL={'true','false','yes','no','y','n','0','1','0.0','1.0','t','f'}
PAY={'paid','unpaid','pending','refunded','overdue','partially paid','failed','cancelled'}
OPS={'delivered','in transit','pending','returned','cancelled','dispatched','failed','shipped','out for delivery'}
CURRENCIES=set('SAR AED USD EUR GBP JPY KWD BHD OMR QAR EGP INR CAD AUD CHF CNY SGD ZAR HKD NZD JOD'.split())
def date_like(v):
    if isinstance(v,(date,datetime)): return True
    s=str(v).strip()
    if not re.match(r'^\d{4}-\d{2}-\d{2}',s): return False
    try: datetime.fromisoformat(s.replace('Z','+00:00')); return True
    except ValueError: return False

def improve(rows, samples, candidates):
    targets={(r['target_table'],r['target_column']) for r in candidates if r['target_unique'] and r['matched_distinct']==r['source_distinct']}
    sources={(r['source_table'],r['source_column']) for r in candidates if r['target_unique'] and r['matched_distinct']==r['source_distinct']}
    for row in rows:
        t,c=row['table_name'],row['column_name']; name=words(c,expand=False); k=row['semantic_type']; vals=samples[t][c]; n=len(vals)
        norm={str(v).strip().casefold() for v in vals}; distinct=len(norm)
        dims=set(row.get('review_dimensions') or [])
        old_score=row.get('confidence') or 0
        row['v14_confidence']=old_score
        evidence=[]; new=k; strong=False
        def match(fn): return sum(bool(fn(v)) for v in vals)/max(n,1)
        if n>=5 and not row.get('contradictory_evidence') and not (row.get('datalens_original_classification') or {}).get('contradictory_evidence'):
            if k=='currency_code' and name in {'cur','ccy','currency','currency code'} and match(lambda v:str(v).strip().upper() in CURRENCIES)==1:
                evidence=['Currency metadata matches recognized currency codes.']; strong=True
            elif k=='date' and name in {'dt','date','timestamp','ts','d0','event date'} and match(date_like)==1:
                evidence=['Date metadata and every sampled value parse as a calendar date.']; strong=True
            elif k=='email_address' and name in {'email','email address','work email','cx','contact x','contact email'} and match(lambda v:re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',str(v)))==1:
                evidence=['All sampled values match email syntax; address ownership is not verified.']; strong=True
            elif k in {'payment_status','transaction_status'} and distinct>=2 and ((norm<=PAY and norm&{'paid','unpaid','refunded','overdue'}) or (norm<=OPS and norm&{'delivered','shipped','dispatched','in transit'})):
                evidence=['Metadata and observed categorical status vocabulary agree.']; strong=True
            elif k=='boolean_flag' and distinct>=2 and norm<=BOOL:
                evidence=['Metadata and observed Boolean representations agree.']; strong=True
            elif k=='duration_milliseconds' and name.endswith(' ms') and match(lambda v:numeric(v) and float(str(v).replace(',',''))>=0)==1:
                evidence=['Explicit unit and nonnegative numeric sample values agree.']; strong=True
            elif k in {'unknown','identifier','record_id'} and (t,c) in sources:
                new='reference_id'; evidence=['All distinct source values overlap a unique candidate target; relationship is not declared.']
            elif k in {'unknown','identifier'} and (t,c) in targets and distinct==n:
                new='record_id'; evidence=['Sample uniqueness and incoming candidate relationship support a record identifier; primary key is not declared.']
        if evidence:
            row['semantic_type']=new; row['semantic_category']=TYPES[new].category; row['semantic_path']=list(dict.fromkeys([TYPES[new].category,new]))
            if new!=k:
                row['v15_original']={"semantic_type":k,"confidence":row.get('confidence'),"supporting_evidence":row.get('supporting_evidence') or []}
            row['supporting_evidence']=(list(row.get('supporting_evidence') or []) if new==k else [])+[{'source':'v15_sample_corroboration','family':'observed_values' if strong else 'candidate_relationship','weight':0.0,'detail':evidence[0]}]
            if new != k: row['confidence']=None  # final fusion computes the score
            if strong:
                dims.discard('semantic')
                row['semantic_verified']=True
                row['subtype_status']='identified'
                row['classification_resolution']='identified'
            else:
                dims.add('semantic')
                row['semantic_verified']=False
            row['explanation']=evidence[0]
        if row['semantic_type']=='unknown' or row.get('personal_data')=='uncertain' or row.get('personal_linkage')=='uncertain' or row.get('sensitivity')=='undetermined' or row.get('contradictory_evidence') or 'privacy' in dims:
            level='required'
        elif dims or (row.get('review_required') and not strong) or (row.get('confidence') or 0)<.80 or row.get('data_quality_warnings'):
            level='recommended'
        else: level='automatic'
        row['review_dimensions']=sorted(dims)
        row['review_priority']=level
        row['review_priority_reason'] = ('Unresolved meaning, privacy or conflicting evidence.' if level=='required' else 'Provisional classification, limited evidence or other review dimensions.' if level=='recommended' else 'Corroborated classification; not an authorization to use data.')
        # Retain the existing conservative flag for downstream opportunity/privacy guards.
    return rows
