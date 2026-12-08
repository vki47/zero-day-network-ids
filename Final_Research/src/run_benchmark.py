"""Execute frozen real-data LOAFO experiments and persist every model and score."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from runtime_setup import configure_runtime
configure_runtime()
import numpy as np
import pandas as pd
import torch
from torch import nn
import copy,json,time,platform,hashlib,joblib,argparse
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler,OneHotEncoder,FunctionTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score,roc_auc_score,precision_recall_curve
from models import Autoencoder,EGraphSAGE,EdgeMLP,make_graphs,graph_scores,ae_scores
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)

def signed_log(x): return np.sign(x)*np.log1p(np.abs(x))

def transformer(train,features):
    varying=[c for c in features if train[c].nunique(dropna=False)>1]
    categorical=[c for c in ['PROTOCOL','L7_PROTO','L4_DST_PORT'] if c in varying]
    numeric=[c for c in varying if c not in categorical]
    p=ColumnTransformer([('numeric',Pipeline([('impute',SimpleImputer(strategy='median')),('log',FunctionTransformer(signed_log)),('scale',StandardScaler())]),numeric),('categorical',OneHotEncoder(handle_unknown='infrequent_if_exist',min_frequency=20,sparse_output=False),categorical)],remainder='drop',sparse_threshold=0)
    p.fit(train[varying])
    return p,varying

def fit_neural(name,d,xtrain,xdev,graphs,devgraphs,seed,cfg):
    torch.manual_seed(seed);rng=np.random.default_rng(seed)
    model=Autoencoder(d) if name=='Autoencoder' else EdgeMLP(d) if name=='EdgeMLP' else EGraphSAGE(d,cfg['hidden_dim'])
    opt=torch.optim.Adam(model.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay'])
    if name!='Autoencoder':
        ys=np.concatenate([g['y'].numpy() for g in graphs]);pos=float((ys==0).sum()/max(1,(ys==1).sum()))
        criterion=nn.BCEWithLogitsLoss(pos_weight=torch.tensor(pos))
    best=np.inf if name=='Autoencoder' else -np.inf; best_state=None;history=[]
    started=time.perf_counter()
    for epoch in range(1,cfg['epochs']+1):
        model.train();losses=[]
        if name=='Autoencoder':
            indices=rng.permutation(len(xtrain))
            for idx in np.array_split(indices,max(1,int(np.ceil(len(indices)/cfg['ae_batch_size'])))):
                x=torch.tensor(xtrain[idx],dtype=torch.float32);loss=((model(x)-x)**2).mean()
                opt.zero_grad();loss.backward();opt.step();losses.append(float(loss.detach()))
            value=float(ae_scores(model,xdev).mean());improved=value<best
        else:
            for i in rng.permutation(len(graphs)):
                g=graphs[i];loss=criterion(model(g),g['y'])
                opt.zero_grad();loss.backward();opt.step();losses.append(float(loss.detach()))
            ds=graph_scores(model,devgraphs,len(xdev));dy=np.concatenate([g['y'].numpy() for g in devgraphs])
            # dev labels must be aligned to the unsorted global score indices.
            dy=np.empty(len(xdev));
            for g in devgraphs: dy[g['idx']]=g['y'].numpy()
            value=float(average_precision_score(dy,ds));improved=value>best
        if improved:best=value;best_state=copy.deepcopy(model.state_dict());chosen=epoch
        history.append({'epoch':epoch,'train_loss':float(np.mean(losses)),'development_criterion':value})
    model.load_state_dict(best_state)
    return model,history,chosen,time.perf_counter()-started

def threshold(scores,alpha):
    k=int(np.ceil((len(scores)+1)*(1-alpha)))
    return float(np.sort(scores)[k-1]) if k<=len(scores) else float('inf')

def f1_threshold(y,s):
    p,r,t=precision_recall_curve(y,s);f=2*p[:-1]*r[:-1]/np.maximum(p[:-1]+r[:-1],1e-12)
    return float(t[int(np.argmax(f))]) if len(t) else float('inf')

def measure(df,s,t,heldout):
    y=df.Label.to_numpy().astype(bool);pred=s>t;u=(df.Attack==heldout).to_numpy();known=y&~u
    tp=int((pred&y).sum());fp=int((pred&~y).sum());fn=int((~pred&y).sum());tn=int((~pred&~y).sum())
    return {'n':len(df),'benign':int((~y).sum()),'attacks':int(y.sum()),'unseen_n':int(u.sum()),'tp':tp,'fp':fp,'fn':fn,'tn':tn,'precision':tp/(tp+fp) if tp+fp else 0.,'recall':tp/(tp+fn) if tp+fn else np.nan,'f1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.,'fpr':fp/max(1,fp+tn),'unseen_recall':float(pred[u].mean()) if u.any() else np.nan,'known_recall':float(pred[known].mean()) if known.any() else np.nan,'ap':float(average_precision_score(y,s)) if y.any() else np.nan,'roc_auc':float(roc_auc_score(y,s)) if y.any() and (~y).any() else np.nan,'threshold':t}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--folds',nargs='*');args=parser.parse_args()
    cfg=json.loads((ROOT/'configs/benchmark.json').read_text());(ROOT/'logs/executed_config.json').write_text(json.dumps(cfg,indent=2))
    for folder in ['models','results','results/scores','results/training']: (ROOT/folder).mkdir(parents=True,exist_ok=True)
    data=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz');features=json.loads((ROOT/'data/leakage_audit.json').read_text())['features']
    data[features]=data[features].replace([np.inf,-np.inf],np.nan)
    raw={s:data[data.partition==s].reset_index(drop=True) for s in ['train','development','calibration','test','later']}
    p,varying=transformer(raw['train'][raw['train'].Label==0],features)
    joblib.dump(p,ROOT/'models/preprocessor.joblib')
    (ROOT/'data/model_features.json').write_text(json.dumps({'raw_columns':varying,'transformed_dimension':int(p.transform(raw['train'].iloc[:1]).shape[1]),'numeric_transform':'signed log1p then train-benign StandardScaler','categorical':'one hot PROTOCOL L7_PROTO L4_DST_PORT min frequency 20; unknown maps to infrequent bucket where present','fit_rows':'benign training only','constant_columns_removed':[c for c in features if c not in varying]},indent=2))
    xs={s:p.transform(df[varying]).astype(np.float32) for s,df in raw.items()}
    assert all(np.isfinite(x).all() for x in xs.values())
    env={'python':sys.version,'torch':torch.__version__,'platform':platform.platform(),'processor':platform.processor(),'threads':1,'device':'CPU','numpy':np.__version__,'pandas':pd.__version__}
    import sklearn;env['sklearn']=sklearn.__version__
    (ROOT/'logs/environment.json').write_text(json.dumps(env,indent=2))
    import importlib.metadata as metadata
    (ROOT/'requirements.txt').write_text('\n'.join(f'{package}=={metadata.version(package)}' for package in ['torch','numpy','pandas','scikit-learn','matplotlib','python-docx','reportlab','PyMuPDF','joblib'])+'\n')
    rows=[];costs=[];foldcounts=[];audits=[]
    for family in cfg['held_out_families']:
        if args.folds and family not in args.folds:continue
        if not (raw['test'].Attack==family).any():
            print('NOT ESTIMABLE in primary test:',family,flush=True);continue
        parts={};xx={}
        for s in ['train','development']:
            keep=raw[s].Attack!=family;parts[s]=raw[s][keep].reset_index(drop=True);xx[s]=xs[s][keep]
        for s in ['calibration','test','later']:
            # Calibration uses unlabeled window context excluding the held-out family;
            # only benign scores determine the rank threshold.
            keep=raw[s].Attack!=family if s=='calibration' else np.ones(len(raw[s]),dtype=bool)
            parts[s]=raw[s][keep].reset_index(drop=True);xx[s]=xs[s][keep]
        for s in parts:
            for cls,n in parts[s].Attack.value_counts().items():foldcounts.append({'held_out':family,'partition':s,'class':cls,'rows':int(n)})
        assert all(not (parts[s].Attack==family).any() for s in ['train','development','calibration'])
        audits.append({'held_out':family,'unseen_in_fit_selection_calibration':0,'test_unseen_count':int((parts['test'].Attack==family).sum())})
        graph_start=time.perf_counter()
        gg={s:make_graphs(parts[s],xx[s]) for s in parts}
        rewired={s:make_graphs(parts[s],xx[s],True,cfg['split_seed']) for s in parts}
        graph_cost=time.perf_counter()-graph_start
        benign_train=xx['train'][parts['train'].Label==0];benign_dev=xx['development'][parts['development'].Label==0]
        for seed in cfg['model_seeds']:
            for name in ['IsolationForest','Autoencoder','EGraphSAGE','EdgeMLP','RewiredSAGE']:
                tag=f'{family}_{seed}_{name}';start=time.perf_counter()
                checkpoint=ROOT/'models'/f'{tag}.joblib' if name=='IsolationForest' else ROOT/'models'/f'{tag}.pt'
                if checkpoint.exists() and (ROOT/'results/scores'/f'{tag}.csv.gz').exists() and (ROOT/'results'/f'{tag}_metrics.json').exists():
                    rows.extend(json.loads((ROOT/'results'/f'{tag}_metrics.json').read_text()));costs.append(json.loads((ROOT/'results'/f'{tag}_cost.json').read_text()));print('resume',tag,flush=True);continue
                graphs=rewired if name=='RewiredSAGE' else gg
                if name=='IsolationForest':
                    model=IsolationForest(n_estimators=cfg['if_trees'],max_samples=cfg['if_max_samples'],random_state=seed,n_jobs=1).fit(benign_train)
                    fit_time=time.perf_counter()-start;chosen=0;joblib.dump(model,checkpoint)
                else:
                    model,hist,chosen,fit_time=fit_neural(name,xx['train'].shape[1],benign_train,benign_dev if name=='Autoencoder' else xx['development'],graphs['train'],graphs['development'],seed,cfg)
                    torch.save({'state_dict':model.state_dict(),'model':name,'dimension':xx['train'].shape[1],'hidden_dim':cfg['hidden_dim'],'selected_epoch':chosen},checkpoint)
                    pd.DataFrame(hist).to_csv(ROOT/'results/training'/f'{tag}.csv',index=False)
                score_start=time.perf_counter();scores={}
                for s in ['development','calibration','test','later']:
                    scores[s]=-model.score_samples(xx[s]) if name=='IsolationForest' else ae_scores(model,xx[s]) if name=='Autoencoder' else graph_scores(model,graphs[s],len(parts[s]))
                score_time=time.perf_counter()-score_start
                cal=scores['calibration'][parts['calibration'].Label==0]
                own=[]
                for alpha in cfg['alphas']:
                    t=threshold(cal,alpha)
                    for s in ['test','later']:
                        own.append({'held_out':family,'seed':seed,'model':name,'partition':s,'operating_point':f'FPR{alpha}',**measure(parts[s],scores[s],t,family)})
                t=f1_threshold(parts['development'].Label.to_numpy(),scores['development'])
                for s in ['test','later']:
                    own.append({'held_out':family,'seed':seed,'model':name,'partition':s,'operating_point':'development_F1',**measure(parts[s],scores[s],t,family)})
                all_scores=[]
                for s in scores:
                    a=parts[s][['row_id','window','Attack','Label']].copy();a['partition']=s;a['score']=scores[s];all_scores.append(a)
                pd.concat(all_scores,ignore_index=True).to_csv(ROOT/'results/scores'/f'{tag}.csv.gz',index=False)
                cost={'held_out':family,'seed':seed,'model':name,'fit_seconds':fit_time,'all_scoring_seconds':score_time,'graph_build_seconds_both_versions':graph_cost,'selected_epoch':chosen,'parameters':sum(v.numel() for v in model.parameters()) if name!='IsolationForest' else None}
                (ROOT/'results'/f'{tag}_metrics.json').write_text(json.dumps(own,indent=2,allow_nan=False))
                (ROOT/'results'/f'{tag}_cost.json').write_text(json.dumps(cost,indent=2))
                rows.extend(own);costs.append(cost)
                pd.DataFrame(rows).to_csv(ROOT/'results/metrics.csv',index=False)
                pd.DataFrame(costs).to_csv(ROOT/'results/costs.csv',index=False)
                print(tag,'selected',chosen,'fit seconds',round(fit_time,2),'unseen recall',round(own[0]['unseen_recall'],4),flush=True)
        pd.DataFrame(foldcounts).to_csv(ROOT/'data/fold_counts.csv',index=False)
        (ROOT/'data/heldout_audit.json').write_text(json.dumps(audits,indent=2))
    print('COMPLETE',len(rows),'metric rows',flush=True)

if __name__=='__main__':main()
