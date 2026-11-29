from backend.app.classification.datalens_v16 import improve_context
from backend.app.classification.datalens_v15 import improve

def field(c,**kw):
    return dict(table_name='NewTable',column_name=c,semantic_type='unknown',confidence=.3,personal_data='no',personal_linkage='none',sensitivity='internal',review_dimensions=['semantic'],review_required=True,**kw)

def test_context_and_values():
    rows=[field('mass_kg'),field('capacity'),field('yrs'),field('ok_ind'),field('label'),field('thing_ref'),field('kg'),field('mystery')]
    samples={'NewTable':dict(mass_kg=[1,2,3,4,5],capacity=[10]*5,yrs=[1,2,3,4,5],ok_ind=['yes','no']*3,label=['one','two','three','four','five'],thing_ref=['x1','x2','x3','x4','x5'],kg=['a']*5,mystery=[1]*5)}
    improve_context(rows,samples,[]); improve(rows,samples,[])
    assert [r['semantic_type'] for r in rows]==['weight_kg','capacity_measure','years_measure','boolean_flag','display_label','identifier','unknown','unknown']
    assert not rows[0]['semantic_verified'] and rows[0]['review_priority']!='automatic'

def test_candidate_and_conflict():
    rows=[field('link'),field('kg',contradictory_evidence=[{'detail':'conflict'}])]
    samples={'NewTable':{'link':['a','b','c','d','e'],'kg':[1,2,3,4,5]}}
    link=dict(source_table='NewTable',source_column='link',target_table='Other',target_column='id',source_distinct=10,matched_distinct=9,target_unique=False)
    improve_context(rows,samples,[link]); improve(rows,samples,[link])
    assert rows[0]['semantic_type']=='reference_id' and 'relationship' in rows[0]['review_dimensions'] and not rows[0]['semantic_verified']
    assert rows[1]['semantic_type']=='unknown'
