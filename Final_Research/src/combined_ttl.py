"""Paired retraining of the three original detectors without packet TTL."""
from followup_source import FAMILIES, inputs, ROOT, transformer, fit_neural, make_graphs, graph_scores, ae_scores, threshold, measure
from sklearn.ensemble import IsolationForest
import json, numpy as np, pandas as pd
OUT=ROOT/'results/combined'
OUT.mkdir(exist_ok=True)
cfg=json.loads((ROOT/'configs/benchmark.json').read_text())
data, cols=inputs()
train=data.query("partition=='train' and Label==0")
prep,keep=transformer(train,[c for c in cols if c not in ('MIN_TTL','MAX_TTL')])
assert len(keep)==len(cols)-2
rows=[]
cached={}
for family in FAMILIES:
    parts={s:q[(q.Attack!=family)|(s in {'test','later'})].reset_index(drop=True) for s,q in data.groupby('partition')}
    xs={s:prep.transform(q[keep]).astype(np.float32) for s,q in parts.items()}
    graphs={s:make_graphs(q,xs[s]) for s,q in parts.items()}
    benign={s:xs[s][q.Label==0] for s,q in parts.items()}
    audit={s:parts[s][['row_id','window','Label','Attack']].copy() for s in ('calibration','test','later')}
    for seed in cfg['model_seeds']:
        for name in ('IsolationForest','Autoencoder','EGraphSAGE'):
            key=(name,seed)
            if name=='IsolationForest':
                if key not in cached:
                    cached[key]=IsolationForest(n_estimators=cfg['if_trees'],max_samples=cfg['if_max_samples'],random_state=seed,n_jobs=1).fit(benign['train'])
                model=cached[key]
            elif name=='Autoencoder' and key in cached:
                model=cached[key]
            else:
                model,_,_,_=fit_neural(name,xs['train'].shape[1],benign['train'],benign['development'] if name=='Autoencoder' else xs['development'],graphs['train'],graphs['development'],seed,cfg)
                if name=='Autoencoder': cached[key]=model
            preds={}
            for s,q in audit.items():
                x=xs[s]
                p=graph_scores(model,graphs[s],len(x)) if name=='EGraphSAGE' else ae_scores(model,x) if name=='Autoencoder' else -model.score_samples(x)
                assert np.isfinite(p).all()
                q[f'{name}_{seed}']=p
                preds[s]=p
            t=threshold(preds['calibration'][parts['calibration'].Label==0],.01)
            for s in ('test','later'):
                rows.append(dict(held_out=family,seed=seed,model=name,partition=s,**measure(parts[s],preds[s],t,family)))
        print(family,seed,flush=True)
    pd.concat(audit,names=['partition','idx']).reset_index().drop(columns='idx').to_csv(OUT/f'{family}_ttl.csv.gz',index=False)
df=pd.DataFrame(rows)
df.to_csv(OUT/'ttl.csv',index=False)
print(df.groupby(['partition','model'])[['unseen_recall','fpr']].mean())
