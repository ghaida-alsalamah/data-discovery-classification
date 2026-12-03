"""Separate governance-review metrics (old evaluator combines semantic and privacy routing)."""
from pathlib import Path
import csv,json,hashlib
from collections import Counter

def evaluate(folder,gs):
    folder=Path(folder); gs=Path(gs); truth_path=gs/'truth/dev_truth.csv'
    expected=[l.split()[0] for l in (gs/'MANIFEST.sha256').read_text(encoding='utf-8').splitlines() if l.strip().endswith('/truth/dev_truth.csv')]
    if expected!=[hashlib.sha256(truth_path.read_bytes()).hexdigest()]: raise ValueError('DEV truth hash mismatch')
    with truth_path.open(encoding='utf-8-sig',newline='') as f: truth=list(csv.DictReader(f))
    if any(r['split']!='dev' for r in truth):raise ValueError('DEV only')
    native=json.loads((folder/'predictions.native.json').read_text(encoding='utf-8')); key=lambda r:tuple(r[k] for k in ('dataset_id','table','column')); lookup={key(r):r for r in native}
    if len(lookup)!=len(native) or len(truth)!=len(native) or set(lookup)!={key(r) for r in truth}:raise ValueError('Join mismatch')
    pairs=[(t,lookup[key(t)]) for t in truth]; rate=lambda n,d:n/d if d else None
    personal={'personal_direct','personal_indirect','sensitive_personal'}; pt=[(t,r) for t,r in pairs if t['pdpl_category'] in personal]; pp=[(t,r) for t,r in pairs if r['pdpl_category'] in personal]; tp=sum(t['pdpl_category'] in personal for t,r in pp)
    review=[(t,r) for t,r in pairs if t['privacy_review']=='yes']; no=[(t,r) for t,r in pairs if t['privacy_review']=='no']; scored=no
    out={'n':len(pairs),'scope':'DEV only; proposed categories, not legal approval','pdpl_counts':dict(Counter(r['pdpl_category'] for t,r in pairs)),'ndmo_counts':dict(Counter(r['ndmo_level'] for t,r in pairs)),'pdpl_accuracy':rate(sum(t['pdpl_category']==r['pdpl_category'] for t,r in pairs),len(pairs)),'pdpl_coverage':rate(sum(r['pdpl_category']!='review_required' for t,r in pairs),len(pairs)),'personal_recall':rate(tp,len(pt)),'personal_precision':rate(tp,len(pp)),'ndmo_scored_n':len(scored),'ndmo_accuracy':rate(sum(t['ndmo_level'].lower()==r['ndmo_level'].lower() for t,r in scored),len(scored)),'ndmo_majority_baseline':rate(max(Counter(t['ndmo_level'] for t,r in scored).values(),default=0),len(scored)),'governance_review_recall':rate(sum(r['governance_review_required'] for t,r in review),len(review)),'governance_overreview_rate':rate(sum(r['governance_review_required'] for t,r in no),len(no)),'per_class':{}}
    for c in ('not_personal','personal_direct','personal_indirect','sensitive_personal'):
        group=[(t,r) for t,r in pairs if t['pdpl_category']==c]; out['per_class'][c]={'n':len(group),'recall':rate(sum(r['pdpl_category']==c for t,r in group),len(group))}
    (folder/'report').mkdir(exist_ok=True); (folder/'report/governance_metrics.json').write_text(json.dumps(out,indent=2),encoding='utf-8');return out
