from backend.app.classification.datalens_context_recovery import recover_contextual
from backend.app.classification.datalens_confidence import fuse
from backend.app.classification.datalens_evidence import measure_samples
from backend.app.classification.datalens_decision import decide

def run(t,fields, *, locked=(), known=(), contradictory=()):
    rows=[dict(table_name=t,column_name=c,semantic_type='date' if c in known else 'unknown',semantic_verified=c in known,confidence=.9 if c in known else 0,personal_data='uncertain',personal_linkage='uncertain',privacy_role='unresolved',sensitivity='undetermined',review_dimensions=['semantic','privacy','domain'],data_domain='unknown',supporting_evidence=[],contradictory_evidence=['contradiction'] if c in contradictory else []) for c in fields]
    profiles={t:{c:dict(sample_count=len(v),distinct_count=len(set(v)),non_null_count=len(v),total_count=len(v),value_indicators={'numeric':0}) for c,v in fields.items()}}
    s={t:fields}; schema={'tables':[dict(name=t,primary_key={'constrained_columns':list(locked)},foreign_keys=[])]}
    measure_samples(profiles,s); recover_contextual(rows,profiles,s,schema); fuse(rows,profiles,s,[]); decide(rows,profiles)
    return {r['column_name']:r for r in rows}

def test_clinical_recovery_and_review():
    r=run('clinical_observations',{'body_weight':[60,70]*10,'abo':['A+','O-']*10,'icd':['A01.1','B12']*10})
    assert [r[x]['semantic_type'] for x in r]==['clinical_measurement','blood_type','clinical_code']
    assert all(0<x['confidence']<1 and x['review_required'] for x in r.values())
    assert all(x['review_priority']!='automatic' for x in r.values())

def test_ambiguous_numeric_not_forced():
    r=run('inventory',{'wt':[60,70]*10,'opaque':[12,14]*10})
    assert all(x['semantic_type']=='unknown' and x['confidence']==0 for x in r.values())

def test_clinical_context_not_enough():
    r=run('patient_records',{'blood_type':['foo','bar']*10,'diagnosis':['not a code']*10,'weight':['missing']*10,'opaque':[80,90]*10})
    assert all(x['semantic_type']=='unknown' for x in r.values())

def test_context_independent_peers():
    r=run('encounters',{'blood_type':['A+','B-']*10,'icd':['A01','B12']*10,'pulse':[65,75]*10})
    assert r['pulse']['semantic_type']=='clinical_measurement'
    assert r['pulse']['confidence']>0 and r['pulse']['review_required']

def test_only_one_pattern_not_enough():
    r=run('consultations',{'pulse':[65,75]*10,'icd':['A01','B12']*10})
    assert r['pulse']['semantic_type']=='unknown'

def test_preserve_known_locked_conflicts():
    r=run('clinic',{'weight':[60,70]*10,'blood_type':['A+','B-']*10,'icd':['A01','B12']*10},locked=['weight'],known=['blood_type'],contradictory=['icd'])
    assert [r[x]['semantic_type'] for x in r]==['unknown','date','unknown']

def test_gender_and_balance():
    r=run('bank_accounts',{'gender':['male','female']*10,'balance':[20,30]*10,'x':[20,30]*10})
    assert r['gender']['semantic_type']=='gender' and r['balance']['semantic_type']=='financial_amount' and r['x']['semantic_type']=='unknown'

def test_small_samples_not_recovered():
    r=run('clinic',{'blood_type':['A+','B-'],'weight':[60,70]})
    assert all(x['semantic_type']=='unknown' for x in r.values())

def test_no_unit_invention():
    r=run('clinical',{'weight':[60,70]*10,'weight_kg':[60,70]*10})
    assert r['weight']['semantic_type']=='clinical_measurement' and r['weight_kg']['semantic_type']=='weight_kg'
