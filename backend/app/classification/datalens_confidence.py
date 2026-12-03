"""Final DataLens evidence fusion (heuristic, not a calibrated probability).
No prior confidence, workbook names, or target percentages are inputs.
Evidence weights are support strengths; correlated observations share one family.
"""
from math import isfinite
from collections import defaultdict
from .datalens_decision import conflict, profile_fit, NUMERIC, FORMATS, CHECKSUM, SOURCE_FAMILIES, FAMILIES
from .context import words, tokens, domain_mentions, DOMAIN_ANCHORS
from .taxonomy import TYPES
from .datalens_v17_names import NAME_LABELS, PERSON_TABLES, NON_PERSON
from .datalens_v15 import PAY, OPS
from .datalens_refinement import numeric
from .datalens_evidence import additional_observation, evidence_inputs

from .datalens_v17_hypothesis import metadata_support, observation as hypothesis_observation, model_hypothesis

UNKNOWN = {'unknown','unknown_field',None,''}
GENERIC = UNKNOWN | {'identifier'}
ALIASES = {k:{words(a) for a in v.aliases} for k,v in TYPES.items()}

def bounded(x):
    return max(0.,min(1.,float(x)))

def strength(hits,n,reliability):
    # Small samples carry less support. Reliability describes diagnostic specificity,
    # not a probability. Negative observations lower the observed match fraction.
    return reliability * bounded(hits/n) * n/(n+5) if n>0 else 0.

def record(items, source, family, weight, detail, **counts):
    if weight>0:
        items.append(dict(source=source,family=family,weight=round(weight,6),detail=detail,**counts))

def evidence_family(e):
    return SOURCE_FAMILIES.get(e.get("source"), FAMILIES.get(e.get("family"),e.get("family")))

def score_families(row):
    result={}
    for e in row.get("supporting_evidence") or []:
        family=evidence_family(e)
        w=e.get("weight",0)
        if family and isinstance(w,(int,float)) and isfinite(w) and w>0:
            result[family]=max(result.get(family,0),bounded(w))
    return result

def measured(kind,p,vals,label=""):
    n=p.get('sample_count',0) or 0
    vi=p.get('value_indicators') or {}
    fit=profile_fit({'semantic_type':kind},p)
    if kind in FORMATS and fit is not None:
        return fit*n,n,.95
    if kind=='currency_code' and 'currency' in vi:
        return vi['currency'],n,.95
    if kind=='boolean_flag' and p.get('semantic_value_profile'):
        b=p['semantic_value_profile']; return b['boolean'],b['sample_count'],.65
    if kind=='boolean_flag' and 'boolean_conventional' in vi:
        return vi['boolean_conventional'] if p.get('distinct_count',0)<=2 else 0,n,.65
    if kind=='duration_milliseconds' and fit is not None:
        return fit*n,n,.40
    if kind in NUMERIC and fit is not None:
        return fit*n,n,.35
    extra=additional_observation(kind,p,vals,label)
    if extra: return extra
    if kind in {'payment_status','transaction_status'} and vals:
        vocab=PAY if kind=='payment_status' else OPS
        return sum(words(str(v)) in vocab for v in vals),len(vals),.70 if len(set(map(str,vals)))>=2 else .35
    if kind in {'capacity_measure','years_measure','weight_kg'} and vals:
        return sum(numeric(v) for v in vals),len(vals),.35
    if kind in {'display_label','category'} and vals:
        return sum(isinstance(v,str) and bool(v.strip()) for v in vals),len(vals),.25
    return None

def fuse(rows,profiles,samples,candidates,*history):
    peers=defaultdict(list); outgoing=defaultdict(list); incoming=defaultdict(list)
    for r in rows: peers[r['table_name']].append(r)
    for link in candidates:
        outgoing[link['source_table'],link['source_column']].append(link)
        incoming[link['target_table'],link['target_column']].append(link)
    for r in rows:
        t,c,k=r['table_name'],r['column_name'],r.get('semantic_type'); key=(t,c)
        p=profiles.get(t,{}).get(c,{}); vals=[v for v in samples.get(t,{}).get(c,[]) if v is not None and str(v).strip()]
        r['confidence_before_fusion']=r.get('confidence')
        items=[dict(e) for e in r.get('supporting_evidence') or []]
        # Retain corroboration only for the selected meaning. The old numeric confidence is never reused.
        for stage in history:
            old=stage.get(key,{})
            if old.get('semantic_type')==k and not conflict(old):
                items.extend(dict(e) for e in old.get('supporting_evidence') or [])
        label=words(c); ts=tokens(t)
        matches={kind for kind,aliases in ALIASES.items() if label in aliases}
        if k not in UNKNOWN and matches=={k}:
            record(items,'fusion_taxonomy','metadata',.83,'Unambiguous taxonomy alias matches normalized field metadata.')
        # A proposal is not itself independent evidence. Verify general semantic features.
        if k=='duration_milliseconds' and tokens(c)&{'elapsed','duration','latency','runtime','time'} and tokens(c)&{'ms','milliseconds','millisecond'}:
            record(items,'fusion_unit_metadata','metadata',.75,'Duration terminology and millisecond unit both occur in field metadata.')
        if k=='person_name':
            if label in NAME_LABELS:
                record(items,'fusion_name_metadata','metadata',.65,'Name-specific metadata; names may also be non-person labels.')
            contact=any(x is not r and x.get('semantic_type') in {'email_address','phone_number'} and (profile_fit(x,profiles.get(t,{}).get(x['column_name'],{})) or 0)>=.8 for x in peers[t])
            if ts & PERSON_TABLES and not ts & NON_PERSON and contact:
                record(items,'fusion_person_context','table_context',.65,'Person-table metadata and independently format-matched neighboring contact field.')
        domain=DOMAIN_ANCHORS.get(k)
        if domain and domain in domain_mentions(t):
            record(items,'fusion_domain_context','table_context',.45,'Table metadata agrees with semantic domain; not proof of field meaning alone.')
        for source,family,h,n,rel,detail in evidence_inputs(r,p,vals,peers[t],profiles):
            record(items,source,family,rel if family=='metadata' else strength(h,n,rel),detail,**({} if family=='metadata' else {'matched_count':h,'sample_count':n}))
        if k not in UNKNOWN and matches!={k}:
            record(items,'v05_semantic_vocabulary','metadata',metadata_support(k,c),'Unique general semantic vocabulary matches field metadata.')
        observation=measured(k,p,vals,label)
        recovery=r.get("v11_recovery_observation") or {}
        if recovery and recovery.get("kind")==k:
            observation=(recovery["matched_count"],recovery["sample_count"],recovery["reliability"])
        if observation is None:
            extra=hypothesis_observation(k,p,vals,label)
            if extra:
                fit,n,rel=extra
                observation=(fit*n,n,rel)
        if observation:
            hits,n,rel=observation
            # Measured profile replaces previous pattern support for the same observation family,
            # rather than letting a fixed pattern weight bypass partial matches or sample size.
            for e in items:
                if e.get('family') in {'value_pattern','observed_values','validation'} or e.get('source') in {'profiling','local_detector','aggregate_profile','v17_name_values','v17_workforce_values','presidio','named_entity','format_validation'}:
                    e['pre_fusion_weight']=e.get('weight',0)
                    # Independent entity-model output is meaningful for names; do not count
                    # it twice with shape evidence or let it override contradictory samples.
                    if k in {'person_name','city','location','country','service_region'} and e.get('source')=='named_entity' and n:
                        e['weight']=round(strength(hits,n,bounded(e['pre_fusion_weight'])),6)
                    else:
                        e['weight']=0
            record(items,'fusion_measured_values','value_pattern',strength(hits,n,rel),f'{hits:g}/{n} inspected non-null values support the selected representation; specificity and sample size limit support.' + (' '+recovery['detail']+'.' if recovery.get('kind')==k and recovery.get('detail') else ''),matched_count=hits,sample_count=n)
        links=outgoing[key] if k=='reference_id' else incoming[key] if k=='record_id' else []
        eligible=[l for l in links if l.get('source_distinct',0)>0]
        if eligible:
            def link_strength(l):
                target=profiles.get(l['target_table'],{}).get(l['target_column'],{})
                # A near-unique target can support a provisional reference, never a valid join.
                uniqueness=1. if l.get('target_unique') else (target.get('uniqueness_ratio') or 0.)
                if k=='record_id' and not l.get('target_unique'): return 0.
                return strength(l['matched_distinct'],l['source_distinct'],.85)*bounded(uniqueness)
            best=max(eligible,key=link_strength)
            n=best['source_distinct']; h=best['matched_distinct']
            ambiguity=len(eligible) if k=='reference_id' else 1
            record(items,'fusion_candidate_link','relationship',link_strength(best)/ambiguity,f'{h}/{n} distinct source values match candidate target; target unique: {bool(best.get("target_unique"))}; {len(eligible)} candidate link(s). Not a declared constraint; verify join and quality.',matched_count=h,sample_count=n)
        # Deduplicate displays and count max weight per family. No repeated detector votes.
        dedup={}
        for e in items:
            marker=(e.get('source'),e.get('family'),e.get('detail'))
            if marker not in dedup or e.get('weight',0)>dedup[marker].get('weight',0): dedup[marker]=e
        r['supporting_evidence']=list(dedup.values())
        # Display only the effective contribution of the strongest item per family.
        # Original detector strengths remain available for audit.
        winners={}
        for e in r['supporting_evidence']:
            family=evidence_family(e); w=e.get('weight',0)
            if family and isinstance(w,(int,float)) and isfinite(w) and w>0 and (family not in winners or w>winners[family]['weight']):
                winners[family]=e
        for e in r['supporting_evidence']:
            if e.get('weight',0)>0 and winners.get(evidence_family(e)) is not e:
                e['pre_fusion_weight']=e.get('pre_fusion_weight',e['weight']); e['weight']=0
                e['detail']+=' (Not counted separately: stronger evidence in the same family.)'
            elif e.get('weight',0)==0 and e.get('pre_fusion_weight',0)>0:
                e['detail']+=' (Superseded by measured value evidence.)'
        families=score_families(r); support=sum(families.values())
        # Rival evidence from genuinely different semantic candidates observed in earlier stages.
        # Unresolved or generic identifiers are not competing specific meanings.
        rivals={}
        for stage in history:
            old=stage.get(key,{}); other=old.get('semantic_type')
            if other not in GENERIC and other!=k and not conflict(old):
                rivals[other]=max(rivals.get(other,0),sum(score_families(old).values()))
            # The original classifier publishes its competing family-sum scores.
            # Use them conservatively when present, excluding the selected type.
            for alt in old.get('alternative_candidates') or []:
                candidate=alt.get('semantic_type'); value=alt.get('evidence_score')
                if candidate not in GENERIC and candidate!=k and isinstance(value,(int,float)) and isfinite(value) and value>0:
                    rivals[candidate]=max(rivals.get(candidate,0),value)
        rival=max(rivals.values(),default=0.)
        # Model output is a correlated hypothesis, not a new independent family.
        proposal=model_hypothesis(r,p,vals,support)
        if proposal:
            r['supporting_evidence'].append(dict(source='v05_context_hypothesis',family='model_hypothesis',weight=0.,hypothesis_strength=round(proposal,6),detail='Context model proposed the selected type; discounted correlated hypothesis, not independent evidence.'))
        effective=support+proposal
        margin=max(0.,effective-rival)
        # Extend the existing engine formula, with zero evidence -> zero score.
        # No baseline offset or assigned confidence for a particular semantic type.
        def fused_score(s):
            if not s or k in UNKNOWN: return 0.
            value=(1-(1+s)**-2)*(.75+.25*max(0.,s-rival)/s)
            if conflict(r): value*=.65
            if observation:
                h,n,_=observation
                if n: value*=.5+.5*bounded(h/n)
            return bounded(value)
        local_score=fused_score(support)
        score=fused_score(effective)
        if k in UNKNOWN: score=0.  # no semantic claim to score; generic identifier can have measured representation support
        r['confidence']=round(bounded(score),4)
        r['confidence_evidence']={'policy':'datalens_fusion_v2','local_score':round(local_score,4),'hypothesis_support':round(proposal,6),'effective_support':round(effective,6),'hypothesis_independent':False,'family_max_weights':families,'support':round(support,6),'rival_support':round(rival,6),'margin':round(max(0.,support-rival),6),'effective_margin':round(margin,6),'explicit_conflict':conflict(r),'competing_candidates':rivals,'calibrated':False}
    return rows
