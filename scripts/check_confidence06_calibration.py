"""DEV-only grouped calibration diagnostic. No model training or engine edits.
The fitted bias is NOT installed; the held-out domain scores are diagnostics.
"""
from pathlib import Path
import argparse, json, sys
import numpy as np


def sigmoid(x): return 1/(1+np.exp(-x))
def logits(c):
    c=np.clip(c,.01,.99); return np.log(c/(1-c))
def fit_bias(c,y):
    # Logistic intercept only, L2 regularization (2*b^2), bounded to +/-3.
    # No class, header, domain or row ID enters the calibrator.
    x=logits(c); lo,hi=-3.,3.
    for _ in range(60):
        b=(lo+hi)/2; grad=(sigmoid(x+b)-y).sum()+4*b
        if grad>0: hi=b
        else: lo=b
    return (lo+hi)/2

def metrics(c,y):
    groups=[np.where(np.minimum((c*10).astype(int),9)==i)[0] for i in range(10)]
    return {'brier':float(np.mean((c-y)**2)),'ece_10bin':float(sum(len(ix)/len(c)*abs(c[ix].mean()-y[ix].mean()) for ix in groups if len(ix)))}

def grouped_calibration(c,y,groups,known):
    # Abstentions remain exactly zero; known zero is not conflated with abstention.
    out=c.copy(); folds=[]
    for g in sorted(set(groups)):
        train=(groups!=g)&known; test=(groups==g)&known
        if not train.any() or len(set(y[train]))<2: raise ValueError('Insufficient training examples/classes for held-out calibration')
        b=fit_bias(c[train],y[train]);out[test]=sigmoid(logits(c[test])+b)
        folds.append({'held_out_dataset':str(g),'fit_fields':int(train.sum()),'held_out_known_fields':int(test.sum()),'bias':b})
    return {'raw':metrics(c,y),'held_out_domain':metrics(out,y),'wrong_high_confidence_raw':int(((c>=.80)&(y==0)).sum()),'wrong_high_confidence_held_out':int(((out>=.80)&(y==0)).sum()),'known_only_raw':metrics(c[known],y[known]),'known_only_held_out':metrics(out[known],y[known]),'folds':folds,'all_dev_candidate_bias':fit_bias(c[known],y[known]),'status':'diagnostic only; not deployed; small DEV sample; no TEST used; formula must be reevaluated on unseen data'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dev-run',type=Path,required=True);p.add_argument('--pred',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();home=a.dev_run.resolve();gs=home/'goldset'
    sys.path.insert(0,str(home));from evaluate import manifest, verify_data, verify, template, load_truth, load_pred, frame
    m=manifest(gs/'MANIFEST.sha256');verify_data(gs/'dev','dev',m);verify(gs/'truth/dev_truth.csv',m);verify(gs/'truth/taxonomy_reference.csv',m)
    expected=template(gs/'dev');t=load_truth(gs/'truth/dev_truth.csv','dev',expected);p=load_pred(a.pred,expected,'fraction');d=frame(t,p,{},'strict')
    c=d.conf.to_numpy();y=d.strict.to_numpy(dtype=float);known=~d.predicted_semantic_type.isin(['unknown','unknown_field','']).to_numpy();groups=d.dataset_id.to_numpy()
    if not np.isfinite(c).all() or not d.predicted_semantic_type.ne('').all():raise ValueError('Require complete DEV predictions for calibration')
    report=grouped_calibration(c,y,groups,known);report['deployment_decision']='not deployed; evidence score remains heuristic; independent validation required; report high-confidence errors alongside aggregate calibration';report.update(n_fields=len(d),n_datasets=len(set(groups)),n_known=int(known.sum()),target='strict correctness')
    a.out.write_text(json.dumps(report,indent=2),encoding='utf-8');print('Calibration diagnostic written:',a.out)

if __name__=='__main__':main()
