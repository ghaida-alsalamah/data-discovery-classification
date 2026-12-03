"""Provisional PDPL/NDMO decision support. Not legal approval or a disclosure permit.
Separate from semantic score and legacy UI fields. No benchmark labels or raw values.
"""
from collections import defaultdict
import re

DIRECT = {'person_name','saudi_national_id','saudi_residency_id','national_id','passport_number','ssn','phone_number','email_address','saudi_iban','iban','bank_account_number','credit_card_number','personal_address','vehicle_plate'}
HEALTH = {'clinical_code','clinical_measurement','blood_type','medical_diagnosis','diagnosis','medical_history','health_condition','health_service','injury','health_record'}
SENSITIVE = HEALTH | {'ethnicity','racial_origin','ethnic_origin','religion','religious_belief','political_belief','intellectual_belief','criminal_record','security_record','biometric_identifier','genetic_data','unknown_parentage'}
AMBIGUOUS = {'nationality','country','location','latitude','longitude','free_text','unknown','identifier','display_label'}
KEYS = {'record_id','reference_id','identifier','business_identifier'}
LEVELS = {'high':'Top Secret','medium':'Secret','low':'Restricted','none':'Public'}
PDPL_REF = 'PDPL Article 1(4), 1(11); Implementing Regulation Article 1(7)-(8)'
NDMO_REF = 'National Data Classification Policy sections 1.3-1.5; NDMO DC.3.2-DC.3.3'

def classify(rows, relationships=None, checks=None, *, impact_assessments=None, synthetic_dev=False, inferred_person_links=None):
    """Mutate only new governance fields. impact_assessments keyed by (table, column).
    Each assessment needs impact, basis; public also requires release_checked=True.
    synthetic_dev is an explicit benchmark-only low-impact assumption, never default.
    """
    relationships=relationships or {}; checks=checks or {}; impact_assessments=impact_assessments or {}
    tables=defaultdict(list)
    for r in rows: tables[r['table_name']].append(r)
    anchors={}
    for t, peers in tables.items():
        # A bank account or organizational phone alone does not establish a natural-person subject.
        ids=[r['column_name'] for r in peers if r.get('semantic_type') in {'person_name','saudi_national_id','saudi_residency_id','national_id','passport_number','ssn'} and r.get('personal_data')=='yes' and r.get('personal_linkage')=='direct' and float(r.get('confidence') or 0)>0]
        ids += [r['column_name'] for r in peers if r.get('governance_content_evidence',{}).get('direct_name_candidate') and r['column_name'] not in ids]
        if ids: anchors[t]={'anchor_table':t,'anchor_columns':ids,'relationship_ids':[]}
    paths=dict(anchors)
    edges=relationships.get('edges',[])
    # Only measured declared child -> parent paths. Never propagate from a child to all parent rows.
    for _ in range(len(tables)):
        changed=False
        for e in edges:
            s,t=e.get('source'),e.get('target'); c=checks.get(e.get('id'),{}); info=e.get('data',{})
            if s in tables and s not in paths and t in paths and info.get('kind')=='declared' and c.get('status')=='passed' and c.get('examined_count',0)>0 and c.get('orphan_count')==0:
                paths[s]={**paths[t],'relationship_ids':[e['id']]+paths[t]['relationship_ids']}; changed=True
        if not changed: break
    inferred_person_links=inferred_person_links or []
    # Only forward, unique matches to an existing direct anchor; not a declared relationship.
    by_source=defaultdict(list)
    for e in inferred_person_links:
        if e.get('status')=='inferred_requires_review' and e.get('coverage',0)>=.90 and e.get('matched_distinct',0)>=5 and e.get('target_table') in anchors:
            by_source[e['source_table']].append(e)
    for t, candidates in by_source.items():
        targets={e['target_table'] for e in candidates}
        if t in tables and t not in paths and len(targets)==1:
            paths[t]={**anchors[next(iter(targets))], 'inferred_links':candidates}
    for r in rows:
        t=r['table_name']; col=r['column_name']; kind=r.get('semantic_type','unknown'); link=r.get('personal_linkage'); personal=r.get('personal_data'); role=r.get('privacy_role'); path=paths.get(t); reasons=[]
        ev=r.get('governance_content_evidence',{}); org=(role=='organizational_contact' and personal=='no' and link=='none') or (ev.get('institutional_contact_candidate') and not (personal=='yes' and link=='direct'))
        direct=(kind in DIRECT and personal=='yes' and link=='direct') or bool(ev.get('direct_name_candidate'))
        linked=personal=='yes' and link=='linked'
        if (kind in SENSITIVE or ev.get('health_evidence')) and (direct or linked or path or personal=='yes') and not org:
            pdpl='sensitive_personal'; basis='P5: Identifiable subject and sensitive content evidence.'; reasons.append('Specialist review of sensitive-data handling and context.')
        elif direct:
            pdpl='personal_direct'; basis='P1: Existing direct person identifier evidence and semantic type.'
        elif org:
            pdpl='not_personal'; basis='P6: Existing organizational-contact evidence.'
        elif linked or path:
            pdpl='personal_indirect'; basis='P3/P4: Existing person linkage or same-record/verified declared path to an identifiable subject.'
            if path and not linked: reasons.append('Subject-level linkage inferred from table context; confirm field scope.')
        elif personal=='no' and link=='none' and kind not in AMBIGUOUS and kind not in SENSITIVE:
            pdpl='not_personal'; basis='P6: Existing non-personal evidence; no verified person path in the scanned asset.'
            if kind in KEYS: reasons.append('Confirm whether external datasets can link this key to an individual.')
        else:
            pdpl='review_required'; basis='Unresolved identity linkage or semantic evidence; no legal class forced.'; reasons.append('Confirm identifiability or sensitive content.')
        if path and path.get('inferred_links'): reasons.append('Provisional person linkage from a bounded full key comparison; confirm join semantics and unmatched records.')
        if ev.get('institutional_contact_candidate') or ev.get('direct_name_candidate'): reasons.append('Confirm candidate based on local metadata and value evidence.')
        if kind in AMBIGUOUS or 'privacy' in (r.get('review_dimensions') or []) or str(role or '').startswith('unresolved'): reasons.append('Ambiguous meaning or unresolved privacy evidence.')
        # This is a risk flag, not a sensitive-data classification. Health context
        # alone cannot establish what a field contains.
        health_context = r.get('data_domain')=='healthcare' or bool(set(re.findall(r'[^\W_]+',t.lower())) & {'patient','patients','clinical','clinic','clinics','medical','healthcare','laboratory','مرضى','مريض','عيادة','مختبر'})
        possible_sensitive = kind in SENSITIVE or bool(ev.get('health_evidence')) or ((health_context or ev.get('health_context')) and not org and kind not in DIRECT)
        if possible_sensitive and pdpl!='sensitive_personal': reasons.append('Possible health or other statutory sensitive content; verify before use.')
        if kind in SENSITIVE and pdpl!='sensitive_personal': reasons.append('Confirm whether sensitive content identifies an individual.')
        a=impact_assessments.get((t,col),{}); impact=a.get('impact'); basis_impact=a.get('basis'); ndmo='review_required'; ndmo_basis='N6: No documented impact assessment; interim handling Restricted.'
        if impact in LEVELS and isinstance(basis_impact,str) and basis_impact.strip():
            if impact=='none' and (a.get('release_checked') is not True or pdpl!='not_personal' or reasons):
                reasons.append('Public release needs explicit clearance and resolved privacy; do not downgrade.')
            else:
                ndmo=LEVELS[impact]; ndmo_basis='Documented operator impact assessment: '+basis_impact
        elif synthetic_dev and pdpl in {'personal_direct','personal_indirect','sensitive_personal'}:
            ndmo='Restricted'; ndmo_basis='DEV assumption only: low disclosure impact for individual data (N1–N4); not a general legal rule.'
        elif synthetic_dev and org:
            ndmo='Public'; ndmo_basis='DEV assumption only: organizational contact is publicly available and no release barrier (N5/A5).'
        if ndmo=='review_required': reasons.append('Entity impact assessment and classification reviewer needed.')
        r.update(pdpl_category=pdpl,pdpl_basis=basis,pdpl_reference=PDPL_REF,ndmo_level=ndmo,ndmo_basis=ndmo_basis,ndmo_reference=NDMO_REF,ndmo_handling_level='Restricted' if ndmo=='review_required' else ndmo,governance_review_required=bool(reasons),governance_review_reasons=list(dict.fromkeys(reasons)),governance_status='provisional',governance_scope='synthetic_dev' if synthetic_dev else 'operational_candidate',governance_linkage_evidence=path,governance_disclosure_authorized=False, governance_usage_review_required=True, governance_possible_sensitive=possible_sensitive)
    return rows
