import sqlite3
from sqlalchemy import create_engine
from backend.app.classification.datalens_refinement import refine, relationship_candidates
from backend.app.discovery.schema import discover


def test_semantic_rules_and_negative_controls():
    groups={'SystemLogs':{'latency_ms':[1,20,33],'channel':['app','web','api']},'Sales':{'channel':['web','store','app']},'Employees':{'nm':['Ali','Sara','Nora'],'ctry':['SA','US','GB']},'Invoices':{'amt_7':['100','20.5','300']},'Products':{'nm':['Chair','Table','Desk'],'latency_ms':['x','y','z']}}
    schema={'tables':[{'name':t,'primary_key':{'constrained_columns':[]},'foreign_keys':[]} for t in groups]}
    rows=[{'table_name':t,'column_name':c,'semantic_type':'sales_channel' if c=='channel' else 'duration_minutes' if c=='latency_ms' else 'unknown','confidence':.73,'review_dimensions':[]} for t,fields in groups.items() for c in fields]
    refine(rows,schema,groups)
    got={(r['table_name'],r['column_name']):r['semantic_type'] for r in rows}
    assert got['SystemLogs','latency_ms']=='duration_milliseconds'
    assert got['Sales','channel']=='sales_channel'
    assert got['Employees','nm']=='person_name'
    assert got['Employees','ctry']=='country'
    assert got['Invoices','amt_7']=='financial_amount'
    assert got['Products','nm']=='unknown'
    assert got['Products','latency_ms']=='duration_minutes'
    assert all(r['review_required'] and r['confidence'] is None for r in rows if 'datalens_original_classification' in r)


def test_candidate_relationships_are_not_constraints():
    with create_engine('sqlite://').begin() as c:
        c.exec_driver_sql('create table departments (dept_id integer)')
        c.exec_driver_sql('create table workers (dept_id integer)')
        c.exec_driver_sql('create table duplicate_targets (dept_id integer)')
        for t,vals in [('departments',[1,2,3,4]),('workers',[1,1,2,3,4]),('duplicate_targets',[1,2,3,3])]:
            for v in vals:c.exec_driver_sql(f'insert into {t} values (?)',(v,))
        schema, graph=discover(c)
        profiles={t['name']:{'dept_id':{'non_null_count':t['record_count'],'distinct_count':c.exec_driver_sql(f"select count(distinct dept_id) from {t['name']}").scalar()}} for t in schema['tables']}
        result=relationship_candidates(c,schema,profiles)
        assert any(r['source_table']=='workers' and r['target_table']=='departments' and r['coverage']==1 for r in result)
        assert not any(r['target_table']=='duplicate_targets' for r in result)
        assert not graph['edges']
