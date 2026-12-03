"""DEV-only verification of relationships; existing catalog classifier is not rerun.
Run from project: python scripts/verify_relationship09.py --dev-run ../DataLens_DEV_Run
"""
import argparse,csv,hashlib,json,sys
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.app.connectors.sqlite import SQLiteConnector,InformationAsset
from backend.app.discovery.schema import discover
from backend.app.profiling.columns import profile_database
from backend.app.intelligence.quality import verify_relationships
from backend.app.intelligence.datalens_relationships import inventory,merge_candidates
from backend.app.classification.datalens_refinement import relationship_candidates


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def key(ds,e): return (ds,e['source_table'],e['source_column'],e['target_table'],e['target_column'])
def measure(gs):
    manifest={name.strip():h for h,name in (l.split(maxsplit=1) for l in (gs/'MANIFEST.sha256').read_text().splitlines() if l.strip())}
    files=sorted((gs/'dev').glob('*.db'))
    expected={k for k in manifest if k.startswith('goldset/dev/') and k.endswith('.db')}
    if not files or expected!={'goldset/dev/'+f.name for f in files}: raise RuntimeError('DEV input inventory mismatch')
    for f in files:
        if sha(f)!=manifest['goldset/dev/'+f.name]:raise RuntimeError('DEV data hash mismatch: '+f.name)
    reports={}; old=set(); new=set(); decl=set(); declared_pk=set(); candidate_keys=set()
    for f in files:
        ds=f.stem.split('_')[0]
        with SQLiteConnector(f,InformationAsset(f.stem,'DEV synthetic','')).connect() as c:
            s,r=discover(c);p=profile_database(c,s);ch=verify_relationships(c,s,r)
            original=relationship_candidates(c,s,p); inv=inventory(c,s,r,p,ch);inv['candidates']=merge_candidates(inv,original)
        reports[ds]=inv
        old.update(key(ds,e) for e in original)
        new.update(key(ds,e) for e in inv['candidates'])
        decl.update((ds,e['source_table'],a,e['target_table'],b) for e in inv['declared'] for a,b in zip(e['source_columns'],e['target_columns']))
        declared_pk.update((ds,e['table'],a) for e in inv['primary_keys'] for a in e['columns'])
        candidate_keys.update((ds,e['table'],e['column']) for e in inv['candidate_primary_keys'])
    # Truth is opened only after discovery, for DEV scoring.
    truth=gs/'truth/dev_truth.csv'
    if sha(truth)!=manifest['goldset/truth/dev_truth.csv']:raise RuntimeError('DEV truth hash mismatch')
    with truth.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    if any(r['split']!='dev' for r in rows):raise RuntimeError('Not DEV truth')
    fk=lambda r:(r['dataset_id'],r['table'],r['column'],r['reference_table'],r['reference_column'])
    tdecl={fk(r) for r in rows if r['key_role']=='FK' and r['relationship_declared']=='yes'}
    tinf={fk(r) for r in rows if r['key_role']=='FK' and r['relationship_declared']=='no'}
    tpk={(r['dataset_id'],r['table'],r['column']) for r in rows if r['key_role']=='PK' and r['relationship_declared']=='yes'}
    legacy=old-decl
    return {'scope':'DEV only; distinct-value overlap candidates are not confirmed FKs','declared_fk_expected':len(tdecl),'declared_fk_correct':len(decl&tdecl),'declared_fk_extra':sorted(decl-tdecl),'declared_pk_expected':len(tpk),'declared_pk_correct':len(declared_pk&tpk),'declared_pk_extra':sorted(declared_pk-tpk),'undeclared_fk_expected':len(tinf),'legacy_candidates_correct':len(legacy&tinf),'legacy_candidates_total':len(legacy),'updated_candidates_correct':len(new&tinf),'updated_candidates_total':len(new),'unmatched_candidate_edges':sorted(new-tinf),'missing_expected_candidates':sorted(tinf-new),'candidate_unique_referenced_keys':sorted(candidate_keys),'datasets':reports,'input_sha256':{f.name:sha(f) for f in files},'truth_sha256':sha(truth)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dev-run',type=Path,required=True);a=p.parse_args();home=a.dev_run.resolve();r=measure(home/'goldset');folder=home/'runs'/f'Relationship09_{datetime.now():%Y%m%d_%H%M%S_%f}';folder.mkdir(parents=True,exist_ok=False); (folder/'relationships.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in r.items() if k not in {'datasets','input_sha256'}},ensure_ascii=False,indent=2));print('DONE:',folder/'relationships.json')
if __name__=='__main__':main()
