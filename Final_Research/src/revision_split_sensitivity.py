"""Three independent window selections, chronological and grouped-random splits.

Exploratory RF sensitivity analysis, not a re-run of all neural architectures.
No labels select windows, partitions, features, hyperparameters or thresholds.
"""
from pathlib import Path
from runtime_setup import configure_runtime
configure_runtime()
import numpy as np
import pandas as pd
import json,hashlib
from sklearn.ensemble import RandomForestClassifier
from run_benchmark import transformer,threshold,measure
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/revision_20261208'
SEEDS=[20261208,20261209,20261210]

def main():
    out={s:[] for s in SEEDS};counts={};offset=0
    from runtime_setup import ensure_raw_csv
    path=ensure_raw_csv()
    for q in pd.read_csv(path,chunksize=150000):
        for k,v in q.Attack.value_counts().items():counts[k]=counts.get(k,0)+int(v)
        q['row_id']=np.arange(offset,offset+len(q));offset+=len(q)
        q['window']=q.FLOW_START_MILLISECONDS//60000
        w=q.window.to_numpy(dtype=np.uint64)
        for seed in SEEDS:
            with np.errstate(over='ignore'):
                z=w+np.uint64(seed)+np.uint64(0x9e3779b97f4a7c15)
                z=(z^(z>>30))*np.uint64(0xbf58476d1ce4e5b9)
                z=(z^(z>>27))*np.uint64(0x94d049bb133111eb);z=z^(z>>31)
            out[seed].append(q[(z%100)<5].copy())
    features=json.loads((ROOT/'data/leakage_audit.json').read_text())['features']
    rows=[];audits=[];scores=[]
    for seed in SEEDS:
        q=pd.concat(out[seed],ignore_index=True).sort_values(['FLOW_START_MILLISECONDS','row_id'])
        cols=[c for c in q if c not in ['row_id','window','Label','Attack']]
        q=q.drop_duplicates(cols);q=q[q.FLOW_END_MILLISECONDS<(q.window+1)*60000].copy()
        for design in ['chronological','grouped_random']:
            a=q.copy();ws=np.sort(a.window.unique())
            if design=='grouped_random':ws=np.random.default_rng(seed).permutation(ws)
            n=len(ws);i=int(n*.55);j=i+int(n*.15);k=j+int(n*.15)
            mapping={int(w):s for windows,s in [(ws[:i],'train'),(ws[i:j],'development'),(ws[j:k],'calibration'),(ws[k:],'test')] for w in windows}
            a['partition']=a.window.map(mapping)
            a['hash']=pd.util.hash_pandas_object(a[features],index=False)
            priority=a.partition.map({'train':0,'development':1,'calibration':2,'test':3})
            owner=a.assign(priority=priority).groupby('hash').priority.min()
            a=a[priority==a.hash.map(owner)].copy();a[features]=a[features].replace([np.inf,-np.inf],np.nan)
            parts={s:a[a.partition==s].reset_index(drop=True) for s in mapping.values()}
            p,v=transformer(parts['train'][parts['train'].Label==0],features)
            xs={s:p.transform(t[v]).astype(np.float32) for s,t in parts.items()}
            windows={s:set(t.window) for s,t in parts.items()};hashes={s:set(t.hash) for s,t in parts.items()}
            assert all(not windows[s]&windows[t] and not hashes[s]&hashes[t] for s in parts for t in parts if s!=t)
            # Strict host-disjoint feasibility on this window split; never infer attacker identity from a label.
            train_hosts=set(parts['train'].IPV4_SRC_ADDR)|set(parts['train'].IPV4_DST_ADDR)
            test=parts['test'];fresh=~test.IPV4_SRC_ADDR.isin(train_hosts)&~test.IPV4_DST_ADDR.isin(train_hosts)
            audits.append(dict(selection_seed=seed,design=design,rows=len(a),test_rows=len(test),test_attacks=int(test.Label.sum()),windows={s:len(v) for s,v in windows.items()},strict_new_host_test_rows=int(fresh.sum()),strict_new_host_test_attacks=int(test.loc[fresh,'Label'].sum()),window_and_feature_hash_intersections=0))
            for family in ['Exploits','Fuzzers','Generic','Reconnaissance']:
                if not (test.Attack==family).any():continue
                keep=parts['train'].Attack!=family
                model=RandomForestClassifier(n_estimators=100,min_samples_leaf=10,class_weight='balanced',random_state=7,n_jobs=1).fit(xs['train'][keep],parts['train'].loc[keep,'Label'])
                t=threshold(model.predict_proba(xs['calibration'][parts['calibration'].Label==0])[:,1],.01)
                pred=model.predict_proba(xs['test'])[:,1]
                rows.append(dict(selection_seed=seed,design=design,model='RandomForest',held_out=family,**measure(test,pred,t,family)))
                z=test[['row_id','window','Label','Attack']].copy();z['score']=pred;z['threshold']=t;z['selection_seed']=seed;z['design']=design;z['held_out']=family;scores.append(z)
            print('split sensitivity',seed,design,len(a),flush=True)
            pd.DataFrame(rows).to_csv(OUT/'split_sensitivity.csv',index=False)
    pd.concat(scores).to_csv(OUT/'split_sensitivity_scores.csv.gz',index=False)
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(8*1024*1024),b''):h.update(block)
    original=json.loads((ROOT/'data/manifest.json').read_text())
    assert counts==original['class_counts'] and offset==original['actual_rows'] and h.hexdigest()==original['csv_sha256']
    (OUT/'split_audit.json').write_text(json.dumps(dict(raw_rows_verified=offset,raw_sha256_verified=h.hexdigest(),class_counts_verified=counts,splits=audits,limitations='RF-only sensitivity; selections may overlap; not independent datasets or campaign splits'),indent=2))

if __name__=='__main__':main()
