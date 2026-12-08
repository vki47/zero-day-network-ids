"""Recompute revision metrics from per-flow scores and replay saved baselines.

Original neural checkpoints are checked by verify_checkpoints.py on all four
scored partitions. Feature and split sensitivity get arithmetic checks; their
fits are not claimed to have independent checkpoint replay.
"""
from pathlib import Path
from runtime_setup import configure_runtime
configure_runtime()
import json,zipfile,hashlib
import pandas as pd
import numpy as np
import joblib
from sklearn.metrics import average_precision_score,roc_auc_score
from run_benchmark import signed_log, transformer
from sklearn.ensemble import RandomForestClassifier
from models import EGraphSAGE, make_graphs, graph_scores
import torch
from revision_storage import existing_checkpoint
torch.set_num_threads(1)
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/revision_20261208'

def cutoff(a,alpha=.01):
    # Independently written order statistic, with +infinity for insufficient n.
    rank=int(np.ceil((len(a)+1)*(1-alpha)))
    return float(np.partition(a,rank-1)[rank-1]) if rank<=len(a) else float('inf')

def check(q,t,r,family=None):
    y=q.Label.to_numpy()==1;p=q.score.to_numpy()>t
    numbers={'tp':int(sum(p&y)),'fp':int(sum(p&~y)),'tn':int(sum(~p&~y)),'fn':int(sum(~p&y)),'n':len(q),'benign':int(sum(~y)),'attacks':int(sum(y))}
    for k,v in numbers.items():assert v==int(r[k]),(k,v,r[k])
    n=numbers
    rates={'recall':n['tp']/max(1,n['tp']+n['fn']),'fpr':n['fp']/max(1,n['fp']+n['tn']),'precision':n['tp']/max(1,n['tp']+n['fp']),'f1':2*n['tp']/max(1,2*n['tp']+n['fp']+n['fn']),'ap':average_precision_score(y,q.score)}
    if family:
        u=q.Attack.to_numpy()==family
        rates['unseen_recall']=p[u].mean() if u.any() else np.nan
        assert int(u.sum())==int(r['unseen_n'])
    for k,v in rates.items():
        if k in r:assert np.isclose(v,float(r[k]),atol=1e-12,equal_nan=True),(k,v,r[k])

def main():
    original=json.loads((ROOT/'results/checkpoint_verification.json').read_text())
    assert original['all_passed'] and original['checkpoints_replayed']==120
    assert all({x['partition'] for x in row['partitions']}=={'development','calibration','test','later'} for row in original['details'])
    assert cutoff(np.array([1.,2.]),.01)==float('inf')
    assert cutoff(np.arange(100.),.01)==99. and not (99.>99.)
    data=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz')
    cols=json.loads((ROOT/'data/model_features.json').read_text())['raw_columns']
    data[cols]=data[cols].replace([np.inf,-np.inf],np.nan)
    parts={s:data[data.partition==s].reset_index(drop=True) for s in ['train','development','calibration','test','later']}
    prep=joblib.load(ROOT/'models/preprocessor.joblib');x={s:prep.transform(q[cols]).astype(np.float32) for s,q in parts.items()}
    b=pd.read_csv(OUT/'baseline_metrics.csv',float_precision='round_trip');scores=pd.read_csv(OUT/'baseline_scores.csv.gz',float_precision='round_trip')
    verified=0;replayed=0
    knn_reference=None;knn_cache={}
    for (model,family,seed),rows in b.groupby(['model','held_out','seed']):
        fitted=joblib.load(existing_checkpoint(OUT,family,seed,model))
        if model=='kNN':
            if knn_reference is None:knn_reference=fitted._fit_X.copy()
            else:assert np.array_equal(knn_reference,fitted._fit_X)
        def predict(a):
            if model=='RandomForest':return fitted.predict_proba(a)[:,1]
            if model=='kNN':
                # Repeated deterministic fits have exactly the same training matrix.
                cache_key=(a.shape,hash(a.tobytes()))
                if cache_key not in knn_cache:knn_cache[cache_key]=fitted.kneighbors(a,return_distance=True)[0][:,0]
                return knn_cache[cache_key]
            return -fitted.score_samples(a)
        t=cutoff(predict(x['calibration'][parts['calibration'].Label==0]))
        for _,r in rows.iterrows():
            q=scores[(scores.model==model)&(scores.held_out==family)&(scores.seed==seed)&(scores.partition==r.partition)]
            assert np.array_equal(q.row_id,parts[r.partition].row_id)
            assert np.isclose(t,r.threshold,rtol=1e-12,atol=1e-12)
            # Benign-only models are repeated by family; avoid redundant replay.
            if model=='RandomForest' or family=='Exploits':
                assert np.allclose(predict(x[r.partition]),q.score,rtol=1e-6,atol=1e-6)
                replayed+=1
            check(q,t,r,family);verified+=1
    # Split sensitivity: independent count and AP arithmetic on every saved flow.
    print('baseline checkpoints and metric arithmetic passed',flush=True)
    s=pd.read_csv(OUT/'split_sensitivity.csv',float_precision='round_trip');ss=pd.read_csv(OUT/'split_sensitivity_scores.csv.gz',float_precision='round_trip')
    for _,r in s.iterrows():
        q=ss[(ss.selection_seed==r.selection_seed)&(ss.design==r.design)&(ss.held_out==r.held_out)]
        assert (q.threshold==r.threshold).all()
        check(q,r.threshold,r,r.held_out);verified+=1
    # Rolling thresholds and per-window metrics reconstructed without future labels.
    roll=pd.read_csv(OUT/'rolling_calibration.csv');unseen=[]
    for (family,seed),r in roll.groupby(['held_out','seed']):
        saved=pd.read_csv(ROOT/'results/scores'/f'{family}_{seed}_EGraphSAGE.csv.gz')
        cal=saved[(saved.partition=='calibration')&(saved.Label==0)].score.to_numpy()
        fixed=cutoff(cal);batches=[cal]
        for w,q in saved[saved.partition=='later'].groupby('window',sort=True):
            rt=cutoff(np.concatenate(batches[-4:]))
            for mode,t in [('fixed',fixed),('oracle_rolling',rt)]:
                row=r[(r.window==w)&(r['mode']==mode)].iloc[0]
                assert np.isclose(row.threshold,t,rtol=1e-12,atol=1e-12)
                check(q,t,row,family);verified+=1
                u=q.Attack==family
                unseen.append(dict(held_out=family,seed=seed,window=w,mode=mode,unseen_n=int(u.sum()),unseen_tp=int(((q.score>t)&u).sum())))
            batches.append(q.loc[q.Label==0,'score'].to_numpy())
    pd.DataFrame(unseen).to_csv(OUT/'rolling_unseen_counts.csv',index=False)
    print('split and rolling score arithmetic passed',flush=True)
    # Observed-context aggregates must recover original score-file rates exactly.
    context=pd.read_csv(OUT/'graph_context_interventions.csv')
    for (family,seed),rows in context.groupby(['held_out','seed']):
        saved=pd.read_csv(ROOT/'results/scores'/f'{family}_{seed}_EGraphSAGE.csv.gz')
        t=cutoff(saved[(saved.partition=='calibration')&(saved.Label==0)].score.to_numpy())
        ck=torch.load(ROOT/'models'/f'{family}_{seed}_EGraphSAGE.pt',weights_only=True)
        model=EGraphSAGE(ck['dimension'],ck['hidden_dim']);model.load_state_dict(ck['state_dict'])
        for _,r in rows.iterrows():
            assert np.isclose(r.threshold,t)
            q=saved[(saved.partition==r.partition)&(saved.Label==0)]
            assert len(q)==r.benign and 0<=r.fpr<=1
            if r.context=='observed':assert np.isclose((q.score>t).mean(),r.fpr,atol=1e-12)
            # Replay each label-conditioned intervention against its original checkpoint.
            a=parts[r.partition].copy()
            if r.partition=='calibration':a=a[a.Attack!=family].reset_index(drop=True)
            mask=(a.Label==0).to_numpy(copy=True)
            if r.context=='observed':mask[:]=True
            elif r.context=='matched_prevalence':
                rng=np.random.default_rng(7100+int(r.repetition))
                for idx in a.groupby('window',sort=True).indices.values():
                    idx=np.asarray(idx);yy=a.iloc[idx].Label.to_numpy();att=idx[yy==1]
                    count=min(len(att),round(int(sum(yy==0))*r.target_prevalence/(1-r.target_prevalence)))
                    if count:mask[rng.choice(att,int(count),replace=False)]=True
            a=a[mask].reset_index(drop=True);xx=prep.transform(a[cols]).astype(np.float32)
            pred=graph_scores(model,make_graphs(a,xx),len(a));benign=a.Label==0
            assert int((~benign).sum())==r.attacks
            assert np.isclose((pred[benign]>t).mean(),r.fpr,atol=1e-12)
            assert np.isclose(np.median(pred[benign]),r.median_benign_score,rtol=1e-6,atol=1e-6)
    # Refit grouped-feature ablations from the recorded column lists.
    print('all graph context interventions replayed',flush=True)
    ab=pd.read_csv(OUT/'feature_ablations.csv');ablation_refits=0
    for (variant,family),rows in ab.groupby(['variant','held_out']):
        columns=json.loads(rows.iloc[0]['columns'])
        p,v=transformer(parts['train'][parts['train'].Label==0],columns)
        xx={s:p.transform(q[v]).astype(np.float32) for s,q in parts.items()}
        keep=parts['train'].Attack!=family
        rf=RandomForestClassifier(n_estimators=100,min_samples_leaf=10,class_weight='balanced',random_state=7,n_jobs=1).fit(xx['train'][keep],parts['train'].loc[keep,'Label'])
        t=cutoff(rf.predict_proba(xx['calibration'][parts['calibration'].Label==0])[:,1])
        for _,r in rows.iterrows():
            q=parts[r.partition].copy();q['score']=rf.predict_proba(xx[r.partition])[:,1]
            assert np.isclose(t,r.threshold,rtol=1e-12,atol=1e-12)
            check(q,t,r,family);verified+=1
        ablation_refits+=1
    # Cross-dataset models and thresholds replay against the original archive rows.
    print('all feature ablation refits passed',flush=True)
    e=pd.read_csv(OUT/'external_metrics.csv',float_precision='round_trip');es=pd.read_csv(OUT/'external_scores.csv.gz',float_precision='round_trip')
    provenance=json.loads((OUT/'external_provenance.json').read_text());external_replays=0
    prepared={}
    for entry in provenance['datasets']:
        target=entry['dataset'];manifest=pd.read_csv(OUT/f'{target}_sample_manifest.csv.gz')
        ids=set(manifest.row_id);archive=ROOT/'data/external'/target/f'{target}.zip'
        h=hashlib.sha256(archive.read_bytes()).hexdigest();assert h==entry['archive_sha256']
        chunks=[];offset=0
        with zipfile.ZipFile(archive) as z,z.open(entry['csv_member']) as f:
            for q in pd.read_csv(f,chunksize=150000):
                q['row_id']=np.arange(offset,offset+len(q));offset+=len(q);chunks.append(q[q.row_id.isin(ids)])
        q=pd.concat(chunks);assert len(q)==len(ids)
        q=q.sort_values('row_id');prepared[target]=(q[q.row_id%5==0],q[q.row_id%5!=0])
        assert not set(prepared[target][0].row_id)&set(prepared[target][1].row_id)
    for (model,seed),rows in e.groupby(['model','seed']):
        ck=joblib.load(OUT/f'external_source_{seed}_{model}.joblib');p=ck['preprocessor'];features=ck['columns'];fitted=ck['model']
        def score(q):
            xx=p.transform(q[features].replace([np.inf,-np.inf],np.nan)).astype(np.float32)
            return fitted.predict_proba(xx)[:,1] if model=='RandomForest' else -fitted.score_samples(xx)
        source_t=cutoff(score(parts['calibration'][parts['calibration'].Label==0]))
        for target,(cal,test) in prepared.items():
            pred=score(test);target_t=cutoff(score(cal[cal.Label==0]))
            q=es[(es.target==target)&(es.model==model)&(es.seed==seed)].sort_values('row_id')
            assert np.array_equal(q.row_id,test.row_id) and np.allclose(q.score,pred,rtol=1e-6,atol=1e-6)
            external_replays+=1
            for _,r in rows[rows.target==target].iterrows():
                t=source_t if r.calibration=='source_threshold' else target_t
                assert np.isclose(t,r.threshold,rtol=1e-12,atol=1e-12)
                check(q,t,r);verified+=1
    result=dict(all_passed=True,original_checkpoints_replayed_all_partitions=120,original_checkpoint_partition_replays=480,revision_score_metric_rows_recomputed=verified,baseline_partition_score_replays=replayed,external_model_target_replays=external_replays,graph_context_interventions_replayed=len(context),feature_ablation_models_refit=ablation_refits,limitations=['Split sensitivity checks recompute saved score arithmetic; RF fits are not replayed','Independent arithmetic and replay are performed by software, not an independent laboratory'])
    (OUT/'independent_verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
