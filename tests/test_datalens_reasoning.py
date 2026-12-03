from backend.app.classification.datalens_reasoning import reconcile, snapshot
from backend.app.classification.datalens_refinement import propose


def row(c,k='unknown',t='Records',**kw):
    return dict(dict(table_name=t,column_name=c,semantic_type=k,confidence=.49,semantic_verified=False,personal_data='uncertain',personal_linkage='uncertain',review_required=True,review_dimensions=['semantic','privacy'],supporting_evidence=[]),**kw)


def test_same_type_evidence_restored_and_deduped():
    e={'source':'column_name','family':'metadata','weight':.5,'detail':'Alias'}
    r=row('email','email_address',supporting_evidence=[e]); before=snapshot([r]);r['supporting_evidence']=[]
    reconcile([r],{'Records':{'email':{'sample_count':30,'local_detection':{'email_address':{'format_valid':30}}}}},before,before)
    assert r['independent_evidence_families']==2
    assert r['supporting_evidence'].count(e)==1 and r['confidence']==.49


def test_no_evidence_transfer_between_types():
    r=row('flag','boolean_flag',supporting_evidence=[{'source':'old','family':'metadata','weight':.9,'detail':'old boolean'}]);before=snapshot([r]);r.update(semantic_type='payment_status',supporting_evidence=[])
    reconcile([r],{},before)
    assert r['independent_evidence_families']==0


def test_recover_format_with_alias_not_specific_dataset():
    r=row('بريد إلكتروني');p={'Records':{r['column_name']:{'sample_count':25,'local_detection':{'email_address':{'format_valid':25}}}}}
    reconcile([r],p)
    assert r['semantic_type']=='email_address' and r['independent_evidence_families']==2
    assert r['personal_data']=='uncertain' and r['review_required'] and not r['semantic_verified']


def test_numeric_without_context_stays_unknown():
    r=row('salary');reconcile([r],{'Records':{'salary':{'sample_count':30,'value_indicators':{'numeric':30}}}})
    assert r['semantic_type']=='unknown'


def test_numeric_context_provisional():
    r=row('wage',t='Personnel');reconcile([r],{'Personnel':{'wage':{'sample_count':30,'value_indicators':{'numeric':30}}}})
    assert r['semantic_type']=='salary' and r['independent_evidence_families']==3 and r['review_required']


def test_conflict_not_overridden():
    r=row('email',contradictory_evidence=[{'detail':'conflict'}]);reconcile([r],{'Records':{'email':{'sample_count':30,'local_detection':{'email_address':{'format_valid':30}}}}})
    assert r['semantic_type']=='unknown'


def test_preserve_verified_same_type():
    r=row('gross','financial_amount',semantic_verified=True,confidence=.93,personal_data='no');propose(r,'financial_amount','corroboration',uncertain=True)
    assert r['confidence']==.93 and r['semantic_verified'] and r['personal_data']=='no'
