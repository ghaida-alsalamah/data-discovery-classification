import pytest
from backend.app.classification.datalens_decision import decide, exact_semantic_gap

@pytest.mark.parametrize('kind,col,expected', [
 ('date','date',False), ('date','timestamp',False), ('date','تاريخ',False),
 ('date','effective_date',True), ('date','birth_date',True), ('date','تاريخ_الانتهاء',True),
 ('record_id','order_id',False), ('record_id','معرف_العقد',False), ('record_id','booking_code',True),
 ('reference_id','shipment_ref',False), ('reference_id','asset_id',False), ('reference_id','item_code',True),
 ('email_address','opaque',False), ('unknown','opaque',False)])
def test_scope(kind,col,expected):
    assert bool(exact_semantic_gap(kind,col)) == expected


def fixture(kind, col):
    r=dict(table_name='events',column_name=col,semantic_type=kind,confidence=.91,semantic_verified=True,
        supporting_evidence=[dict(source='column_name',family='metadata',weight=.83),dict(source='local_detector',family='value_pattern',weight=.92),dict(source='candidate',family='relationship',weight=.85)],
        contradictory_evidence=[],review_dimensions=[],review_required=False,review_priority='automatic',
        personal_data='no',personal_linkage='none',privacy_role='non_personal',sensitivity='internal',data_domain='operations',domain_resolution='field_semantics_or_metadata',confidence_evidence={'local_score':.91})
    p={'sample_count':40,'total_count':40,'non_null_count':40,'local_detection':{kind:{'structural':40,'format_valid':40}}}
    return r,{'events':{col:p}}

@pytest.mark.parametrize('kind,col', [('date','expiry_date'),('record_id','invoice_code'),('reference_id','batch_code')])
def test_guard_retains_raw_semantics_and_blocks_auto(kind,col):
    r,p=fixture(kind,col);decide([r],p)
    assert r['review_priority']!='automatic' and 'semantic' in r['review_dimensions']
    assert r['confidence']==.91 and r['semantic_type']==kind and r['sensitivity']=='internal'
    assert r['decision_evidence']['exact_semantic_gap']

@pytest.mark.parametrize('kind,col', [('date','date'),('record_id','order_id'),('reference_id','shipment_ref'),('email_address','email')])
def test_supported_control_stays_auto(kind,col):
    r,p=fixture(kind,col);decide([r],p)
    assert r['review_priority']=='automatic' and not r['decision_evidence']['exact_semantic_gap']

def test_existing_required_never_downgraded():
    r,p=fixture('record_id','invoice_code');r['personal_data']='uncertain';decide([r],p)
    assert r['review_priority']=='required'
