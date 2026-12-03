import pytest
from sqlalchemy import create_engine
from backend.app.discovery.schema import discover
from backend.app.profiling.columns import profile_database
from backend.app.intelligence.quality import verify_relationships
from backend.app.intelligence.datalens_relationships import inventory, merge_candidates
from backend.app.intelligence.datalens_value import derive
from backend.app.intelligence.domains import restrictions

@pytest.mark.parametrize('duplicate,collision,declared,expected',[(False,False,False,1),(False,True,False,2),(True,False,False,0),(False,False,True,0)])
def test_links(duplicate,collision,declared,expected):
    eng=create_engine('sqlite://')
    with eng.begin() as c:
        c.exec_driver_sql('create table parent (opaque text'+(' primary key' if declared else '')+')')
        c.exec_driver_sql('create table child (x text'+(' references parent(opaque)' if declared else '')+', y text)')
        for i in range(10):c.exec_driver_sql('insert into parent values (?)',(f'k{i}',))
        if duplicate:c.exec_driver_sql("insert into parent values ('k0')")
        for i in range(18): c.exec_driver_sql('insert into child values (?,?)',(f'k{i%9}',f'k{i%9}' if collision else 'unrelated'))
        s,r=discover(c);p=profile_database(c,s); ch=verify_relationships(c,s,r); res=inventory(c,s,r,p,ch)
        assert len(res['candidates'])==expected
        assert len(res['declared'])==int(declared)
        assert all(x['status']=='candidate_requires_review' and x['ambiguous_overlap']==collision for x in res['candidates'])
        if declared: assert res['declared'][0]['integrity']['status']=='passed'
        assert inventory(c,s,r,p,ch,max_fields=1)['limitations']

def test_governance_constraints_and_ambiguous_join():
    rows=[dict(table_name='a',column_name='x',semantic_type='financial_amount',personal_data='no',sensitivity='internal',review_required=False,pdpl_category='sensitive_personal',ndmo_level='review_required',governance_review_required=True),dict(table_name='b',column_name='y',semantic_type='record_id',personal_data='no',sensitivity='internal')]
    assert restrictions(rows)['sensitive_or_unresolved_data']
    r=dict(source_table='a',source_column='x',target_table='b',target_column='y',ambiguous_overlap=True,target_unique=True)
    ops=derive(dict(classifications=rows,datalens_relationship_candidates=[r]));assert len(ops)==1 and ops[0]['status']=='conditional' and ops[0]['sensitive_or_uncertain'] and ops[0]['review_fields']
