from backend.app.classification.datalens_v17_linkage import improve_workforce_linkage
from backend.app.classification.datalens_v17_names import improve_names

def fixture(t='Employees', duplicate=False):
    samples={t:{'employee_id':['EMP-1','EMP-2','EMP-3'],'full_name':['Test Person 1','Test Person 2','Test Person 3'],'salary':[100,200,300],'hire_date':['2025-01-01']*3,'employment_status':['Active','Inactive','Active'],'department_name':['IT','HR','IT']}}
    types=['record_id','unknown','salary','date','status','department']
    rows=[dict(table_name=t,column_name=c,semantic_type=k,confidence=.84 if k=='salary' else .58,personal_data='no',personal_linkage='none',sensitivity='internal',review_dimensions=['semantic','privacy'],review_required=True) for c,k in zip(samples[t],types)]
    profiles={t:{'employee_id':{'total_count':3,'non_null_count':3,'distinct_count':2 if duplicate else 3}}}
    improve_names(rows,samples)
    return rows,samples,profiles

def run(*args,**kw):
    rows,samples,profiles=fixture(*args,**kw)
    improve_workforce_linkage(rows,samples,profiles)
    return {r['column_name']:r for r in rows}

def test_employee_linkage_and_meaning():
    r=run()
    assert r['full_name']['review_priority']=='recommended'
    assert r['full_name']['review_required']
    for c in ['salary','hire_date','employment_status']:
        assert r[c]['personal_linkage']=='linked' and r[c]['personal_data']=='yes'
        assert r[c]['personal_linkage_evidence']['distinct_anchor_values']==3
        assert r[c]['personal_linkage_evidence']['synthetic_name_samples']
    assert r['salary']['confidence']==.84
    assert r['employment_status']['semantic_type']=='employment_status'
    assert r['department_name']['personal_data']=='no'

def test_no_link_if_duplicate_key():
    assert run(duplicate=True)['salary']['personal_linkage']=='none'

def test_nonperson_scope():
    assert run('Employee_Budget')['salary']['personal_linkage']=='none'

def test_no_link_without_name_anchor():
    r,s,p=fixture();r[1]['personal_linkage']='uncertain';improve_workforce_linkage(r,s,p)
    assert r[2]['personal_linkage']=='none'

def test_conflicting_status():
    r,s,p=fixture();s['Employees']['employment_status']=['Paid','Pending','Paid'];improve_workforce_linkage(r,s,p)
    assert r[4]['semantic_type']=='status' and r[4]['personal_linkage']=='none'

def test_preserve_hard_review_and_conflicts():
    r,s,p=fixture();r[1]['review_dimensions'].append('domain');r[2]['contradictory_evidence']=[{'detail':'conflict'}];r[3]['sensitivity']='restricted';improve_workforce_linkage(r,s,p)
    assert r[1]['review_priority']=='required' and r[2]['personal_linkage']=='none' and r[3]['review_priority']=='required' and r[3]['sensitivity']=='restricted'
