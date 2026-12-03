"""DataLens decision policy: evidence-based classification triage, not use authorization.
Uses the supplied semantic confidence and retains privacy/quality findings. No dataset-specific
field labels or target automatic-coverage quotas. Thresholds are provisional heuristics.
"""
from collections import defaultdict
from math import isfinite
from .context import domain_mentions, DOMAIN_ANCHORS, words, tokens

FAMILIES = {'field_metadata':'metadata','observed_values':'value_pattern',
            'candidate_relationship':'relationship','validation':'value_pattern'}
SOURCE_FAMILIES = {'column_name':'metadata','semantic_similarity':'metadata',
                   'taxonomy_alias':'metadata','v17_name_metadata':'metadata',
                   'v17_workforce_metadata':'metadata','table_purpose':'table_context',
                   'v17_person_context':'table_context','local_detector':'value_pattern',
                   'presidio':'value_pattern','profiling':'value_pattern',
                   'aggregate_profile':'value_pattern','format_validation':'value_pattern',
                   'v17_name_values':'value_pattern','v17_workforce_values':'value_pattern',
                   'named_entity':'value_pattern'}
KEYS = {'identifier','record_id','reference_id'}
FORMATS = {'email_address','date','phone_number','saudi_national_id','saudi_residency_id','saudi_iban'}
CHECKSUM = {'saudi_national_id','saudi_residency_id','saudi_iban'}
NUMERIC = {'salary','financial_amount','transaction_amount','payment_amount','price','tax_amount','count','session_count','clinical_measurement','duration_minutes','duration_milliseconds','weight_kg'}
UNKNOWN = {'unknown','unknown_field',None,''}


def family_strength(row):
    strengths = {}
    for item in row.get('supporting_evidence') or []:
        family = SOURCE_FAMILIES.get(item.get('source'), FAMILIES.get(item.get('family'),item.get('family')))
        w = item.get('weight',0)
        if family and isinstance(w,(int,float)) and isfinite(w) and w >= .15:
            strengths[family] = max(strengths.get(family,0), min(1.,w))
    return strengths


def conflict(row):
    kind=row.get('semantic_type')
    return bool(row.get('contradictory_evidence')) or any(
        old.get('semantic_type')==kind and old.get('contradictory_evidence')
        for old in (row.get('datalens_original_classification') or {},row.get('reasoning_original') or {}))


def profile_fit(row,p):
    """Return observed format agreement if known. No inference from absent counters."""
    kind=row.get('semantic_type'); n=p.get('sample_count',0) or 0
    if not n: return None
    semantic=p.get('semantic_value_profile') or {}
    if semantic.get('sample_count')==n:
        if kind in NUMERIC:
            hits=semantic['nonnegative_integer'] if kind in {'count','session_count'} else semantic['numeric']-semantic['negative'] if kind in {'duration_milliseconds','duration_minutes','weight_kg'} else semantic['numeric']
            return min(1.,hits/n)
        if kind=='boolean_flag': return min(1.,semantic['boolean']/n)
    if kind in NUMERIC and 'numeric' in (p.get('value_indicators') or {}):
        hits=p['value_indicators']['numeric']
        if kind in {'duration_milliseconds','duration_minutes','count','session_count'}:
            hits=max(0,hits-p['value_indicators'].get('negative',0))
        return min(1.,hits/n)
    if kind=='currency_code' and 'currency' in (p.get('value_indicators') or {}):
        return min(1.,p['value_indicators']['currency']/n)
    if kind=='boolean_flag' and 'boolean_conventional' in (p.get('value_indicators') or {}):
        return min(1.,p['value_indicators']['boolean_conventional']/n) if p.get('distinct_count',0)<=2 else 0.
    if kind not in FORMATS: return None
    local=(p.get('local_detection') or {}).get(kind,{})
    if 'structural' in local:
        count=local.get('format_valid',local['structural'])
        if kind in CHECKSUM: count=min(count,local.get('checksum_valid',0))
        return min(1.,count/n)
    if kind=='date' and 'date_formats' in p:
        return min(1.,sum(p['date_formats'].values())/n)
    # Absence of a detector hit is evidence only when this profile actually ran it.
    if 'local_detection' in p and kind in FORMATS: return 0.
    return None


def semantic_support(row,p):
    strengths=family_strength(row); kind=row.get('semantic_type'); n=p.get('sample_count',0) or 0
    fit=profile_fit(row,p)
    meta=strengths.get('metadata',0); values=strengths.get('value_pattern',0); context=strengths.get('table_context',0)
    score=(row.get('confidence_evidence') or {}).get('local_score',row.get('confidence') or 0)
    if kind in UNKNOWN or kind=='identifier' or conflict(row) or (fit is not None and fit<.75):
        return 'weak',strengths,fit
    if kind in KEYS:
        # Distinct value overlap does not prove a declared or intended key.
        strong=bool(row.get('semantic_verified') and strengths.get('relationship',0)>=.15 and score>=.70 and n>=5)
    else:
        # Established types need corroboration; provisional types require explicit
        # contextual + observed support, or an exact high-weight alias and observed values.
        contextual=meta>=.25 and values>=.20 and context>=.20
        specific=meta>=.80 and values>=.20 and score>=.70 and (fit is not None or any(e.get('source') in {'v17_workforce_values','v17_name_values'} for e in row.get('supporting_evidence') or []))
        # Generic numeric storage is not enough by itself to confirm business meaning.
        if kind in NUMERIC:
            specific=False
        strong=n>=5 and (fit is None or fit>=.90) and (
            (row.get('semantic_verified') and len(strengths)>=2 and meta>=.15 and values>=.15 and score>=.70)
            or contextual and score>=.70 or specific)
        # Highly diagnostic measured formats can establish meaning without a readable header.
        # Privacy, domain and key decisions still run separately.
        if row.get('confidence_evidence') and kind in FORMATS|{'currency_code'} and kind not in CHECKSUM:
            strong = strong or (n>=20 and fit is not None and fit>=.95 and values>=.75 and score>=.65)
    fusion=row.get('confidence_evidence') or {}
    if row.get('v05_recovery_original') or fusion.get('hypothesis_support',0)>0 and not row.get('semantic_verified'):
        strong=False  # provisional recovery / model suggestion never authorizes automatic classification
    if fusion.get('rival_support',0)>0 and fusion.get('margin',0)<.14:
        strong=False  # unresolved competing meanings must not be automatically accepted
    return ('strong' if strong else 'limited'),strengths,fit


def privacy_resolved(row,semantic):
    personal=row.get('personal_data'); link=row.get('personal_linkage'); role=row.get('privacy_role','') or ''
    if personal not in {'yes','no'} or row.get('sensitivity') not in {'internal','confidential','restricted','public'} or link in {None,'uncertain',''} or role.startswith('unresolved'):
        return False
    if personal=='no': return link=='none' and ('privacy' not in (row.get('review_dimensions') or []) or role=='organizational_contact' and semantic=='strong')
    if row.get('sensitivity') not in {'confidential','restricted'}: return False
    if link=='direct': return semantic=='strong' and role in {'direct_identifier','direct_personal','personal_contact'}
    if link=='linked':
        ev=row.get('personal_linkage_evidence') or {}; method=ev.get('method')
        if method=='same_record_person_context':
            return bool(ev.get('person_name_fields') and ev.get('anchor_column') and ev.get('source_rows',0)>=3 and ev.get('source_rows')==ev.get('matched_source_rows')==ev.get('distinct_anchor_values'))
        if method=='measured_subject_path':
            complete=ev.get('source_rows',0)>0 and ev.get('source_rows')==ev.get('matched_source_rows')
            # Preserve an upstream resolved subject-scope decision only with complete coverage.
            return bool(complete and semantic=='strong' and 'privacy' not in (row.get('review_dimensions') or []))
        # Existing resolved linkage without an outstanding privacy review is preserved.
        return 'privacy' not in (row.get('review_dimensions') or []) and bool(ev.get('relationship_ids'))
    return False


def domain_resolved(row,peers,states):
    domain=row.get('data_domain'); method=row.get('domain_resolution')
    if domain in UNKNOWN or method=='conflicting_domain_evidence': return False
    if 'domain' not in (row.get('review_dimensions') or []): return True
    if domain not in domain_mentions(row['table_name']): return False
    # Table metadata plus at least two strongly understood fields of the same domain,
    # at least one with a domain-specific semantic anchor. No new domain is assigned.
    supported=[r for r in peers if r.get('data_domain')==domain and states[id(r)][0]=='strong']
    return len(supported)>=2 and any(DOMAIN_ANCHORS.get(r.get('semantic_type'))==domain for r in supported)


# Exact semantic meaning is separate from representation and database key role.
# Conservative general policy: no benchmark field names or learned answer mapping.
GENERIC_TEMPORAL_HEADERS = {words(x) for x in ('date','datetime','date time','timestamp','تاريخ','وقت','تاريخ ووقت')}
GENERIC_ID_MARKERS = {'id','identifier','معرف','المعرف','مفتاح'}
GENERIC_REFERENCE_MARKERS = GENERIC_ID_MARKERS | {'ref','reference','مرجع'}


def exact_semantic_gap(kind, column):
    """Return the reason for a broad semantic claim requiring subtype verification.
    This does not change the label, score, key role or legal classification.
    """
    label=words(column or '')
    ts=tokens(column or '')
    if kind=='date' and label not in GENERIC_TEMPORAL_HEADERS:
        return 'Temporal format confirms a date representation, not the specific event or date subtype; confirm exact meaning.'
    if kind=='record_id' and not ts & GENERIC_ID_MARKERS:
        return 'A primary-key or unique-record role does not prove the exact business identifier type; confirm meaning.'
    if kind=='reference_id' and not ts & GENERIC_REFERENCE_MARKERS:
        return 'A reference relationship does not prove the exact business identifier type; confirm meaning.'
    return ''


def decide(rows,profiles):
    groups=defaultdict(list); states={}
    for r in rows:
        groups[r['table_name']].append(r)
        states[id(r)]=semantic_support(r,profiles.get(r['table_name'],{}).get(r['column_name'],{}))
    for r in rows:
        semantic,strengths,fit=states[id(r)]
        prior=set(r.get('review_dimensions') or []); dims=set(prior); hard=[]; soft=[]
        r['decision_previous']={k:r.get(k) for k in ('review_required','review_priority','review_priority_reason','review_dimensions','confidence','semantic_verified')}
        r['independent_evidence_families']=len(strengths) if r.get('semantic_type') not in UNKNOWN else 0
        if semantic=='strong': dims.discard('semantic')
        elif semantic=='weak': dims.add('semantic'); hard.append('Meaning is unresolved or conflicting with observed evidence.')
        else: dims.add('semantic'); soft.append('Meaning is plausible but lacks sufficient corroborating evidence.')
        if conflict(r): hard.append('Conflicting classification evidence must be resolved.')
        if privacy_resolved(r,semantic): dims.discard('privacy')
        else: dims.add('privacy'); hard.append('Confirm personal-data classification or person linkage; current evidence is insufficient.')
        if domain_resolved(r,groups[r['table_name']],states): dims.discard('domain')
        else:
            dims.add('domain')
            (hard if r.get('data_domain') in UNKNOWN or r.get('domain_resolution')=='conflicting_domain_evidence' else soft).append('Confirm the business domain; assignment lacks sufficient contextual support.')
        if 'format' in dims:
            # A small number of malformed records is quality, not necessarily meaning.
            # Keep a significant or unmeasured validation failure in classification review.
            if semantic=='strong' and fit is not None and fit>=.90: dims.discard('format')
            else: soft.append('Verify format or identifier validation before accepting the classification.')
        if r.get('semantic_type') in KEYS and semantic!='strong':
            dims.add('relationship'); soft.append('Confirm identifier or reference role; value overlap alone is not a declared key.')
        for d in sorted(dims-{'semantic','privacy','domain','format'}):
            hard.append('Confirm '+d.replace('_',' ')+'; this review dimension remains unresolved.')
        scope_gap=exact_semantic_gap(r.get('semantic_type'),r.get('column_name'))
        if scope_gap:
            dims.add('semantic'); soft.append(scope_gap)
        priority='required' if hard else 'recommended' if soft else 'automatic'
        reasons=hard+soft
        r['review_priority']=priority; r['review_required']=priority!='automatic'; r['review_dimensions']=sorted(dims)
        r['review_priority_reason']=' '.join(reasons) if reasons else 'Classification supported by corroborating evidence; no classification review needed. Use remains subject to privacy and quality requirements.'
        r['decision_evidence']={'semantic_support':semantic,'family_max_weights':strengths,'observed_pattern_match':fit,'policy':'datalens_decision_v2','exact_semantic_gap':scope_gap,'confidence_basis': 'dynamic evidence fusion, not calibrated probability' if r.get('confidence_evidence') else 'original engine heuristic, not calibrated probability'}
        r['usage_review_required']=r.get('personal_data')!='no' or r.get('sensitivity') not in {'public','internal'}
        p=profiles.get(r['table_name'],{}).get(r['column_name'],{})
        r['quality_review_required']=bool(r.get('data_quality_warnings') or 'format' in prior or (fit is not None and fit<1) or p.get('non_null_count',0)<p.get('total_count',0))
        # Do not overwrite calculated confidence, semantic_verified, privacy fields or quality warnings.
    return rows
