from copy import deepcopy
from backend.app.classification.datalens_evidence import measure_samples, number, recover_roles, placeholder
from backend.app.classification.datalens_confidence import fuse
from backend.app.classification.datalens_decision import decide, profile_fit
from backend.app.classification.datalens_reasoning import snapshot


def row(t,c,k,**extra):
    r=dict(table_name=t,column_name=c,semantic_type=k,confidence=.99,semantic_verified=False, supporting_evidence=[],contradictory_evidence=[],review_dimensions=['semantic'],review_required=True,personal_data='uncertain',personal_linkage='uncertain',privacy_role='unresolved',sensitivity='undetermined',data_domain='unknown')
    r.update(extra);return r

def profile(v):
    return dict(sample_count=len(v),total_count=len(v),non_null_count=len(v),distinct_count=len(set(v)),duplicate_count=len(v)-len(set(v)),uniqueness_ratio=len(set(v))/len(v),value_indicators={'numeric':sum(isinstance(x,(int,float)) for x in v),'negative':0,'boolean_conventional':0})

def test_numeric_text_with_invalid_value_not_zero_or_perfect():
    v=['20','1,234.5','-2','bad']; p={'Bills':{'x':profile(v)}}; s={'Bills':{'x':v}}; measure_samples(p,s)
    assert p['Bills']['x']['value_indicators']['numeric']==0
    assert profile_fit(row('Bills','x','financial_amount'),p['Bills']['x'])==.75
    r=row('Bills','x','financial_amount');fuse([r],p,s,[]);assert 0<r['confidence']<1
    decide([r],p);assert r['quality_review_required']
    assert number('12,3') is None and number('NaN') is None

def test_count_requires_nonnegative_integer():
    v=['2','3.5','-1','5'];p={'T':{'x':profile(v)}};measure_samples(p,{'T':{'x':v}})
    assert profile_fit(row('T','x','count'),p['T']['x'])==.5

def test_unknown_still_zero_but_generic_identifier_can_have_support():
    v=[f'X{i:03}' for i in range(20)];p={'T':{'opaque':profile(v)}};s={'T':{'opaque':v}};measure_samples(p,s)
    a=row('T','opaque','identifier');b=row('T','opaque','unknown');fuse([a],p,s,[]);fuse([b],p,s,[])
    assert a['confidence']>0 and b['confidence']==0;decide([a],p);assert a['review_required']

def test_role_change_requires_repeated_source_and_unique_target():
    v=['A','B','C','D','A','Z']; q=['A','B','C','D']
    s={'Orders':{'item_id':v},'Items':{'item_id':q}};p={t:{c:profile(v) for c,v in fields.items()} for t,fields in s.items()}
    a=row('Orders','item_id','record_id'); b=row('Items','item_id','record_id')
    l=dict(source_table='Orders',source_column='item_id',target_table='Items',target_column='item_id',target_unique=True,source_distinct=5,matched_distinct=4)
    recover_roles([a,b],p,s,[l],{});assert a['semantic_type']=='record_id' # inadequate coverage
    q=[str(i) for i in range(19)]; v=q+['Z',q[0]];s={'Orders':{'item_id':v},'Items':{'item_id':q}};p={t:{c:profile(v) for c,v in fields.items()} for t,fields in s.items()}
    l.update(source_distinct=20,matched_distinct=19);recover_roles([a,b],p,s,[l],{})
    assert a['semantic_type']=='reference_id' and not a['semantic_verified'] and 'relationship' in a['review_dimensions'] and b['semantic_type']=='record_id'
    c=row('Orders','item_id','record_id');recover_roles([c],p,s,[l],{'tables':[{'name':'Orders','primary_key':{'constrained_columns':['item_id']},'foreign_keys':[]}]});assert c['semantic_type']=='record_id'

def test_duplicate_target_is_weaker_evidence_not_no_evidence():
    v=['A','B','C']*10; p={'S':{'opaque':profile(v)},'T':{'key':profile(['A','B','C','C'])}};s={'S':{'opaque':v}}
    l=dict(source_table='S',source_column='opaque',target_table='T',target_column='key',target_unique=False,source_distinct=3,matched_distinct=3)
    a=row('S','opaque','reference_id'); b=deepcopy(a);fuse([a],p,s,[l]);l['target_unique']=True;fuse([b],p,s,[l]);assert 0<a['confidence']<b['confidence'];decide([a],p);assert 'relationship' in a['review_dimensions']

def test_boolean_with_rare_invalid_value_and_mixed_encodings():
    v=['Yes','N','Y','false']*25+['Maybe'];s={'Events':{'is_valid':v}};p={'Events':{'is_valid':profile(v)}};measure_samples(p,s)
    r=row('Events','is_valid','unknown');recover_roles([r],p,s,[],{});assert r['semantic_type']=='boolean_flag';fuse([r],p,s,[]);decide([r],p);assert r['quality_review_required'] and r['review_required'] and profile_fit(r,p['Events']['is_valid'])==100/101
    a=row('Events','is_valid','unknown');s={'Events':{'is_valid':['yes']*80+['pending']*20}};p={'Events':{'is_valid':profile(s['Events']['is_valid'])}};measure_samples(p,s);recover_roles([a],p,s,[],{});assert a['semantic_type']=='unknown'

def test_person_placeholder_extends_role_not_arbitrary_label():
    assert placeholder('Synthetic Nurse 104') and not placeholder('Synthetic Product 104')
    v=['Synthetic Nurse '+str(x) for x in range(20)];s={'Nurses':{'opaque':v}};p={'Nurses':{'opaque':profile(v),'contact':{'sample_count':20,'local_detection':{'email_address':{'format_valid':20}}}}};a=row('Nurses','opaque','person_name');b=row('Nurses','contact','email_address');fuse([a,b],p,s,[]);assert a['confidence_evidence']['family_max_weights']['table_context']>0;assert a['personal_data']=='uncertain'

def test_numeric_business_context_not_inferred_from_self():
    v=[1,2,3]*10;s={'Invoices':{'opaque':v,'unit':['USD']*30}};p={t:{c:profile(v) for c,v in fields.items()} for t,fields in s.items()};p['Invoices']['unit']['value_indicators']['currency']=30;measure_samples(p,s)
    a=row('Invoices','opaque','financial_amount'); b=row('Invoices','unit','currency_code');fuse([a,b],p,s,[]);assert a['confidence_evidence']['family_max_weights']['table_context']>0
    c=row('Invoices','opaque','financial_amount');fuse([c],p,s,[]);assert c['confidence']<a['confidence']

def test_generic_text_not_verified_as_geography():
    v=['North','South','West']*10;s={'Records':{'opaque':v}};p={'Records':{'opaque':profile(v)}};a=row('Records','opaque','city');fuse([a],p,s,[]);decide([a],p);assert a['confidence']<.5 and a['review_required']

def test_quality_and_scoring_agree_on_numeric_text_and_boolean():
    from sqlalchemy import create_engine, MetaData, Table
    from backend.app.discovery.schema import discover
    from backend.app.profiling.columns import profile_database, sample_values
    from backend.app.intelligence.quality import assess_quality
    with create_engine('sqlite://').begin() as db:
        db.exec_driver_sql('create table observations (amount text, is_valid text)')
        for a,b in [('12','Y'),('14','N'),('bad','Maybe'),('18','yes')]:
            db.exec_driver_sql('insert into observations values (?,?)',(a,b))
        schema,graph=discover(db);p=profile_database(db,schema,500)
        t=Table('observations',MetaData(),autoload_with=db)
        s={'observations':{c:sample_values(db,t,t.c[c],4,500) for c in ('amount','is_valid')}};measure_samples(p,s)
        rows=[row('observations','amount','financial_amount'),row('observations','is_valid','boolean_flag')]
        report=assess_quality(db,schema,graph,p,rows)
        assert {i['column_name']:i['affected_count'] for i in report['issues'] if i['code']=='invalid_value'}=={'amount':1,'is_valid':1}
