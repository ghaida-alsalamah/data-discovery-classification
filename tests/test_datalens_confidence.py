from copy import deepcopy
from backend.app.classification.datalens_confidence import fuse
from backend.app.classification.datalens_decision import decide

def row(kind='email_address', col='opaque', **kw):
    r=dict(table_name='Records',column_name=col,semantic_type=kind,confidence=.99,semantic_verified=False,supporting_evidence=[],contradictory_evidence=[],review_dimensions=['semantic'],review_required=True,personal_data='yes',personal_linkage='direct',privacy_role='direct_identifier',sensitivity='confidential',data_domain='customer',domain_resolution='field_semantics_or_metadata')
    r.update(kw);return r

def ev(source,family,w):return dict(source=source,family=family,weight=w,detail=source)
def run(r,n=100,h=99,profile=None,samples=None,links=None,history=()):
    p=profile if profile is not None else {'sample_count':n,'total_count':n,'non_null_count':n,'local_detection':{'email_address':{'structural':h,'format_valid':h}}}
    ps={'Records':{r['column_name']:p}}
    fuse([r],ps,{'Records':{r['column_name']:samples or []}},links or [],*history)
    return r,ps

def test_previous_confidence_does_not_control_output():
    a,_=run(row(confidence=.01)); b,_=run(row(confidence=.99)); assert a['confidence']==b['confidence']
def test_match_and_sample_size_change_score():
    a,_=run(row(),100,100);b,_=run(row(),100,80);c,_=run(row(),10,10)
    assert a['confidence']>b['confidence'] and a['confidence']>c['confidence']
def test_duplicate_patterns_do_not_inflate_score():
    a,_=run(row());b,_=run(row(supporting_evidence=[ev('profiling','value_pattern',.99),ev('presidio','value_pattern',.99),ev('local_detector','value_pattern',.99)]));assert a['confidence']==b['confidence']
def test_metadata_family_max_not_sum():
    a,_=run(row(supporting_evidence=[ev('column_name','metadata',.8)]));b,_=run(row(supporting_evidence=[ev('column_name','metadata',.8),ev('semantic_similarity','metadata',.5)]));assert a['confidence']==b['confidence']
def test_conflict_lowers_score():
    a,_=run(row());b,_=run(row(contradictory_evidence=[{'detail':'conflict'}]));assert b['confidence']<a['confidence']
def test_rival_evidence_lowers_score():
    a,_=run(row());old=row('date',supporting_evidence=[ev('column_name','metadata',.8)]);b,_=run(row(),history=({('Records','opaque'):old},));assert b['confidence']<a['confidence']
def test_unknown_or_no_evidence_never_confident():
    a,_=run(row('unknown'));b,_=run(row('category'),profile={});assert a['confidence']==b['confidence']==0
def test_currency_measured_without_header():
    a,_=run(row('currency_code'),profile={'sample_count':100,'value_indicators':{'currency':100}});assert a['confidence']>0 and a['confidence_evidence']['family_max_weights']['value_pattern']>0

def test_email_auto_semantic_support_not_privacy_authorization():
    a,p=run(row());decide([a],p);assert a['decision_evidence']['semantic_support']=='strong' and a['usage_review_required'] and a['quality_review_required']
def test_unknown_privacy_remains_required():
    a,p=run(row(personal_data='uncertain',personal_linkage='uncertain',sensitivity='undetermined'));decide([a],p);assert a['review_priority']=='required' and 'privacy' in a['review_dimensions']
def test_candidate_link_measured_but_not_declared():
    l=dict(source_table='Records',source_column='opaque',target_table='Other',target_column='id',target_unique=True,source_distinct=20,matched_distinct=20)
    a,p=run(row('reference_id'),links=[l]);assert a['confidence']>0 and not a['semantic_verified'];decide([a],p);assert 'relationship' in a['review_dimensions']
    l['target_unique']=False;b,_=run(row('reference_id'),links=[l]);assert b['confidence']<a['confidence']
def test_numeric_storage_alone_not_proof_of_duration():
    p={'sample_count':100,'value_indicators':{'numeric':100,'negative':0}}
    a,_=run(row('duration_milliseconds'),profile=p);b,_=run(row('duration_milliseconds','runtime_ms'),profile=p);assert b['confidence']>a['confidence']
def test_weak_format_not_saved_by_previous_weight():
    a,p=run(row(supporting_evidence=[ev('local_detector','value_pattern',1.)]),100,10);decide([a],p);assert a['confidence']<.5 and a['review_required']

def test_competing_candidate_keeps_semantic_review():
    old=row(alternative_candidates=[{'semantic_type':'date','evidence_score':.9}])
    a,p=run(row(),history=({('Records','opaque'):old},));decide([a],p)
    assert a['confidence_evidence']['rival_support']==.9 and a['decision_evidence']['semantic_support']!='strong'

def test_new_names_not_needed_for_format_score():
    a,_=run(row(col='arbitrary_a'));b,_=run(row(col='arbitrary_b'))
    assert a['confidence']==b['confidence']

def test_new_type_does_not_inherit_previous_evidence():
    old=row('date',supporting_evidence=[ev('column_name','metadata',.95)])
    a,_=run(row('category'),profile={},history=({('Records','opaque'):old},))
    assert a['confidence']==0 and not a['confidence_evidence']['family_max_weights']
