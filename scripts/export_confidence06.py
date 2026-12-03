"""DataLens engine adapter. Reads verified DEV data only; never reads truth.
Full mode calls existing AssetScan exactly; diagnostic mode is explicitly incomplete.
"""
from pathlib import Path
import argparse, csv, hashlib, json, os, sys, sqlite3, tempfile
import pandas as pd
# The original independent Evaluator v1.1 is in the sibling DEV_Run directory.
# Import after CLI resolves its path; no truth is read during export.


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def partial_scan(path, evidence04):
    # Same available stages as scripts/verify_datalens_evidence.py;
    # no Presidio, MiniLM, production or contextual catalog, or Groq.
    from backend.app.connectors.sqlite import SQLiteConnector, InformationAsset
    from backend.app.discovery.schema import discover
    from backend.app.profiling.columns import profile_database
    from backend.app.classification.engine import HybridClassifier
    from backend.app.classification.evidence_catalog import classify
    from backend.app.classification.upstream import collect
    from backend.app.intelligence.quality import verify_relationships
    from backend.app.classification.datalens_refinement import refine, relationship_candidates
    from backend.app.classification.datalens_v15 import improve
    from backend.app.classification.datalens_v16 import improve_context
    from backend.app.classification.datalens_v17_names import improve_names
    from backend.app.classification.datalens_v17_linkage import improve_workforce_linkage
    from backend.app.classification.datalens_reasoning import snapshot, reconcile
    from backend.app.classification.datalens_confidence import fuse
    from backend.app.classification.datalens_decision import decide
    with SQLiteConnector(path, InformationAsset(path.stem,'Read-only data discovery','unknown')).connect() as db:
        db.exec_driver_sql('BEGIN')
        schema, graph=discover(db)
        profiles=profile_database(db,schema,500)
        rows=HybridClassifier().classify(schema,profiles); initial=snapshot(rows)
        checks=verify_relationships(db,schema,graph)
        short={t['name']:collect(db,t,profiles[t['name']]) for t in schema['tables']}
        rows=classify(rows,schema,profiles,short,graph,checks,{})
        catalog=snapshot(rows)
        samples={t['name']:collect(db,t,profiles[t['name']],sample_limit=500) for t in schema['tables']}
        if evidence04:
            from backend.app.classification.datalens_evidence import measure_samples, recover_roles
            measure_samples(profiles,samples)
        rows=refine(rows,schema,samples); links=relationship_candidates(db,schema,profiles)
        rows=improve_context(rows,samples,links); rows=improve(rows,samples,links)
        rows=improve_names(rows,samples); rows=improve_workforce_linkage(rows,samples,profiles)
        rows=reconcile(rows,profiles,initial,catalog)
        if evidence04: rows=recover_roles(rows,profiles,samples,links,schema)
        from backend.app.classification.datalens_v17_hypothesis import recover_meanings
        rows=recover_meanings(rows,profiles,samples,schema)
        rows=fuse(rows,profiles,samples,links,initial,catalog); rows=decide(rows,profiles)
    return {'classifications':rows,'schema':schema,'datalens_relationship_candidates':links}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine-root',type=Path,required=True); p.add_argument('--data-dir',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True); p.add_argument('--out',type=Path,required=True)
    p.add_argument('--dev-run',type=Path,required=True)
    p.add_argument('--version',choices=['Confidence06'],default='Confidence06')
    p.add_argument('--diagnostic-partial',action='store_true'); p.add_argument('--format',choices=['sqlite','excel'],default='sqlite')
    a=p.parse_args(); root=a.engine_root.resolve(); data=a.data_dir.resolve(); out=a.out.resolve()
    global KEYS, PRED
    sys.path.insert(0,str(a.dev_run.resolve()))
    from evaluate import manifest, verify_data, template, KEYS, PRED
    if data.name!='dev': raise ValueError('Only DEV is supported by this adapter.')
    if out.exists(): raise FileExistsError(out)
    verify_data(data,'dev',manifest(a.manifest)); expected=set(template(data)[KEYS].itertuples(index=False,name=None))
    src=root/'scripts/scan_data_asset.py'; source=src.read_text(encoding='utf-8')
    is04='recover_roles' in source and 'measure_samples' in source
    if not is04 or 'recover_meanings' not in source or 'datalens_fusion_v2' not in (root/'backend/app/classification/datalens_confidence.py').read_text(encoding='utf-8'):
        raise ValueError('Evidence05 prerequisite is missing or incomplete.')
    if 'datalens_decision_v2' not in (root/'backend/app/classification/datalens_decision.py').read_text(encoding='utf-8'):
        raise ValueError('Confidence06 patch is missing.')
    sys.path.insert(0,str(root)); os.chdir(root)
    if not a.diagnostic_partial:
        from scripts.scan_data_asset import AssetScan
        scan=AssetScan(offline=True,datalens_refinement=True)
    else: scan=None
    files=sorted(data.glob('*.db' if a.format=='sqlite' else '*.xlsx'))
    result=[]; native=[]; seen=set(); runtime=[]
    for f in files:
        ds=f.stem.split('_')[0]
        with tempfile.TemporaryDirectory() as tmp:
            db=f
            if a.format=='excel':
                db=Path(tmp)/'workbook.sqlite'
                with sqlite3.connect(db) as conn, pd.ExcelFile(f,engine='openpyxl') as book:
                    for sheet in book.sheet_names:
                        frame=book.parse(sheet)
                        if not frame.empty:frame.to_sql(sheet,conn,index=False)
            report=partial_scan(db,is04) if a.diagnostic_partial else scan.scan(db)
        runtime.append({'dataset':ds,'context_runtime':report.get('context_runtime'),'entity_model_loaded':(report.get('context_summary') or {}).get('entity_model_loaded')})
        for r in report['classifications']:
            key=(ds,r['table_name'],r['column_name'])
            if key in seen or key not in expected: raise ValueError(f'Invalid or duplicate field {key}')
            seen.add(key)
            rev={'automatic':'auto','recommended':'review_recommended','required':'review_required'}.get(r.get('review_priority'),'')
            confidence=r.get('confidence'); kind=r.get('semantic_type')
            if not kind or confidence is None or not 0<=float(confidence)<=1:raise ValueError(f'Invalid semantic output {key}')
            # Category taxonomy differs between engine and reference. Evaluator can derive reference group
            # from the predicted type only. Legal, key, quality labels are not invented.
            result.append(dict(zip(KEYS,key))|{'engine_version':a.version+('_partial' if a.diagnostic_partial else '_local'), 'predicted_semantic_type':kind,'semantic_confidence':confidence,'review_decision':rev})
            native.append(dict(zip(KEYS,key))|{k:r.get(k) for k in ['semantic_type','semantic_category','confidence','personal_data','personal_linkage','sensitivity','review_priority','review_dimensions','quality_review_required','data_quality_warnings','confidence_evidence']})
        print(f'{a.version}: {ds}: {len(report["classifications"])} fields',flush=True)
    if seen!=expected:raise ValueError(f'Engine did not return all headers: {expected-seen}')
    out.parent.mkdir(parents=True,exist_ok=True)
    frame=pd.DataFrame(result)
    for c in PRED:
        if c not in frame:frame[c]=''
    frame[KEYS+PRED].to_csv(out,index=False,encoding='utf-8-sig')
    out.with_suffix('.native.json').write_text(json.dumps(native,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    paths=[src]+sorted((root/'backend/app').rglob('*.py'))
    meta={'version':a.version,'mode':'diagnostic_partial' if a.diagnostic_partial else 'full_local_offline','representation':a.format,'fields':len(seen),'minilm_loaded':False if scan is None else getattr(scan.baseline,'semantic',None) is not None,'runtime':runtime,'source_sha256':{str(x.relative_to(root)):sha(x) for x in paths},'input_sha256':{f.name:sha(f) for f in files},'predictions_sha256':sha(out),'not_scored':['native category (reference category derived from predicted type)','PDPL legal subclass','NDMO impact level','key role','quality issue taxonomy']}
    out.with_suffix('.run.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Predictions: {out} ({len(seen)} fields)')

if __name__=='__main__':main()
