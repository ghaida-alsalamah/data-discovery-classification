from backend.app.classification.datalens_v17_names import improve_names

def row(t='Employees', c='full_name', **kw):
    return dict(dict(table_name=t,column_name=c,semantic_type='unknown',confidence=.49,personal_data='uncertain',personal_linkage='uncertain',review_dimensions=['semantic','privacy'],review_required=True),**kw)

def check(names, t='Employees', c='full_name', **kw):
    r=row(t,c,**kw)
    improve_names([r],{t:{c:names,'employee_id':['e1','e2','e3']}})
    return r

def test_synthetic_names():
    r=check(['Test Person 1','Test Person 2','Test Person 3'])
    assert r['semantic_type']=='person_name' and r['personal_data']=='yes' and r['review_required']
    assert r['independent_evidence_families']==3 and r['v17_name_original']['confidence']==.49
    assert 'synthetic' in r['review_priority_reason']

def test_real_names():
    r=check(['Maya Reed','Jean-Luc Martin','أحمد محمد'])
    assert r['semantic_type']=='person_name' and r['personal_linkage']=='direct' and not r['semantic_verified']

def test_product_and_department_names():
    for t,c in [('Products','full_name'),('Employees','department_name'),('Departments','full_name')]:
        assert check(['Alpha One','Beta Two','Gamma Three'],t,c)['semantic_type']=='unknown'

def test_numbered_non_names_and_conflicts():
    assert check(['Product 1','Product 2','Product 3'])['semantic_type']=='unknown'
    assert check(['Test Person 1','Test Person 2','Test Person 3'],contradictory_evidence=[{'detail':'conflict'}])['semantic_type']=='unknown'

def test_no_person_scope_or_small_sample():
    assert check(['Maya Reed','Rita Ray','Sam Lee'],'Inventory')['semantic_type']=='unknown'
    assert check(['Maya Reed','Rita Ray'])['semantic_type']=='unknown'

def test_existing_verified_type():
    assert check(['Maya Reed','Rita Ray','Sam Lee'],semantic_type='record_id')['semantic_type']=='record_id'
