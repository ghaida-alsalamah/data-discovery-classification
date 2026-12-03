from copy import deepcopy
from backend.app.classification.datalens_confidence import fuse
from backend.app.classification.datalens_decision import decide
from backend.app.classification.datalens_v17_hypothesis import recover_meanings
from backend.app.classification.datalens_evidence import measure_samples


def row(kind='custom_semantic', col='opaque', **kw):
    r=dict(table_name='Records',column_name=col,semantic_type=kind,confidence=.99,semantic_verified=False,supporting_evidence=[],contradictory_evidence=[],review_dimensions=['semantic'],review_required=True,personal_data='uncertain',personal_linkage='uncertain',privacy_role='unresolved',sensitivity='undetermined',data_domain='unknown')
    r.update(kw); return r

def run(r,vals=None):
    vals=vals if vals is not None else ['A','B']*10
    p={'Records':{r['column_name']:dict(sample_count=len(vals),total_count=len(vals),non_null_count=len(vals),distinct_count=len(set(vals)),value_indicators={'numeric':sum(isinstance(v,int) for v in vals)})}}
    s={'Records':{r['column_name']:vals}}
    measure_samples(p,s); fuse([r],p,s,[]); decide([r],p);return r

def test_model_only_is_hypothesis_not_independent_evidence():
    r=run(row(context_status='completed',context_semantic_hypothesis='custom_semantic'))
    assert 0<r['confidence']<.4
    assert r['confidence_evidence']['support']==0 and r['confidence_evidence']['hypothesis_support']>0
    assert not r['confidence_evidence']['hypothesis_independent'] and r['independent_evidence_families']==0
    assert r['review_required']

def test_no_fallback_model_score():
    for status in ('fallback','offline','verified_locally'):
        r=run(row(context_status=status,context_semantic_hypothesis='custom_semantic')); assert r['confidence']==0

def test_wrong_hypothesis_or_conflict_or_empty_does_not_count():
    for r,vals in [(row(context_status='completed',context_semantic_hypothesis='other'),None),(row(context_status='completed',context_semantic_hypothesis='custom_semantic',contradictory_evidence=['conflict']),None),(row(context_status='completed',context_semantic_hypothesis='custom_semantic'),[])]:
        assert run(r,vals)['confidence']==0

def test_unknown_never_bumped():
    assert run(row('unknown',context_status='completed',context_semantic_hypothesis='unknown'))['confidence']==0

def test_new_semantic_vocabulary_requires_actual_samples_and_scope():
    r=row('unknown','classification_type'); vals=['A','B']*10; s={'Records':{'classification_type':vals}}; p={'Records':{'classification_type':{'sample_count':20}}}
    recover_meanings([r],p,s,{}); assert r['semantic_type']=='category' and not r['semantic_verified'] and r['review_required']
    r=row('unknown','classification_type'); s['Records']['classification_type']=list(range(20)); recover_meanings([r],p,s,{}); assert r['semantic_type']=='unknown'

def test_declared_and_verified_not_reinterpreted():
    s={'Records':{'classification_type':['A','B']*10}}; p={'Records':{'classification_type':{'sample_count':20}}}; schema={'tables':[{'name':'Records','primary_key':{'constrained_columns':['classification_type']},'foreign_keys':[]}]}
    r=row('unknown','classification_type'); recover_meanings([r],p,s,schema); assert r['semantic_type']=='unknown'
    r=row('unknown','classification_type',semantic_verified=True); recover_meanings([r],p,s,{}); assert r['semantic_type']=='unknown'

def test_low_sample_or_format_contradiction_no_model_support():
    assert run(row(context_status='completed',context_semantic_hypothesis='custom_semantic'),['A']*4)['confidence']==0
    r=run(row('email_address',context_status='completed',context_semantic_hypothesis='email_address'),['not email']*20); assert r['confidence_evidence']['hypothesis_support']==0

def test_automation_uses_local_support_not_proposal():
    r=run(row('category','classification_type',context_status='completed',context_semantic_hypothesis='category'))
    assert r['confidence']>=r['confidence_evidence']['local_score'] and r['review_required']
