"""Shared operations for the chronological and transfer extensions."""
from extend_sample import ROOT, CACHE, OUT, NEW, TARGETS, ROLES
from run_benchmark import transformer, fit_neural, make_graphs, graph_scores, ae_scores, threshold, signed_log
from followup_v3 import hashes, EGraphSAGE, Autoencoder
from followup_source import FAMILIES
from sklearn.ensemble import IsolationForest
from sklearn.metrics import roc_auc_score
import numpy as np, pandas as pd, torch, json, hashlib, joblib
CFG=json.loads((ROOT/'configs/benchmark.json').read_text())
SEEDS=[7,19,43]
MODELS=['EGraphSAGE','Autoencoder','IsolationForest']
COLS=json.loads((ROOT/'data/model_features.json').read_text())['raw_columns']
RED=[c for c in COLS if c not in ['MIN_TTL','MAX_TTL']]
def read(p):return pd.read_csv(p,float_precision='round_trip')
def save(rows,path):pd.DataFrame(rows).to_csv(path,index=False)
def data(code,width):
    bins=read(OUT/f'{code}_bins.csv').set_index('bin')
    df=pd.read_csv(CACHE/f'{code}.csv')
    assert len(df)==bins.rows.sum()
    df['minute']=df.FLOW_START_MILLISECONDS//60000
    df['bin']=df.minute//5
    df['window']=df.minute//width
    df['role']=df.bin.map(bins.role)
    assert df.role.notna().all()
    counts=[]
    seen={};use=[COLS] if code=='unsw' else [COLS,RED]
    if code!='unsw':
        old=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz')
        for cols in use:seen[len(cols)]=set(hashes(old,cols))
    keep=[]
    for role in ROLES:
        q=df[df.role==role]
        n=len(q);a=int(q.Label.sum())
        q=q[q.FLOW_END_MILLISECONDS<(q.window+1)*width*60000]
        within=len(q)
        q=q.drop_duplicates(subset=[c for c in q if c!='row_id'])
        uniq=len(q)
        ok=np.ones(len(q),dtype=bool)
        for cols in use:
            ok&=~hashes(q,cols).isin(seen.setdefault(len(cols),set())).to_numpy()
        q=q.loc[ok].copy()
        for cols in use: seen[len(cols)].update(hashes(q,cols))
        counts.append(dict(dataset=code,width=width,role=role,selected=n,selected_attacks=a,cross=n-within,duplicates=within-uniq,purge=uniq-len(q),rows=len(q),attacks=int(q.Label.sum()),minutes=q.minute.nunique(),bins=q.bin.nunique()))
        keep.append(q)
    d=pd.concat(keep,ignore_index=True)
    assert d.row_id.is_unique and not d.groupby('window').role.nunique().gt(1).any()
    d[COLS]=d[COLS].replace([np.inf,-np.inf],np.nan)
    return d,counts
def matrix(prep,cols,q):
    x=prep.transform(q[cols]).astype(np.float32)
    assert np.isfinite(x).all()
    return x
def fit(train,dev,cols,models,seeds):
    prep,cols=transformer(train[train.Label==0],cols)
    x=matrix(prep,cols,train);ben=x[train.Label==0]
    dv=matrix(prep,cols,dev) if len(dev) else np.empty((0,x.shape[1]),np.float32)
    graphs=make_graphs(train,x);dg=make_graphs(dev,dv) if len(dev) else []
    fits={};epochs={}
    for name in models:
        if name=='EGraphSAGE' and train.Label.nunique()<2:continue
        for s in seeds:
            if name=='IsolationForest':
                model=IsolationForest(n_estimators=200,max_samples=256,random_state=s,n_jobs=1).fit(ben)
                epoch=0
            elif (name=='EGraphSAGE' and dev.Label.nunique()!=2) or (name=='Autoencoder' and not (dev.Label==0).any()):
                torch.manual_seed(s);rng=np.random.default_rng(s)
                model=EGraphSAGE(x.shape[1],32) if name=='EGraphSAGE' else Autoencoder(x.shape[1])
                opt=torch.optim.Adam(model.parameters(),lr=.001,weight_decay=.0001)
                lossfn=torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor(len(ben)/max(1,int(train.Label.sum()))))
                for epoch in range(1,31):
                    if name=='EGraphSAGE':
                        for j in rng.permutation(len(graphs)):
                            g=graphs[j];opt.zero_grad();loss=lossfn(model(g),g['y']);loss.backward();opt.step()
                    else:
                        for ids in np.array_split(rng.permutation(len(ben)),int(np.ceil(len(ben)/512))):
                            t=torch.tensor(ben[ids]);opt.zero_grad();loss=((model(t)-t)**2).mean();loss.backward();opt.step()
            else:
                model,_,epoch,_=fit_neural(name,x.shape[1],ben,dv[dev.Label==0] if name=='Autoencoder' else dv,graphs,dg,s,CFG)
            fits[name,s]=model
            epochs[name,s]=epoch
    return (prep,cols,fits),epochs
def batch_indices(q,limit=50000):
    batch=[];n=0
    for ids in q.groupby('window',sort=True).indices.values():
        if batch and n+len(ids)>limit:
            yield np.concatenate(batch)
            n=0;batch=[]
        batch.append(ids);n+=len(ids)
    if batch:yield np.concatenate(batch)
def score(bundle,q):
    prep,cols,fits=bundle
    out={k:np.full(len(q),np.nan) for k in fits}
    for idx in batch_indices(q):
        d=q.iloc[idx].reset_index(drop=True)
        x=matrix(prep,cols,d)
        gg=make_graphs(d,x) if any(k[0]=='EGraphSAGE' for k in fits) else []
        for (name,s),model in fits.items():
            p=graph_scores(model,gg,len(x)) if name=='EGraphSAGE' else ae_scores(model,x) if name=='Autoencoder' else -model.score_samples(x)
            out[name,s][idx]=p
    assert all(np.isfinite(p).all() for p in out.values())
    return out
def stats(q,p,t):
    y=q.Label.to_numpy()==1
    pred=p>t
    a=int(y.sum());b=len(y)-a;tp=int(sum(pred&y));fp=int(sum(pred&~y))
    return dict(attacks=a,benign=b,tp=tp,fp=fp,recall=tp/a if a else np.nan,fpr=fp/b if b else np.nan,
                precision=tp/(tp+fp) if tp+fp else np.nan,threshold=t)
def minute_counts(q,p,t):
    y=q.Label.to_numpy()==1;pred=p>t
    return pd.DataFrame(dict(minute=q.minute.to_numpy(),attacks=y,benign=~y,tp=y&pred,fp=~y&pred)).groupby('minute').sum().reset_index()
def frozen(name='Exploits',models=MODELS):
    base=read(ROOT/'results/metrics.csv').query("partition=='test' and held_out==@name and operating_point=='FPR0.01'")
    fits={};cuts={}
    for m in models:
        for seed in SEEDS:
            file=ROOT/'models'/f'{name}_{seed}_{m}'
            if m=='IsolationForest':model=joblib.load(file.with_suffix('.joblib'))
            else:
                ck=torch.load(file.with_suffix('.pt'),weights_only=True)
                model=Autoencoder(ck['dimension']) if m=='Autoencoder' else EGraphSAGE(ck['dimension'],32)
                model.load_state_dict(ck['state_dict'])
            fits[m,seed]=model
            cuts[m,seed]=base.query('model==@m and seed==@seed').threshold.item()
    return (joblib.load(ROOT/'models/preprocessor.joblib'),COLS,fits),cuts
