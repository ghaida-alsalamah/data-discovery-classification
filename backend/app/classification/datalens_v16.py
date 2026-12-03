"""Provisional semantic suggestions from metadata, observed values and candidate links."""
import re
from collections import defaultdict
from .context import words
from .taxonomy import TYPES
from .datalens_refinement import numeric
from .datalens_v15 import BOOL


def improve_context(rows, samples, candidates):
    links=defaultdict(list)
    for link in candidates:
        if link['source_distinct'] and link['matched_distinct']/link['source_distinct'] >= .9:
            links[link['source_table'],link['source_column']].append(link)
    for row in rows:
        t,c=row['table_name'],row['column_name']; name=words(c,expand=False); vals=samples[t][c]
        if len(vals)<5 or row.get('contradictory_evidence') or row.get('personal_linkage')=='direct': continue
        if row['semantic_type'] not in {'unknown','identifier'}: continue
        norm={str(v).strip().casefold() for v in vals}; n=len(vals)
        numeric_ratio=sum(numeric(v) for v in vals)/n
        kind=None; detail=None; family='observed_values'
        candidates_for_field=links[t,c]
        if len(candidates_for_field)==1:
            link=candidates_for_field[0]
            kind='reference_id'; family='candidate_relationship'
            detail=f"Candidate reference to {link['target_table']}.{link['target_column']}; validate meaning and uniqueness before joining."
        elif name in {'kg','weight kg','mass kg','wt kg','weight in kg'} and numeric_ratio>=.95:
            kind='weight_kg'; detail='Explicit kilogram abbreviation and numeric samples; confirm unit and meaning.'
        elif name in {'cap','capacity','max capacity'} and numeric_ratio>=.95:
            kind='capacity_measure'; detail='Capacity abbreviation and numeric samples; unit and exact meaning require confirmation.'
        elif name in {'yrs','years','tenure yrs','experience yrs'} and numeric_ratio>=.95:
            kind='years_measure'; detail='Years abbreviation and numeric samples; age, tenure or other meaning requires confirmation.'
        elif name in {'ok ind','success ind','success flag','is valid','is active'} and len(norm)>=2 and norm<=BOOL:
            kind='boolean_flag'; detail='Indicator metadata and observed Boolean vocabulary agree.'
        elif name in {'lbl','label','display label'} and all(isinstance(v,str) and v.strip() for v in vals):
            kind='display_label'; detail='Label abbreviation and text samples support a display label.'
        elif name in {'op','operation','res','result','outcome'} and len(norm)<=min(30,max(3,n//2)) and all(isinstance(v,str) for v in vals):
            kind='category'; detail='Operation/result metadata and recurring textual values suggest a categorical field.'
        elif (set(name.split()) & {'ref','key','id','identifier','code','cd'}) and len(norm)/n>=.95 and all(re.fullmatch(r'[\w.:-]+',str(v).strip()) for v in vals):
            kind='identifier'; detail='Identifier metadata and mostly distinct structured values suggest a reference; uniqueness and entity are not verified.'
        if not kind: continue
        row['v15_context_original']={k:row.get(k) for k in ('semantic_type','confidence','review_priority','supporting_evidence','contradictory_evidence')}
        row.update(semantic_type=kind,semantic_category=TYPES[kind].category,semantic_path=list(dict.fromkeys([TYPES[kind].category,kind])),semantic_verified=False,subtype_status='provisional',classification_resolution='provisional',review_required=True,confidence=row.get('confidence') if kind==row.get('semantic_type') else None,explanation=detail)
        row['review_dimensions']=sorted(set(row.get('review_dimensions') or [])|{'semantic'})
        row['supporting_evidence']=(list(row.get('supporting_evidence') or []) if kind==row['v15_context_original']['semantic_type'] else [])+[{'source':'v16_context','family':family,'weight':0.0,'detail':detail}]
        if family=='candidate_relationship' and not candidates_for_field[0]['target_unique']:
            row['review_dimensions']=sorted(set(row['review_dimensions'])|{'relationship'})
    return rows
