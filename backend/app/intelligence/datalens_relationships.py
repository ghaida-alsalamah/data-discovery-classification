"""Read-only relationship discovery for reporting. Never changes semantic decisions.
Distinct-value overlap is evidence of a candidate, not proof of a relationship.
"""
from collections import Counter
from sqlalchemy import MetaData, Table, select, distinct


def inventory(connection, schema, relationships, profiles, checks, *, limit=10000, max_fields=100):
    tables = schema['tables']
    fields = [(t['name'], c['name']) for t in tables for c in t['columns']]
    declared=[]; pk=[]; pairs=set(); fk_sources=set()
    for t in tables:
        cols=t['primary_key']['constrained_columns'] or []
        if cols:
            pk.append({'table':t['name'],'columns':cols,'status':'declared'})
    for e in relationships['edges']:
        data=e['data']; left=data['source_columns']; right=data['target_columns']
        if data['kind']!='declared': continue
        declared.append({'id':e['id'],'source_table':e['source'],'source_columns':left,
                         'target_table':e['target'],'target_columns':right,'integrity':checks.get(e['id'],{})})
        fk_sources.update((e['source'],c) for c in left)
        if len(left)==len(right)==1 and data.get('target_schema') in (None,'main'):
            pairs.add((e['source'],left[0],e['target'],right[0]))
    out={'declared':declared,'primary_keys':pk,'candidates':[],'candidate_primary_keys':[],
         'scope':'bounded_complete_distinct_values','limitations':[]}
    if len(fields)>max_fields:
        out['limitations'].append('Candidate search skipped: field budget exceeded. Declared metadata retained.')
        return out
    meta=MetaData(); vals={}; targets=[]
    for t,c in fields:
        p=profiles[t][c]; n=p['non_null_count']; d=p['distinct_count']
        if not 5<=d<=limit: continue
        tbl=meta.tables[t] if t in meta.tables else Table(t,meta,autoload_with=connection,resolve_fks=False)
        col=tbl.c[c]
        v=set(connection.scalars(select(distinct(col)).where(col.is_not(None)).limit(limit+1)))
        if len(v)!=d or len(v)>limit: continue
        # Ignore blank strings, or non-finite values. Do not normalize different IDs into matches.
        if any(isinstance(x,str) and not x.strip() for x in v): continue
        vals[t,c]=v
        if n==d==p['total_count']: targets.append((t,c))
    for (s,c),a in vals.items():
        if (s,c) in fk_sources: continue
        for t,k in targets:
            if s==t or (s,c,t,k) in pairs: continue
            # For unknown relationships, a unique-to-unique overlap may just be shared identifiers;
            # keep the general many-to-one search conservative (source repeats at least once).
            if profiles[s][c]['non_null_count']==len(a): continue
            b=vals[t,k]; n=len(a&b); cov=n/len(a)
            if n>=5 and cov>=.8:
                out['candidates'].append({'source_table':s,'source_column':c,'target_table':t,'target_column':k,
                    'matched_distinct':n,'source_distinct':len(a),'target_distinct':len(b),
                    'coverage':cov,'unmatched_distinct':len(a)-n,'target_unique':True,
                    'status':'candidate_requires_review','basis':'exact_distinct_overlap_unique_target'})
    src_counts=Counter((e['source_table'],e['source_column']) for e in out['candidates'])
    pair_counts=Counter((e['source_table'],e['target_table'],e['target_column']) for e in out['candidates'])
    for e in out['candidates']:
        e['ambiguous_overlap']=src_counts[e['source_table'],e['source_column']]>1 or pair_counts[e['source_table'],e['target_table'],e['target_column']]>1
    out['candidates'].sort(key=lambda e:(e['ambiguous_overlap'],-e['coverage'],e['source_table'],e['source_column'],e['target_table'],e['target_column']))
    if len(out['candidates'])>100:
        out['limitations'].append('Candidate output capped at 100; not exhaustive.')
        out['candidates']=out['candidates'][:100]
    # A candidate target is a unique key, not necessarily a primary key.
    # Do not infer PK from uniqueness alone; show candidate referenced keys separately.
    declared_pk={(r['table'],c) for r in pk for c in r['columns']}
    out['candidate_primary_keys']=[{'table':t,'column':c,'status':'candidate_unique_referenced_key'}
        for t,c in sorted({(e['target_table'],e['target_column']) for e in out['candidates']}-declared_pk)]
    return out


def merge_candidates(result, legacy):
    """Preserve prior hypotheses not covered by the many-to-one search; suppress declared duplicates."""
    def key(e): return tuple(e[k] for k in ('source_table','source_column','target_table','target_column'))
    declared={(e['source_table'],c,e['target_table'],k) for e in result['declared']
              if len(e['source_columns'])==len(e['target_columns'])==1
              for c,k in zip(e['source_columns'],e['target_columns'])}
    out={key(e):dict(e) for e in result['candidates']}
    for e in legacy:
        if key(e) not in declared:
            out.setdefault(key(e),{**e,'basis':'legacy_metadata_overlap','status':'candidate_requires_review'})
    sc=Counter((e['source_table'],e['source_column']) for e in out.values())
    tc=Counter((e['source_table'],e['target_table'],e['target_column']) for e in out.values())
    for e in out.values():
        e['ambiguous_overlap']=bool(e.get('ambiguous_overlap') or sc[e['source_table'],e['source_column']]>1 or tc[e['source_table'],e['target_table'],e['target_column']]>1)
    return sorted(out.values(),key=lambda e:(e['ambiguous_overlap'],-e['coverage'],key(e)))
