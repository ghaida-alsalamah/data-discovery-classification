"""Governance08 full offline DEV run. No truth is read during predictions."""
import argparse, csv, hashlib, json, os, sys, subprocess
from datetime import datetime
from pathlib import Path

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--dev-run',type=Path,required=True); a=p.parse_args()
    root=Path(__file__).resolve().parents[1]; home=a.dev_run.resolve(); gs=home/'goldset'; data=gs/'dev'
    sys.path.insert(0,str(home)); from evaluate import manifest,verify_data,template,KEYS,PRED
    verify_data(data,'dev',manifest(gs/'MANIFEST.sha256')); expected=set(template(data)[KEYS].itertuples(index=False,name=None))
    sys.path.insert(0,str(root)); os.chdir(root)
    from scripts.scan_data_asset import AssetScan
    from backend.app.classification.datalens_governance import classify
    scanner=AssetScan(offline=True,datalens_refinement=True)
    folder=home/'runs'/f'Governance08_local_{datetime.now():%Y%m%d_%H%M%S_%f}'; folder.mkdir(parents=True,exist_ok=False)
    pred=[]; native=[]; seen=set(); files=sorted(data.glob('*.db'))
    for f in files:
        ds=f.stem.split('_')[0]; report=scanner.scan(f); rows=report['classifications']
        if not all('pdpl_category' in r for r in rows): raise RuntimeError('Governance scanner patch missing')
        # Separate explicitly documented DEV assumptions from real-world outputs.
        operational=[{k:r[k] for k in ('pdpl_category','ndmo_level','ndmo_handling_level','governance_review_required')} for r in rows]
        classify(rows,report['relationships'],report['governance_relationship_checks'],synthetic_dev=True,inferred_person_links=report.get('governance_inferred_person_links',[]))
        for r,op in zip(rows,operational):
            key=(ds,r['table_name'],r['column_name'])
            if key in seen or key not in expected: raise ValueError(f'Unexpected field: {key}')
            seen.add(key); rv={'automatic':'auto','recommended':'review_recommended','required':'review_required'}[r['review_priority']]
            pred.append(dict(zip(KEYS,key))|dict(engine_version='Governance08_local',predicted_semantic_type=r['semantic_type'],semantic_confidence=r['confidence'],review_decision=rv,predicted_pdpl_category='' if r['pdpl_category']=='review_required' else r['pdpl_category'],predicted_ndmo_level=r['ndmo_level']))
            native.append(dict(zip(KEYS,key))|{k:r.get(k) for k in ('semantic_type','confidence','personal_data','personal_linkage','privacy_role','pdpl_category','pdpl_basis','pdpl_reference','ndmo_level','ndmo_basis','ndmo_reference','ndmo_handling_level','governance_review_required','governance_review_reasons','governance_linkage_evidence','governance_scope','governance_possible_sensitive','governance_content_evidence','review_priority')}|{'operational':op})
        print(f'Governance08: {ds}: {len(rows)} fields',flush=True)
    if seen!=expected: raise RuntimeError('DEV field inventory mismatch')
    path=folder/'predictions.csv'
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=KEYS+PRED); w.writeheader();w.writerows(pred)
    (folder/'predictions.native.json').write_text(json.dumps(native,ensure_ascii=False,indent=2),encoding='utf-8')
    (folder/'predictions.run.json').write_text(json.dumps({'version':'Governance08','mode':'full_local_offline','scope':'synthetic_dev_assumptions_only','representation':'sqlite','fields':len(seen),'input_sha256':{f.name:sha(f) for f in files},'predictions_sha256':sha(path),'minilm_loaded':getattr(scanner.baseline,'semantic',None) is not None,'source_sha256':{str(f.relative_to(root)):sha(f) for f in [root/'scripts/scan_data_asset.py',*sorted((root/'backend/app').rglob('*.py'))]}},indent=2),encoding='utf-8')
    subprocess.run([sys.executable,str(home/'evaluate.py'),'evaluate','--data-dir',str(data),'--manifest',str(gs/'MANIFEST.sha256'),'--truth',str(gs/'truth/dev_truth.csv'),'--taxonomy',str(gs/'truth/taxonomy_reference.csv'),'--pred',f'Governance08_local={path}','--out',str(folder/'report'),'--calib-target','strict'],check=True)
    from scripts.governance07_metrics import evaluate
    evaluate(folder,gs)
    print(f'\nDONE. Zip this entire run folder and send it:\n{folder}',flush=True)
if __name__=='__main__': main()
