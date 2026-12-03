import pytest
from backend.app.classification.datalens_governance import classify
from backend.app.classification.datalens_privacy_evidence import field_evidence,inferred_links
from sqlalchemy import create_engine

def row(c,t='patients',k='unknown',p='uncertain',l='uncertain'):
    return dict(table_name=t,column_name=c,semantic_type=k,personal_data=p,personal_linkage=l,confidence=.51,review_priority='recommended')
def anchor():return row('identity',k='saudi_national_id',p='yes',l='direct')
@pytest.mark.parametrize('label,values',[('blood group',['A+','B-','AB+']),('diagnosis code',['E11.9','J45','I10']),('blood pressure',[90,120,150]),('clinical notes',['patient reports pain','dosage changed','follow-up scheduled']),('injury status',['yes','no','yes'])])
def test_sensitive(label,values):
    r=row(label);rs=[anchor(),r];field_evidence(rs,{'patients':{label:values}});classify(rs)
    assert r['pdpl_category']=='sensitive_personal' and r['confidence']==.51 and r['semantic_type']=='unknown' and r['review_priority']=='recommended' and r['governance_review_required']
@pytest.mark.parametrize('label,values',[('fee',[10,20,30]),('department',['A','B','C']),('blood group',['red','blue','green']),('notes',['paid invoice','room booked','called office'])])
def test_no_blanket_sensitive(label,values):
    r=row(label);rs=[anchor(),r];field_evidence(rs,{'patients':{label:values}});classify(rs);assert r['pdpl_category']!='sensitive_personal'
def test_no_person_no_sensitive():
    r=row('blood group');field_evidence([r],{'patients':{'blood group':['A+','B-','O+']}});classify([r]);assert r['pdpl_category']=='review_required' and r['governance_possible_sensitive']
def test_nonclinical_numeric():
    r=row('weight','warehouse');field_evidence([r],{'warehouse':{'weight':[1,2,3]}});classify([r]);assert not r['governance_content_evidence'].get('health_evidence')
def test_link_and_org():
    r=row('diagnosis code','encounters');h=row('hotline','encounters');rs=[anchor(),r,h]; links=[dict(source_table='encounters',source_column='patient_file',target_table='patients',target_column='mrn',coverage=1.,matched_distinct=7,status='inferred_requires_review')];field_evidence(rs,{'encounters':{'diagnosis code':['A12','B34','C56'],'hotline':['920000000']*3}},links);classify(rs,inferred_person_links=links)
    assert r['pdpl_category']=='sensitive_personal' and h['pdpl_category']=='not_personal' and h['ndmo_level']=='review_required'
@pytest.mark.parametrize('orphan,duplicate,ambiguous,expect',[(False,False,False,1),(True,False,False,0),(False,True,False,0),(False,False,True,0)])
def test_measured_link(orphan,duplicate,ambiguous,expect):
    rs=[anchor(),row('mrn'),row('patient_file','encounters')];engine=create_engine('sqlite://');
    with engine.begin() as c:
        c.exec_driver_sql('create table patients(mrn text)'); c.exec_driver_sql('create table encounters(patient_file text)')
        vs=[str(i) for i in range(8)]; parent=vs+[vs[0]] if duplicate else vs
        child=vs[:6]+(['missing'] if orphan else [])
        for v in parent:c.exec_driver_sql('insert into patients values (?)',(v,))
        for v in child:c.exec_driver_sql('insert into encounters values (?)',(v,))
        p=lambda x:dict(total_count=len(x),non_null_count=len(x),distinct_count=len(set(x)))
        profiles={'patients':{'mrn':p(parent)},'encounters':{'patient_file':p(child)}}
        if ambiguous:
            c.exec_driver_sql('create table members(patient_id text)')
            for v in vs:c.exec_driver_sql('insert into members values (?)',(v,))
            rs.extend([row('id','members','saudi_national_id','yes','direct'),row('patient_id','members')]);profiles['members']={'patient_id':p(vs)}
        # profiles for anchors, which are not eligible person key metadata
        for x in rs:profiles[x['table_name']].setdefault(x['column_name'],p([]))
        assert len(inferred_links(c,{},profiles,rs))==expect
