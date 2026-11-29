from backend.app.classification.datalens_refinement import refine

def test_status_content_overrides_ambiguous_flag():
    groups={'Billing':{'flag':['Paid','Pending','Refunded']},'Dispatch':{'flag':['Delivered','Pending',' delivered ']},'Other':{'flag':[True,False,True]},'Unknown':{'flag':['a','b','c']}}
    schema={'tables':[{'name':t,'primary_key':{'constrained_columns':[]},'foreign_keys':[]} for t in groups]}
    rows=[{'table_name':t,'column_name':'flag','semantic_type':'boolean_flag','confidence':.72} for t in groups]
    refine(rows,schema,groups)
    assert [r['semantic_type'] for r in rows]==['payment_status','transaction_status','boolean_flag','unknown']
    assert rows[0]['review_required'] and rows[1]['review_required']
