"""Run full LOCAL Evidence05 and compare with the saved Evidence04 run. DEV only."""
from pathlib import Path
from datetime import datetime
import argparse, json, hashlib, subprocess, sys


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine-root',type=Path,default=Path.cwd())
    p.add_argument('--dev-run',type=Path,required=True)
    p.add_argument('--baseline',type=Path,help='Evidence04 run folder, default is the saved full local DEV run')
    p.add_argument('--diagnostic-partial',action='store_true',help='Only for development without full dependencies; never compares with the full baseline')
    a=p.parse_args(); root=a.engine_root.resolve(); home=a.dev_run.resolve(); gs=home/'goldset'; scripts=Path(__file__).resolve().parent
    base=(a.baseline or home/'runs/Evidence04_sqlite_20261202_190259_541220').resolve()
    baseline_ok=False
    if not a.diagnostic_partial and (base/'predictions.csv').exists() and (base/'predictions.run.json').exists():
        meta=json.loads((base/'predictions.run.json').read_text(encoding='utf-8'))
        if (meta.get('mode')!='full_local_offline' or meta.get('version')!='Evidence04' or meta.get('representation')!='sqlite' or meta.get('predictions_sha256')!=sha(base/'predictions.csv') or meta.get('fields')!=101):
            raise SystemExit('Saved Evidence04 baseline metadata/hash is not valid. Do not compare unmatched runs.')
        baseline_ok=True
    folder=home/'runs'/f'Evidence05_{"partial" if a.diagnostic_partial else "local"}_{datetime.now():%Y%m%d_%H%M%S_%f}'
    folder.mkdir(parents=True,exist_ok=False); pred=folder/'predictions.csv'; report=folder/'report'
    cmd=[sys.executable,str(scripts/'export_evidence05.py'),'--dev-run',str(home),'--engine-root',str(root),'--data-dir',str(gs/'dev'),'--manifest',str(gs/'MANIFEST.sha256'),'--out',str(pred)]
    if a.diagnostic_partial: cmd.append('--diagnostic-partial')
    subprocess.run(cmd,check=True)
    args=[sys.executable,str(home/'evaluate.py'),'evaluate','--data-dir',str(gs/'dev'),'--manifest',str(gs/'MANIFEST.sha256'),'--truth',str(gs/'truth/dev_truth.csv'),'--taxonomy',str(gs/'truth/taxonomy_reference.csv')]
    if baseline_ok:
        new=json.loads(pred.with_suffix('.run.json').read_text(encoding='utf-8'))
        # Only intentional backend changes are allowed for this controlled comparison.
        allow={'backend/app/classification/datalens_confidence.py','backend/app/classification/datalens_decision.py','backend/app/classification/datalens_v17_hypothesis.py','scripts/scan_data_asset.py'}
        oldhash={k.replace(chr(92),'/'):v for k,v in meta.get('source_sha256',{}).items()}; newhash={k.replace(chr(92),'/'):v for k,v in new.get('source_sha256',{}).items()}
        changed={k for k in set(oldhash)|set(newhash) if oldhash.get(k)!=newhash.get(k)}
        comparable=(meta.get('input_sha256')==new.get('input_sha256') and meta.get('minilm_loaded')==new.get('minilm_loaded') and not(changed-allow) and [(x.get('dataset'),x.get('entity_model_loaded')) for x in meta.get('runtime',[])]==[(x.get('dataset'),x.get('entity_model_loaded')) for x in new.get('runtime',[])])
        if comparable: args+=['--pred',f'Evidence04_local={base/"predictions.csv"}','--baseline','Evidence04_local']
        else: print('WARNING: baseline settings/source differ; reporting Evidence05 alone.',flush=True)
    args+=['--pred',f'Evidence05_{"partial" if a.diagnostic_partial else "local"}={pred}','--out',str(report),'--calib-target','strict']
    subprocess.run(args,check=True)
    subprocess.run([sys.executable,str(scripts/'check_evidence05_calibration.py'),'--dev-run',str(home),'--pred',str(pred),'--out',str(report/'calibration_candidate.json')],check=True)
    print(f'\nDONE. Zip this entire run folder and send it:\n{folder}',flush=True)

if __name__=='__main__':main()
