import pytest
from backend.app.classification.datalens_decision import decide, family_strength
from backend.app.intelligence.domains import restrictions


def ev(source,family,weight):
    return dict(source=source,family=family,weight=weight,detail='fixture')


def row(kind='email_address',table='Customers',col='contact',**kw):
    r=dict(table_name=table,column_name=col,semantic_type=kind,confidence=.96,semantic_verified=True,
        supporting_evidence=[ev('column_name','metadata',.83),ev('local_detector','value_pattern',.92)],
        contradictory_evidence=[],review_dimensions=['privacy'],review_required=True,review_priority='required',
        personal_data='yes',personal_linkage='direct',privacy_role='direct_identifier',sensitivity='confidential',
        data_domain='customer',domain_resolution='field_semantics_or_metadata')
    r.update(kw); return r


def run(r,p=None):
    decide([r],{r['table_name']:{r['column_name']:p or {'sample_count':40}}});return r


def formats(kind,valid=39,n=40):
    return {'sample_count':n,'total_count':n,'non_null_count':n,'local_detection':{kind:{'structural':valid,'format_valid':valid}}}


def linkage():
    return dict(method='same_record_person_context',anchor_column='id',person_name_fields=['name'],source_rows=40,matched_source_rows=40,distinct_anchor_values=40)


def test_clear_email_automatic_with_quality_issue_and_privacy_preserved():
    r=run(row(data_quality_warnings=['one value not recognized']),formats('email_address'))
    assert r['review_priority']=='automatic' and not r['review_required'] and r['quality_review_required']
    assert r['usage_review_required'] and r['sensitivity']=='confidential' and r['confidence']==.96
    assert restrictions([r])['personal_data_present_or_uncertain']


def test_shared_contact_uncertainty_is_not_removed():
    r=run(row(privacy_role='unresolved_shared_contact'),formats('email_address'))
    assert r['review_priority']=='required' and 'privacy' in r['review_dimensions']


def test_most_values_incompatible():
    r=run(row(),formats('email_address',5))
    assert r['review_priority']=='required'


def test_no_hits_is_not_unknown_format_agreement():
    r=run(row(),{'sample_count':40,'local_detection':{}})
    assert r['review_priority']=='required'


def test_explicit_conflict_always_blocks():
    r=run(row(contradictory_evidence=[{'detail':'metadata vs content'}]),formats('email_address',40))
    assert r['review_priority']=='required' and 'Conflicting' in r['review_priority_reason']


def test_metadata_duplicates_do_not_increase_support():
    r=row(supporting_evidence=[ev('column_name','metadata',.83),ev('taxonomy_alias','field_metadata',.25),ev('semantic_similarity','named_entity',.4)])
    assert family_strength(r)=={'metadata':.83}
    assert run(r,formats('email_address',40))['review_priority']!='automatic'


def test_synthetic_name_intended_type_not_usage_authorization():
    r=row('person_name',table='Patients',confidence=.70,semantic_verified=False,review_dimensions=['semantic','privacy'],supporting_evidence=[ev('v17_name_metadata','field_metadata',.25),ev('v17_person_context','table_context',.20),ev('v17_name_values','value_pattern',.20)])
    run(r); assert r['review_priority']=='automatic' and r['usage_review_required']
    assert not r['semantic_verified'] # original engine verification stays auditable


def test_person_linked_attribute_complete_and_restricted():
    r=row('salary',table='Staff',confidence=.84,semantic_verified=False,personal_linkage='linked',privacy_role='person_linked_attribute',sensitivity='restricted',data_domain='workforce',personal_linkage_evidence=linkage(),supporting_evidence=[ev('column_name','metadata',.83),ev('profiling','value_pattern',.25),ev('table_purpose','table_context',.20)])
    run(r); assert r['review_priority']=='automatic' and r['sensitivity']=='restricted' and r['usage_review_required']


def test_incomplete_linkage_requires_review():
    e=linkage();e['matched_source_rows']=39
    r=row('date',personal_linkage='linked',privacy_role='person_linked_attribute',personal_linkage_evidence=e)
    assert run(r,formats('date',40))['review_priority']=='required'


def test_numeric_provisional_without_context_not_auto():
    r=row('salary',confidence=.84,semantic_verified=False,personal_linkage='linked',privacy_role='person_linked_attribute',personal_linkage_evidence=linkage())
    assert run(r)['review_priority']=='recommended'


def test_candidate_key_not_declared():
    r=row('reference_id',confidence=.65,semantic_verified=False,personal_data='no',personal_linkage='none',privacy_role='object_reference',sensitivity='internal',supporting_evidence=[ev('v16_context','candidate_relationship',0)])
    assert run(r)['review_priority']=='required' and 'relationship' in r['review_dimensions']


def test_unknown_domain_not_erased():
    r=run(row(data_domain='unknown'),formats('email_address',40))
    assert r['review_priority']=='required' and 'domain' in r['review_dimensions']


def test_unresolved_meaning_not_auto_even_high_score():
    assert run(row('unknown'))['review_priority']=='required'


def test_small_sample_not_auto():
    assert run(row(),formats('email_address',3,3))['review_priority']!='automatic'


def test_corroborated_domain_requires_anchor_and_peer():
    a=row('salary',table='Staff',col='pay',data_domain='workforce',review_dimensions=['domain'],personal_linkage='linked',privacy_role='person_linked_attribute',personal_linkage_evidence=linkage(),sensitivity='restricted')
    b=row('email_address',table='Staff',col='mail',data_domain='workforce',review_dimensions=['domain'])
    decide([a,b],{'Staff':{'pay':{'sample_count':40},'mail':formats('email_address',40)}})
    assert 'domain' not in a['review_dimensions'] and 'domain' not in b['review_dimensions']


def test_unknown_review_dimension_is_not_silently_discarded():
    r=run(row(review_dimensions=['custom_check']),formats('email_address',40))
    assert r['review_priority']=='required' and 'custom_check' in r['review_dimensions']


def test_identifier_checksum_failure_not_automatic():
    p=formats('saudi_iban',40);p['local_detection']['saudi_iban']['checksum_valid']=10
    assert run(row('saudi_iban'),p)['review_priority']=='required'


def test_numeric_contradiction_blocks_old_positive_evidence():
    r=row('salary',personal_linkage='linked',privacy_role='person_linked_attribute',personal_linkage_evidence=linkage())
    assert run(r,{'sample_count':40,'value_indicators':{'numeric':2}})['review_priority']=='required'


def test_explicit_nonpersonal_privacy_uncertainty_not_removed():
    r=row(personal_data='no',personal_linkage='none',privacy_role='non_personal',sensitivity='internal')
    assert run(r,formats('email_address',40))['review_priority']=='required'
