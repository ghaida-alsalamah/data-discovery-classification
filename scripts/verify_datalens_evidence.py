"""Partial local evidence regression, without optional model/catalog stages. Not a full scan or accuracy test. Run from repo root with python -m scripts.verify_datalens_evidence <workbook> [...]."""
from pathlib import Path
import sys
import pandas as pd
from sqlalchemy import create_engine, MetaData, Table
from backend.app.discovery.schema import discover
from backend.app.profiling.columns import profile_database, sample_values
from backend.app.classification.engine import HybridClassifier
from backend.app.classification.evidence_catalog import classify
from backend.app.intelligence.quality import verify_relationships
from backend.app.classification.datalens_refinement import refine, relationship_candidates
from backend.app.classification.datalens_v15 import improve
from backend.app.classification.datalens_v16 import improve_context
from backend.app.classification.datalens_v17_names import improve_names
from backend.app.classification.datalens_v17_linkage import improve_workforce_linkage
from backend.app.classification.datalens_reasoning import snapshot,reconcile
from backend.app.classification.datalens_confidence import fuse
from backend.app.classification.datalens_decision import decide
from backend.app.classification.datalens_evidence import measure_samples, recover_roles
for path in map(Path,sys.argv[1:]):
    name=path.stem
    with create_engine('sqlite://').begin() as db:
        with pd.ExcelFile(path,engine='openpyxl') as book:
            for tab in book.sheet_names: book.parse(tab).to_sql(tab,db,index=False)
        schema, graph=discover(db); profiles=profile_database(db,schema,500)
        rows=HybridClassifier().classify(schema,profiles); history=snapshot(rows)
        samples={}; short={}
        for t in schema['tables']:
            tab=Table(t['name'],MetaData(),autoload_with=db,resolve_fks=False)
            samples[t['name']]={c['name']:sample_values(db,tab,tab.c[c['name']],profiles[t['name']][c['name']]['non_null_count'],500) for c in t['columns']}
            short[t['name']]={c['name']:sample_values(db,tab,tab.c[c['name']],profiles[t['name']][c['name']]['non_null_count'],12) for c in t['columns']}
        checks=verify_relationships(db,schema,graph)
        rows=classify(rows,schema,profiles,short,graph,checks)
        cat=snapshot(rows)
        measure_samples(profiles,samples)
        rows=refine(rows,schema,samples); links=relationship_candidates(db,schema,profiles)
        rows=improve_context(rows,samples,links); rows=improve(rows,samples,links); rows=improve_names(rows,samples);rows=improve_workforce_linkage(rows,samples,profiles)
        rows=reconcile(rows,profiles,history,cat);rows=recover_roles(rows,profiles,samples,links,schema);rows=fuse(rows,profiles,samples,links,history,cat);rows=decide(rows,profiles)
        print(name, 'fields',len(rows),'links',len(links),'zero',sum(r['confidence']==0 for r in rows))
        for r in rows:
            if r['confidence']==0 or r.get('quality_review_required') or r['semantic_type'] in {'reference_id','person_name','boolean_flag','identifier','financial_amount','record_id'}:
                print(r['table_name'],r['column_name'],r['semantic_type'],r['confidence'],r['review_priority'],r['quality_review_required'],r['confidence_evidence']['family_max_weights'])
        assert all(0<=r['confidence']<=1 for r in rows)
