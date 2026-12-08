"""Cross-capture tabular transfer on two official additional datasets.

Uses V1 common features, never presents these as V3 temporal/graph experiments.
Source fitting and calibration use the retained UNSW V3 training/calibration rows.
Targets use a label-independent 5% row sample, exact feature duplicates purged.
Target-benign recalibration is separately marked oracle, with disjoint target rows.
"""
from pathlib import Path
from runtime_setup import configure_runtime
configure_runtime()
import urllib.request,json,zipfile,hashlib,shutil,time
import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier,IsolationForest
from run_benchmark import transformer,threshold,signed_log
from sklearn.metrics import average_precision_score
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/revision_20261208'
DATASETS={'NF-ToN-IoT':'2ad93cd0-ef9c-11ed-827d-e762de186848','NF-CSE-CIC-IDS2018':'650f1fa0-ef9c-11ed-b5f6-b1a04f482c13'}

def metrics(q,s,t):
    y=q.Label.to_numpy().astype(bool);p=s>t
    tp=int((p&y).sum());fp=int((p&~y).sum());fn=int((~p&y).sum());tn=int((~p&~y).sum())
    return dict(n=len(q),attacks=int(y.sum()),benign=int((~y).sum()),tp=tp,fp=fp,fn=fn,tn=tn,recall=tp/max(1,tp+fn),fpr=fp/max(1,fp+tn),precision=tp/max(1,tp+fp),ap=float(average_precision_score(y,s)),threshold=t)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    OUT.mkdir(exist_ok=True);datasets={};provenance=[]
    for name,uid in DATASETS.items():
        folder=ROOT/'data/external'/name;folder.mkdir(parents=True,exist_ok=True)
        archive=folder/f'{name}.zip'
        if not archive.exists():
            meta=json.load(urllib.request.urlopen(f'https://api.rdm.uq.edu.au/datasets/{uid}/download',timeout=60))
            assert meta['accessType']=='OPEN'
            with urllib.request.urlopen(meta['url'],timeout=60) as response,archive.with_suffix('.partial').open('wb') as dest:shutil.copyfileobj(response,dest)
            archive.with_suffix('.partial').replace(archive)
        with zipfile.ZipFile(archive) as z:
            names=[n for n in z.namelist() if Path(n).name.lower()==f'{name}.csv'.lower()]
            if len(names)!=1:raise ValueError(z.namelist())
            member=names[0];chunks=[];offset=0;counts={}
            with z.open(member) as f:
                for q in pd.read_csv(f,chunksize=150000):
                    for k,v in q.Label.value_counts().items():counts[str(k)]=counts.get(str(k),0)+int(v)
                    q['row_id']=np.arange(offset,offset+len(q));offset+=len(q)
                    w=q.row_id.to_numpy(dtype=np.uint64)
                    with np.errstate(over='ignore'):
                        h=w+np.uint64(20261208)+np.uint64(0x9e3779b97f4a7c15)
                        h=(h^(h>>30))*np.uint64(0xbf58476d1ce4e5b9);h=(h^(h>>27))*np.uint64(0x94d049bb133111eb);h=h^(h>>31)
                    chunks.append(q[(h%100)<5].copy())
            datasets[name]=pd.concat(chunks,ignore_index=True)
            provenance.append(dict(dataset=name,version='NetFlow V1',official_record=f'https://rdm.uq.edu.au/files/{uid}',archive_sha256=digest(archive),archive_bytes=archive.stat().st_size,csv_member=member,full_rows=offset,binary_counts=counts,sampled_rows=len(datasets[name]),sample='SplitMix64(row_id + seed 20261208) modulo 100 < 5; no labels'))
            print('acquired external',name,offset,len(datasets[name]),flush=True)
    source=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz')
    # Take only features actually common to all three schemas, excluding endpoint IDs and ports identifying clients.
    common=[c for c in json.loads((ROOT/'data/model_features.json').read_text())['raw_columns'] if all(c in q for q in datasets.values())]
    assert common and not set(common)&{'Label','Attack','IPV4_SRC_ADDR','IPV4_DST_ADDR','L4_SRC_PORT'}
    source[common]=source[common].replace([np.inf,-np.inf],np.nan)
    train=source[source.partition=='train'].copy();cal=source[(source.partition=='calibration')&(source.Label==0)].copy()
    prep,cols=transformer(train[train.Label==0],common)
    x=prep.transform(train[cols]).astype(np.float32);xc=prep.transform(cal[cols]).astype(np.float32)
    source_hash=set(pd.util.hash_pandas_object(source[common],index=False))
    prepared={}
    for entry in provenance:
        name=entry['dataset'];q=datasets[name];q[common]=q[common].replace([np.inf,-np.inf],np.nan)
        q=q.drop_duplicates(common).copy();q['hash']=pd.util.hash_pandas_object(q[common],index=False)
        q=q[~q.hash.isin(source_hash)].copy()
        # Deterministic row-ID split is not a chronological split (V1 lacks timestamps).
        target_cal=q[q.row_id%5==0].copy();test=q[q.row_id%5!=0].copy()
        assert not set(target_cal.hash)&set(test.hash)
        entry.update(common_features=common,retained_target_calibration_rows=len(target_cal),retained_target_test_rows=len(test),target_test_attacks=int(test.Label.sum()),duplicates_and_source_overlaps_removed=entry['sampled_rows']-len(q),split='row_id modulo 5 == 0 for target oracle calibration; others for target test; after feature deduplication')
        prepared[name]=(target_cal,test,prep.transform(target_cal[cols]).astype(np.float32),prep.transform(test[cols]).astype(np.float32))
        q[['row_id','Label','Attack','hash']].to_csv(OUT/f'{name}_sample_manifest.csv.gz',index=False)
    rows=[];score_tables=[]
    for seed in [7,19,43]:
        for name in ['RandomForest','IsolationForest']:
            model=RandomForestClassifier(n_estimators=200,min_samples_leaf=10,class_weight='balanced',random_state=seed,n_jobs=1).fit(x,train.Label) if name=='RandomForest' else IsolationForest(n_estimators=200,max_samples=2048,random_state=seed,n_jobs=1).fit(x[train.Label==0])
            score=lambda xx:model.predict_proba(xx)[:,1] if name=='RandomForest' else -model.score_samples(xx)
            t=threshold(score(xc),.01)
            joblib.dump(dict(model=model,preprocessor=prep,columns=cols),OUT/f'external_source_{seed}_{name}.joblib')
            for target,(tc,test,xtc,xt) in prepared.items():
                pred=score(xt);cals=score(xtc);oracle_t=threshold(cals[tc.Label==0],.01)
                for mode,tt in [('source_threshold',t),('oracle_target_recalibration',oracle_t)]:
                    rows.append(dict(source='NF-UNSW-NB15-v3',target=target,features='common V1 subset',seed=seed,model=name,calibration=mode,**metrics(test,pred,tt)))
                q=test[['row_id','Label','Attack']].copy();q['score']=pred;q['seed']=seed;q['model']=name;q['target']=target;score_tables.append(q)
            print('external scored',seed,name,flush=True)
    pd.DataFrame(rows).to_csv(OUT/'external_metrics.csv',index=False)
    pd.concat(score_tables).to_csv(OUT/'external_scores.csv.gz',index=False)
    (OUT/'external_provenance.json').write_text(json.dumps(dict(datasets=provenance,common_features=common,limitations=['V1 target data have no temporal V3 features; RF and IF transfer only','Five percent row sample; not chronological or campaign-disjoint','Source attacks are supervised binary labels; no family equivalence is assumed across datasets','Oracle target calibration has verified benign labels unavailable in an unlabeled deployment']),indent=2))

if __name__=='__main__':main()
