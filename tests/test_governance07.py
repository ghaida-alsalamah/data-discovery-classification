from backend.app.classification.datalens_governance import classify
import pytest

def row(kind='person_name',personal='yes',link='direct',table='person',col='x',**kw):
    return dict(semantic_type=kind,personal_data=personal,personal_linkage=link,table_name=table,column_name=col,confidence=.87,review_priority='automatic',**kw)
@pytest.mark.parametrize('kind',['person_name','saudi_national_id','saudi_residency_id','saudi_iban','passport_number','email_address'])
def test_direct(kind):
    r=row(kind);classify([r]);assert r['pdpl_category']=='personal_direct' and r['ndmo_level']=='review_required' and r['confidence']==.87 and r['review_priority']=='automatic'
@pytest.mark.parametrize('kind',['clinical_code','clinical_measurement','blood_type','biometric_identifier','genetic_data','criminal_record'])
def test_sensitive(kind):
    r=row(kind,link='linked');classify([r]);assert r['pdpl_category']=='sensitive_personal' and r['governance_review_required']
def test_salary_not_sensitive():
    r=row('salary',link='linked');classify([r],synthetic_dev=True);assert r['pdpl_category']=='personal_indirect' and r['ndmo_level']=='Restricted'
def test_unknown():
    r=row('unknown','uncertain','uncertain');classify([r]);assert r['pdpl_category']=='review_required' and r['ndmo_handling_level']=='Restricted'
def test_key_no_link():
    r=row('record_id','no','none');classify([r]);assert r['pdpl_category']=='not_personal' and r['governance_review_required']
def test_fk():
    a=row();b=row('record_id','no','none','child'); edge={'id':'e','source':'child','target':'person','data':{'kind':'declared'}}; classify([a,b],{'edges':[edge]},{'e':{'status':'passed','examined_count':10,'orphan_count':0}});assert b['pdpl_category']=='personal_indirect' and b['governance_linkage_evidence']['relationship_ids']==['e']
@pytest.mark.parametrize('status',['issue','not_evaluated'])
def test_unverified_fk(status):
    a=row();b=row('record_id','no','none','child');edge={'id':'e','source':'child','target':'person','data':{'kind':'declared'}};classify([a,b],{'edges':[edge]},{'e':{'status':status,'examined_count':10,'orphan_count':0}});assert b['pdpl_category']=='not_personal'
@pytest.mark.parametrize('impact,level',[('high','Top Secret'),('medium','Secret'),('low','Restricted')])
def test_impact(impact,level):
    r=row();classify([r],impact_assessments={('person','x'):{'impact':impact,'basis':'assessed by owner'}});assert r['ndmo_level']==level and not r['governance_disclosure_authorized']
def test_public_gate():
    r=row('service_name','no','none');classify([r],impact_assessments={('person','x'):{'impact':'none','basis':'assessed','release_checked':True}});assert r['ndmo_level']=='Public'
def test_personal_not_public():
    r=row();classify([r],impact_assessments={('person','x'):{'impact':'none','basis':'assessed','release_checked':True}});assert r['ndmo_level']=='review_required'
def test_org_contact():
    a=row();r=row('phone_number','no','none',col='office',privacy_role='organizational_contact');classify([a,r],synthetic_dev=True);assert r['pdpl_category']=='not_personal' and r['ndmo_level']=='Public'
def test_no_reverse_propagation():
    a=row();b=row('record_id','no','none','catalog');e={'id':'e','source':'person','target':'catalog','data':{'kind':'declared'}};classify([a,b],{'edges':[e]},{'e':{'status':'passed','examined_count':10,'orphan_count':0}});assert b['pdpl_category']=='not_personal'
def test_health_context_is_risk_not_label():
    r=row('unknown','uncertain','uncertain',table='patients');classify([r]);assert r['governance_possible_sensitive'] and r['pdpl_category']=='review_required'
