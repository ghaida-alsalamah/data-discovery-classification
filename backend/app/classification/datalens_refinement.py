"""Conservative DataLens extensions; never infer declared constraints or edit source data."""
import math
import re
from collections import defaultdict
from .taxonomy import TYPES
from .context import words


def numeric(value):
    if isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(str(value).strip().replace(',', '')))
    except (ValueError, TypeError, OverflowError):
        return False


def ratio(values, check):
    return sum(check(v) for v in values) / max(1, len(values))


def propose(row, kind, detail, *, uncertain=False):
    old = row['semantic_type']
    # A corroborating rule must not erase a stronger existing classification.
    if old == kind and row.get('semantic_verified') and not row.get('contradictory_evidence'):
        row.setdefault('supporting_evidence', []).append({'source':'datalens_context_rule','family':'catalog_evidence','weight':0,'detail':detail})
        return
    row['datalens_original_classification'] = {k: row.get(k) for k in ('semantic_type','confidence','semantic_verified','supporting_evidence','review_required','contradictory_evidence')}
    category = TYPES[kind].category
    row.update(semantic_type=kind, semantic_category=category, semantic_path=list(dict.fromkeys([category, kind])),
               semantic_verified=False, subtype_status='provisional', classification_resolution='provisional',
               explanation=detail, confidence=row.get('confidence') if old == kind else None,
               review_required=True)
    row['review_dimensions'] = sorted(set(row.get('review_dimensions', [])) | {'semantic'} | ({'privacy'} if uncertain else set()))
    row['supporting_evidence'] = [{'source':'datalens_context_rule','family':'catalog_evidence','weight':0,'detail':detail}]
    if uncertain:
        row.update(personal_data='uncertain', personal_linkage='uncertain', privacy_role='unresolved', sensitivity='undetermined',
                   personal_linkage_evidence={'method':'review_required','relationship_ids':[]})


def refine(rows, schema, samples):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row['table_name']].append(row)
    for table in schema['tables']:
        t = table['name']
        context = set(words(t).split())
        fields = grouped[t]
        person = bool(context & {'people','person','persons','employee','employees','staff','patient','patients','customer','customers','users','crew','drivers'}) or any(r.get('personal_linkage')=='direct' and r['semantic_type']=='email_address' for r in fields)
        activity = bool(context & {'activity','activities','usage','telemetry','events','logs','audit','sessions'})
        finance = bool(context & {'transactions','transaction','payments','payment','finance','ledger','billing','invoice','invoices','orders','sales'}) or any(r['semantic_type']=='currency_code' for r in fields)
        declared = set(table['primary_key']['constrained_columns'] or []) | {c for fk in table['foreign_keys'] for c in fk['constrained_columns']}
        for row in fields:
            c = row['column_name']; name = words(c, expand=False); tokens = set(name.split()); values = samples[t][c]
            if c in declared or len(values)<3 or row.get('personal_linkage')=='direct':
                continue
            normalized = {str(v).strip().casefold() for v in values}
            payment = {'paid','unpaid','pending','refunded','overdue','partially paid','failed','cancelled'}
            delivery = {'delivered','in transit','pending','returned','cancelled','dispatched','failed','shipped','out for delivery'}
            if name in {'flag','status','state','p st','payment status'} and normalized <= payment and normalized & {'paid','unpaid','refunded','overdue','partially paid'}:
                propose(row,'payment_status','Observed payment-state vocabulary supports payment status rather than a Boolean.')
            elif name in {'flag','status','state','delivery status'} and normalized <= delivery and normalized & {'delivered','in transit','returned','dispatched','shipped','out for delivery'}:
                propose(row,'transaction_status','Observed delivery-state vocabulary supports a categorical operational status rather than a Boolean.')
            elif row['semantic_type']=='boolean_flag' and not normalized <= {'true','false','yes','no','y','n','0','1','0.0','1.0','t','f'}:
                propose(row,'unknown','Sample values contradict conventional Boolean representation; confirm field meaning.',uncertain=True)
            elif name in {'gross','net','disc','discount','net calc'} and finance and ratio(values,numeric)>=.85:
                propose(row,'financial_amount','Financial table context and numeric samples support a monetary amount; exact definition requires review.',uncertain=True)
            elif tokens & {'duration','elapsed','latency','runtime'} and tokens & {'ms','milliseconds','millisecond'} and ratio(values,numeric)>=.85:
                propose(row,'duration_milliseconds','Explicit millisecond unit in metadata and numeric samples; unit still requires review.')
            elif name in {'channel','access channel','event channel'} and activity and ratio(values,lambda v:isinstance(v,str) and bool(v.strip()))>=.85:
                propose(row,'activity_channel','Activity/log context and text values support an interaction channel, not necessarily sales.')
            elif row['semantic_type'] in {'unknown','identifier'}:
                if name in {'nm','name','full nm'} and person and ratio(values,lambda v:isinstance(v,str) and 2<=len(v.strip())<=80 and all(x.isalnum() or x in " .'-" for x in v))>=.85:
                    propose(row,'person_name','Name abbreviation, person-table context and name-shaped text; identity not independently verified.',uncertain=True)
                elif name in {'ctry','country','country cd','country code'} and ratio(values,lambda v:isinstance(v,str) and 2<=len(v.strip())<=60 and all(x.isalpha() or x in " .'-" for x in v))>=.85:
                    propose(row,'country','Country metadata and compatible text; geographic membership not independently verified.',uncertain=person)
                elif tokens & {'amt','amount'} and finance and ratio(values,numeric)>=.85:
                    propose(row,'financial_amount','Amount metadata, financial context and mostly numeric or numeric-text samples.',uncertain=True)
    return rows


def relationship_candidates(connection, schema, profiles, limit=10000):
    """Full distinct-key comparison on bounded columns; candidates only, no raw values returned."""
    from sqlalchemy import MetaData, Table, select, distinct
    metadata=MetaData(); targets=[]; sources=[]; cache={}
    def key_name(c):
        return set(words(c,expand=False).split())
    def key_like(c):
        return bool(key_name(c)&{'id','ref','key','code','cd','no','identifier','number','actor'})
    def values(t,c):
        k=(t,c)
        if k not in cache:
            table=Table(t,metadata,autoload_with=connection,resolve_fks=False) if t not in metadata.tables else metadata.tables[t]
            col=table.c[c]
            cache[k]=set(connection.scalars(select(distinct(col)).where(col.is_not(None)).limit(limit+1)))
        return cache[k]
    for table in schema['tables']:
        t=table['name']
        for col in table['columns']:
            c=col['name']; p=profiles[t][c]; n=p['non_null_count']; d=p['distinct_count']
            if not 3<=d<=limit or len(sources)>=100: continue
            sources.append((t,c,d))
            if key_like(c) and n==table['record_count'] and d/n>=.95: targets.append((t,c,d,d==n))
    result=[]
    for t,c,d in sources:
        for u,k,e,is_unique in targets:
            if (t,c)==(u,k): continue
            # Same key label, or explicit reference-like metadata on both sides.
            if not key_like(c) and not (key_name(c)&{'who','asset','src','dst','obj','link','hub','up','parent','base','origin','destination'}): continue
            a,b=values(t,c),values(u,k)
            if not a or len(a)>limit or len(b)>limit: continue
            overlap=len(a&b); coverage=overlap/len(a)
            if overlap>=3 and coverage>=.80 and (words(c,expand=False)==words(k,expand=False) or overlap>=5 or key_like(c)):
                result.append({'source_table':t,'source_column':c,'target_table':u,'target_column':k,'matched_distinct':overlap,'source_distinct':len(a),'coverage':round(coverage,4),'status':'candidate_requires_review','target_unique':is_unique})
    return sorted(result,key=lambda x:(-x['coverage'],x['source_table'],x['source_column'],x['target_table'],x['target_column']))[:100]
