"""DataLens phase 1: reconcile semantic evidence, not privacy or review authorization.
All observations are local aggregates. Alias matching uses the existing shared taxonomy.
Do not interpret an evidence-family count as independent statistical observations.
"""
from collections import defaultdict
from copy import deepcopy
from .context import words, domain_mentions, DOMAIN_ANCHORS
from .taxonomy import TYPES

ALIASES = {k: {words(a) for a in v.aliases} for k,v in TYPES.items() if k != 'unknown'}
NUMERIC = {'salary','price','financial_amount','transaction_amount','payment_amount','tax_amount','count','session_count','duration_minutes','duration_milliseconds','clinical_measurement','weight_kg'}
FORMATS = {'email_address','date','currency_code','boolean_flag'}
GENERIC = {'unknown','identifier','unknown_field'}
FAMILY = {'field_metadata':'metadata','observed_values':'value_pattern','candidate_relationship':'relationship'}


def snapshot(rows):
    return {(r['table_name'],r['column_name']): deepcopy({k:r.get(k) for k in ('semantic_type','confidence','semantic_verified','supporting_evidence','contradictory_evidence','review_dimensions','alternative_candidates')}) for r in rows}


def conflict(row):
    return bool(row.get('contradictory_evidence'))


def evidence(source,family,weight,detail):
    return dict(source=source,family=family,weight=weight,detail=detail)


def observed(kind,p):
    n=p.get('sample_count',0) or 0
    if n<5: return 0,n
    vi=p.get('value_indicators') or {}
    if kind=='email_address': hits=(p.get('local_detection') or {}).get(kind,{}).get('format_valid',0)
    elif kind=='date': hits=sum((p.get('date_formats') or {}).values())
    elif kind=='currency_code': hits=vi.get('currency',0)
    elif kind=='boolean_flag':
        hits=vi.get('boolean_conventional',0) if p.get('distinct_count',0)<=2 else 0
    elif kind in NUMERIC: hits=vi.get('numeric',0)
    else: hits=0
    return min(hits,n),n


def reconcile(rows, profiles, *history):
    grouped=defaultdict(list)
    for r in rows: grouped[r['table_name']].append(r)
    for row in rows:
        t,c=row['table_name'],row['column_name']; key=(t,c); p=profiles.get(t,{}).get(c,{})
        kind=row.get('semantic_type'); label=words(c)
        exact={k for k,a in ALIASES.items() if label in a}
        # Only suggest a new meaning when the existing answer is unresolved, the alias is
        # unambiguous and its expected data pattern is actually observed. Numeric storage
        # alone does not establish salary, price, count, etc.
        if kind in GENERIC and not conflict(row) and not row.get('semantic_verified') and row.get('personal_linkage')!='direct' and len(exact)==1:
            candidate=next(iter(exact)); hits,n=observed(candidate,p)
            domain=DOMAIN_ANCHORS.get(candidate)
            peer_support=any(r is not row and r.get('semantic_verified') and DOMAIN_ANCHORS.get(r.get('semantic_type'))==domain for r in grouped[t]) if domain else False
            context=bool(domain and (domain in domain_mentions(t) or peer_support))
            if n>=5 and hits==n and (candidate in FORMATS or candidate in NUMERIC and context):
                row['reasoning_original']=snapshot([row])[key]
                kind=candidate; category=TYPES[kind].category
                row.update(semantic_type=kind,semantic_category=category,semantic_path=list(dict.fromkeys([category,kind])),semantic_verified=False,subtype_status='provisional',classification_resolution='provisional',review_required=True,review_priority='required',review_priority_reason='New contextual semantic suggestion; confirm unresolved review dimensions.')
                row['review_dimensions']=sorted(set(row.get('review_dimensions') or [])|{'semantic'})
                row['supporting_evidence']=[]
                # No confidence transfer from a different semantic type.
                row['confidence']=None
                row['explanation']='Taxonomy metadata and observed values support a provisional semantic suggestion.'
        items=list(row.get('supporting_evidence') or [])
        # Reuse only evidence for exactly the selected type, from stages with no recorded
        # contradiction. Never move an old confidence score to another interpretation.
        if kind not in GENERIC and not conflict(row):
            for stage in history:
                old=stage.get(key,{})
                if old.get('semantic_type')==kind and not conflict(old):
                    items.extend(e for e in old.get('supporting_evidence') or [] if e.get('weight',0)>0)
            hits,n=observed(kind,p)
            if kind in exact and len(exact)==1 and n>=5 and hits==n:
                items.append(evidence('taxonomy_alias','metadata',.25,'Field metadata matches an unambiguous existing taxonomy alias.'))
            if kind in FORMATS and n>=5 and hits==n:
                items.append(evidence('aggregate_profile','value_pattern',.25,f'{hits}/{n} inspected non-null values match the selected format.'))
            elif kind in NUMERIC and n>=5 and hits==n and kind in exact and len(exact)==1:
                items.append(evidence('aggregate_profile','value_pattern',.15,f'{hits}/{n} inspected non-null values use numeric storage; this supports representation, not business meaning alone.'))
                domain=DOMAIN_ANCHORS.get(kind)
                if domain and domain in domain_mentions(t):
                    items.append(evidence('table_purpose','table_context',.20,'Table metadata corroborates the semantic domain of the selected type.'))
        # Do not double count metadata vs metadata aliases, or the same value pattern
        # from multiple detectors. Evidence weights are heuristic, not probabilities.
        unique={}
        for item in items:
            marker=(item.get('source'),item.get('family'),item.get('detail'))
            if marker not in unique or item.get('weight',0)>unique[marker].get('weight',0): unique[marker]=item
        row['supporting_evidence']=list(unique.values())
        row['independent_evidence_families']=len({FAMILY.get(e.get('family'),e.get('family')) for e in unique.values() if e.get('family') and e.get('weight',0)>=.15}) if kind not in GENERIC else 0
    return rows
