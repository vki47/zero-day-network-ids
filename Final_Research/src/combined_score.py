"""Replay nine original detectors on an external capture. Run after combined_sample."""
import sys
import joblib, torch, pandas as pd, numpy as np
from combined_sample import OUT, block, RECORDS
from followup_v3 import hashes, inputs, ROOT, make_graphs, graph_scores, ae_scores, EGraphSAGE, Autoencoder, signed_log
SEEDS=(7,19,43)
MODELS=('EGraphSAGE','Autoencoder','IsolationForest')
def load_models():
    models={}
    for name in MODELS:
        for seed in SEEDS:
            path=ROOT/'models'/f'Exploits_{seed}_{name}'
            if name=='IsolationForest':
                model=joblib.load(path.with_suffix('.joblib'))
            else:
                ck=torch.load(path.with_suffix('.pt'),weights_only=True)
                model=Autoencoder(ck['dimension']) if name=='Autoencoder' else EGraphSAGE(ck['dimension'],ck['hidden_dim'])
                model.load_state_dict(ck['state_dict'])
            models[name,seed]=model
    return models
def run(dataset):
    source,cols=inputs()
    h=hashes(source,cols)
    prep=joblib.load(ROOT/'models/preprocessor.joblib')
    models=load_models()
    records=[]
    for i in range(3):
        path=ROOT/'data/external'/dataset/f'block{i}.csv'
        chunks=[]
        selected=0
        for raw in pd.read_csv(path,chunksize=100000):
            selected+=len(raw)
            ok=raw.FLOW_END_MILLISECONDS<(raw.FLOW_START_MILLISECONDS//60000+1)*60000
            chunks.append(raw.loc[ok].copy())
        target=pd.concat(chunks,ignore_index=True)
        del chunks
        within=len(target)
        target.drop_duplicates(subset=[c for c in target if c!='row_id'],inplace=True)
        unique=len(target)
        target=target.loc[~hashes(target,cols).isin(h)].reset_index(drop=True)
        target['window']=target.FLOW_START_MILLISECONDS//60000
        assert all(block(int(w))==i for w in target.window.unique())
        assert len(target) and target.row_id.is_unique and set(target.Label.unique())<={0,1}
        record=dict(dataset=dataset,block=i,selected=selected,crossing=selected-within,duplicates=within-unique,overlap=unique-len(target),retained=len(target),minutes=target.window.nunique(),attacks=int(target.Label.sum()))
        print(record,flush=True)
        records.append(record)
        detail=target[['row_id','window','Label']].copy()
        scores={f'{m}_{s}':np.full(len(target),np.nan) for m,s in models}
        groups=target.groupby('window',sort=True).indices
        batches=[]
        batch=[]
        n=0
        for idx in groups.values():
            if batch and n+len(idx)>60000:
                batches.append(np.concatenate(batch))
                batch=[]
                n=0
            batch.append(idx)
            n+=len(idx)
        batches.append(np.concatenate(batch))
        for idx in batches:
            q=target.iloc[idx].reset_index(drop=True)
            x=prep.transform(q[cols].replace([np.inf,-np.inf],np.nan)).astype(np.float32)
            graphs=make_graphs(q,x)
            for (name,seed),model in models.items():
                p=graph_scores(model,graphs,len(x)) if name=='EGraphSAGE' else ae_scores(model,x) if name=='Autoencoder' else -model.score_samples(x)
                scores[f'{name}_{seed}'][idx]=p
            del graphs,x,q
        del target
        for k,p in scores.items():
            assert np.isfinite(p).all()
            detail[k]=p
        detail.to_csv(OUT/f'{dataset}_{i}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
        del detail,scores
    pd.DataFrame(records).to_csv(OUT/f'{dataset}_support.csv',index=False)
if __name__=='__main__':
    for dataset in sys.argv[1:] or RECORDS: run(dataset)
