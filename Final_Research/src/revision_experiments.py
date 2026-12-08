"""Post-review diagnostics. Original checkpoints and metrics are never overwritten.

These are exploratory additions specified after seeing the original results.
Select configurations on development AP only; calibrate on separate benign rows.
Label-conditioned context interventions and adaptation are oracle diagnostics.
"""
from pathlib import Path
from runtime_setup import configure_runtime
configure_runtime()
import json, hashlib, sys, platform, time
import numpy as np
import pandas as pd
import joblib, torch
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import NearestNeighbors
from sklearn.metrics import average_precision_score
from run_benchmark import signed_log, transformer, threshold, measure
from models import EGraphSAGE, make_graphs, graph_scores
from revision_storage import checkpoint_path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/revision_20261208'
SEEDS = [7,19,43]
FAMILIES = ['Exploits','Fuzzers','Generic','Reconnaissance','DoS','Backdoor','Shellcode','Worms']
torch.set_num_threads(1)

def save(name, rows):
    pd.DataFrame(rows).to_csv(OUT/f'{name}.csv',index=False)

def main():
    OUT.mkdir(exist_ok=True)
    started=time.time()
    run_fits='--diagnostics-only' not in sys.argv
    d=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz')
    features=json.loads((ROOT/'data/model_features.json').read_text())['raw_columns']
    d[features]=d[features].replace([np.inf,-np.inf],np.nan)
    parts={s:d[d.partition==s].reset_index(drop=True) for s in ['train','development','calibration','test','later']}
    prep=joblib.load(ROOT/'models/preprocessor.joblib')
    xs={s:prep.transform(q[features]).astype(np.float32) for s,q in parts.items()}
    rows=[]; candidates=[]; score_frames=[]
    def record(name,family,seed,model,score,cal,selection):
        t=threshold(cal,.01)
        for s in ['test','later']:
            rows.append(dict(model=name,held_out=family,seed=seed,partition=s,selection=selection,**measure(parts[s],score[s],t,family)))
            q=parts[s][['row_id','window','Label','Attack']].copy()
            q['score']=score[s];q['partition']=s;q['model']=name;q['held_out']=family;q['seed']=seed
            score_frames.append(q)
        if name not in {'kNN','IF_benign_selected'} or family==FAMILIES[0]:
            joblib.dump(model,checkpoint_path(OUT,family,seed,name))

    # A benign-only model is fit once per seed, then evaluated by family.
    bt=xs['train'][parts['train'].Label==0]
    bd=xs['development'][parts['development'].Label==0]
    for seed in SEEDS if run_fits else []:
        fitted=[]
        for size in [256,2048,8192]:
            model=IsolationForest(n_estimators=200,max_samples=min(size,len(bt)),random_state=seed,n_jobs=1).fit(bt)
            # No attack labels select this benign-only model: benign dev upper-tail stability.
            a=-model.score_samples(bt); b=-model.score_samples(bd)
            objective=abs(float((b>threshold(a,.01)).mean())-.01)
            fitted.append((objective,size,model))
            candidates.append(dict(model='IF_benign_selected',held_out='shared',seed=seed,config=size,criterion='absolute benign development FPR deviation from .01',objective=objective))
        _,size,model=min(fitted,key=lambda t:(t[0],t[1]))
        scores={s:-model.score_samples(xs[s]) for s in ['test','later']}
        cal=-model.score_samples(xs['calibration'][parts['calibration'].Label==0])
        for family in FAMILIES: record('IF_benign_selected',family,seed,model,scores,cal,f'max_samples={size}; benign development only')
        # kNN novelty baseline: distance to closest benign training flow.
        knn=NearestNeighbors(n_neighbors=1,n_jobs=1).fit(bt)
        scores={s:knn.kneighbors(xs[s],return_distance=True)[0][:,0] for s in ['test','later']}
        cal=knn.kneighbors(xs['calibration'][parts['calibration'].Label==0],return_distance=True)[0][:,0]
        for family in FAMILIES: record('kNN',family,seed,knn,scores,cal,'k=1; fixed before revision run; deterministic repetitions share fit')
        for family in FAMILIES:
            tr=parts['train'].Attack!=family;dev=parts['development'].Attack!=family
            best=None
            for leaf in [1,10,50]:
                rf=RandomForestClassifier(n_estimators=200,min_samples_leaf=leaf,max_features='sqrt',class_weight='balanced_subsample',random_state=seed,n_jobs=1)
                rf.fit(xs['train'][tr],parts['train'].loc[tr,'Label'])
                ap=average_precision_score(parts['development'].loc[dev,'Label'],rf.predict_proba(xs['development'][dev])[:,1])
                candidates.append(dict(model='RandomForest',held_out=family,seed=seed,config=leaf,criterion='known attack development AP',objective=ap))
                if best is None or ap>best[0]:best=(ap,leaf,rf)
            _,leaf,rf=best
            scores={s:rf.predict_proba(xs[s])[:,1] for s in ['test','later']}
            cal=rf.predict_proba(xs['calibration'][parts['calibration'].Label==0])[:,1]
            record('RandomForest',family,seed,rf,scores,cal,f'min_samples_leaf={leaf}; development AP')
            print('baselines',seed,family,flush=True)
        save('baseline_metrics',rows);save('development_candidates',candidates)
    if run_fits:pd.concat(score_frames).to_csv(OUT/'baseline_scores.csv.gz',index=False)

    # Retrained feature-family ablations: destination service, temporal, other numeric.
    groups={'service':[c for c in features if c in ['PROTOCOL','L7_PROTO','L4_DST_PORT']],
            'temporal':[c for c in features if any(k in c for k in ['IAT','DURATION','SECOND','MILLISECONDS'])]}
    groups['other']=[c for c in features if c not in groups['service']+groups['temporal']]
    ablations=[]
    variants=[('all',features)]+[(f'only_{k}',v) for k,v in groups.items()]+[(f'without_{k}',[c for c in features if c not in v]) for k,v in groups.items()]
    for variant,cols in variants if run_fits else []:
        p,v=transformer(parts['train'][parts['train'].Label==0],cols)
        x={s:p.transform(q[v]).astype(np.float32) for s,q in parts.items()}
        for family in FAMILIES[:4]:
            keep=parts['train'].Attack!=family
            rf=RandomForestClassifier(n_estimators=100,min_samples_leaf=10,class_weight='balanced',random_state=7,n_jobs=1).fit(x['train'][keep],parts['train'].loc[keep,'Label'])
            t=threshold(rf.predict_proba(x['calibration'][parts['calibration'].Label==0])[:,1],.01)
            for s in ['test','later']:
                ablations.append(dict(variant=variant,held_out=family,seed=7,partition=s,columns=json.dumps(cols),**measure(parts[s],rf.predict_proba(x[s])[:,1],t,family)))
    if run_fits:save('feature_ablations',ablations)

    # Same fixed checkpoint; keep every benign edge, thin only attack context.
    context=[]; rolling=[]
    for family in FAMILIES[:4]:
        for seed in SEEDS:
            ck=torch.load(ROOT/'models'/f'{family}_{seed}_EGraphSAGE.pt',weights_only=True)
            model=EGraphSAGE(ck['dimension'],ck['hidden_dim']);model.load_state_dict(ck['state_dict'])
            raw={s:parts[s][parts[s].Attack!=family].reset_index(drop=True) if s=='calibration' else parts[s] for s in ['calibration','later']}
            original=pd.read_csv(ROOT/'results/scores'/f'{family}_{seed}_EGraphSAGE.csv.gz')
            t=threshold(original[(original.partition=='calibration')&(original.Label==0)].score.to_numpy(),.01)
            prevalence=float(raw['calibration'].Label.mean())
            for s,q in raw.items():
                for mode in ['observed','benign_only','matched_prevalence']:
                    repetitions=range(5) if mode=='matched_prevalence' else range(1)
                    for rep in repetitions:
                        rng=np.random.default_rng(7100+rep)
                        keep=q.Label==0
                        if mode=='observed':keep=np.ones(len(q),dtype=bool)
                        elif mode=='matched_prevalence':
                            keep=keep.to_numpy(copy=True)
                            for _,idx in q.groupby('window').indices.items():
                                idx=np.asarray(idx);attack=idx[q.iloc[idx].Label.to_numpy()==1];nb=int((q.iloc[idx].Label==0).sum())
                                n=min(len(attack),int(round(nb*prevalence/max(1-prevalence,1e-12))))
                                if n:keep[rng.choice(attack,n,replace=False)]=True
                        a=q[keep].reset_index(drop=True);x=prep.transform(a[features]).astype(np.float32)
                        scores=graph_scores(model,make_graphs(a,x),len(a));benign=a.Label==0
                        # Paired benign IDs are identical across all interventions.
                        assert set(a.loc[benign,'row_id'])==set(q.loc[q.Label==0,'row_id'])
                        context.append(dict(held_out=family,seed=seed,partition=s,context=mode,repetition=rep,benign=int(benign.sum()),attacks=int((~benign).sum()),fpr=float((scores[benign]>t).mean()),median_benign_score=float(np.median(scores[benign])),threshold=t,target_prevalence=prevalence))
            # Oracle rolling calibration: threshold uses only PREVIOUS windows' verified benign scores.
            cal=original[(original.partition=='calibration')&(original.Label==0)].score.to_numpy()
            history=[cal];later=original[original.partition=='later'].sort_values(['window','row_id'])
            for w,a in later.groupby('window',sort=True):
                rolling_t=threshold(np.concatenate(history[-4:]),.01)
                for mode,tt in [('fixed',t),('oracle_rolling',rolling_t)]:
                    rolling.append(dict(held_out=family,seed=seed,window=int(w),mode=mode,**measure(a,a.score.to_numpy(),tt,family)))
                history.append(a.loc[a.Label==0,'score'].to_numpy())
    save('graph_context_interventions',context);save('rolling_calibration',rolling)

    # Verify benign-only folds are identical predictions, rather than independent fits.
    reuse=[]
    for name in ['Autoencoder','IsolationForest']:
        for seed in SEEDS:
            arrays=[]
            for f in FAMILIES:
                q=pd.read_csv(ROOT/'results/scores'/f'{f}_{seed}_{name}.csv.gz')
                arrays.append(q[q.partition=='test'].sort_values('row_id').score.to_numpy())
            reuse.append(dict(model=name,seed=seed,folds=len(arrays),identical_test_scores=all(np.array_equal(arrays[0],a) for a in arrays[1:])))
    (OUT/'verification.json').write_text(json.dumps(dict(benign_fold_reuse=reuse,baseline_rows=len(pd.read_csv(OUT/'baseline_metrics.csv')),feature_ablation_rows=len(pd.read_csv(OUT/'feature_ablations.csv')),context_rows=len(context),rolling_rows=len(rolling),elapsed_seconds_this_invocation=time.time()-started,python=sys.version,platform=platform.platform(),protocol='post-review exploratory diagnostics; original results preserved',limitations=['Primary neural fits use one dataset; separate tabular external tests are in external_metrics.csv','Oracle context removal uses true labels','Oracle rolling requires verified benign labels after each completed window','kNN repetitions and benign-only family folds are not independent fits']),indent=2))
    print('revision experiments complete',flush=True)

if __name__=='__main__':main()
