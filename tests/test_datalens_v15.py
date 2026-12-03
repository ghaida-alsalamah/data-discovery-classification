from backend.app.classification.datalens_v15 import improve

def field(name,kind,**kw):
    return dict(table_name='T',column_name=name,semantic_type=kind,confidence=.76,personal_data='no',personal_linkage='none',sensitivity='internal',review_dimensions=['semantic'],review_required=True,**kw)

def test_corroboration_and_review():
    rows=[field('ccy','currency_code'),field('flag','boolean_flag'),field('other','unknown'),field('dt','date')]
    samples={'T':{'ccy':['SAR','USD']*15,'flag':['Paid','Pending']*15,'other':['a','b']*15,'dt':['2026-01-01','2026-02-01']*15}}
    improve(rows,samples,[])
    assert rows[0]['confidence']==.76 and rows[0]['semantic_verified']
    assert rows[1]['confidence']==.76 and rows[1]['review_priority']=='recommended'
    assert rows[2]['review_priority']=='required'
    assert rows[3]['confidence']==.76 and rows[3]['semantic_verified']

def test_privacy_is_not_cleared():
    row=field('ccy','currency_code'); row['personal_data']='uncertain'
    improve([row],{'T':{'ccy':['SAR','USD']*15}},[])
    assert row['review_priority']=='required' and row['personal_data']=='uncertain'

def test_candidate_is_not_verified():
    row=field('key','unknown')
    improve([row],{'T':{'key':['a','b','c','d','e']}},[dict(target_table='U',target_column='id',source_table='T',source_column='key',target_unique=True,matched_distinct=5,source_distinct=5)])
    assert row['semantic_type']=='reference_id' and not row['semantic_verified']
    assert row['review_priority']=='recommended'
