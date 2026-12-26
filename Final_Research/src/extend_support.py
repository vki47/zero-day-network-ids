"""Post hoc sensitivity to the four benign BoT training rows. Also compare archive metadata."""
from combined_fetch import ROOT
import sys
if sys.argv[1:2]!=['replay']:
    from extend_transfer import parts, evaluate, data, fit, save, MODELS, SEEDS, COLS, NEW, TARGETS, frozen, score, signed_log
import zipfile, hashlib, pandas as pd, numpy as np

def expanded_bot():
    d,_=data('bot',1)
    train,dev,cal,test=parts(d)
    train=pd.concat([train,dev],ignore_index=True)
    assert train.Label.eq(0).sum()==106 and train.minute.max()<cal.minute.min()
    bundle,epochs=fit(train,dev.iloc[:0],COLS,MODELS,SEEDS)
    assert all(epoch==30 or m=='IsolationForest' for (m,s),epoch in epochs.items())
    rows=[];minutes=[]
    evaluate('bot','expanded',bundle,{},cal,test,rows,minutes,True)
    save(rows,NEW/'bot_expanded.csv')
    pd.concat(minutes).to_csv(NEW/'bot_expanded_minutes.csv',index=False)

def units_and_scores():
    meta=[];quantiles=[]
    bundle,cuts=frozen()
    for c,name in [('unsw','NF-UNSW-NB15-v3'),*TARGETS.items()]:
        archive=ROOT/'data'/('raw' if c=='unsw' else 'external/'+name)/(name+'.zip')
        with zipfile.ZipFile(archive) as z:
            info,=[p for p in z.namelist() if p.endswith('/NetFlow_v3_Features.csv')]
            digest=hashlib.sha256(z.read(info)).hexdigest()
        if c=='unsw':
            a=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz')
            a=a[a.partition=='calibration'].copy()
            a[COLS]=a[COLS].replace([np.inf,-np.inf],np.nan)
        else:
            a=parts(data(c,1)[0])[-1]
        q=a[a.Label==0]
        length=q.FLOW_END_MILLISECONDS-q.FLOW_START_MILLISECONDS
        diff=q.FLOW_DURATION_MILLISECONDS-length
        meta.append(dict(dataset=c,schema_sha256=digest,n=len(q),duration_median=q.FLOW_DURATION_MILLISECONDS.median(),
                         timestamp_difference_median=length.median(),exact=(diff==0).mean(),within_one=(diff.abs()<=1).mean(),
                         negative=(length<0).mean(),zero_ttl_pair=((q.MIN_TTL==0)&(q.MAX_TTL==0)).mean(),
                         reversed_ttl=(q.MIN_TTL>q.MAX_TTL).mean()))
        for (m,s),p in score(bundle,a.reset_index(drop=True)).items():
            x=p[a.Label.eq(0).values]
            quantiles.append(dict(dataset=c,model=m,seed=s,source_cut=cuts[m,s],n=len(x),q01=np.quantile(x,.01),
                                  median=np.median(x),q99=np.quantile(x,.99),above=(x>cuts[m,s]).mean()))
    assert len(set(r['schema_sha256'] for r in meta))==1
    save(meta,NEW/'unit_checks.csv')
    save(quantiles,NEW/'score_quantiles.csv')
def replay(archive):
    """Re-extract UNSW and refit all three models in a temporary project."""
    from pathlib import Path
    import tempfile,subprocess,sys,shutil,json
    if not __debug__:raise RuntimeError('Keep assertions enabled')
    with tempfile.TemporaryDirectory(prefix='netflow-refit-') as name:
        d=Path(name)
        for folder in ['data/raw','results/combined','src','configs']:(d/folder).mkdir(parents=True)
        for pattern in ['src/*.py','data/manifest.json','data/full_window_counts.csv','data/partition_windows.csv','configs/benchmark.json']:
            for f in ROOT.glob(pattern):shutil.copyfile(f,d/f.relative_to(ROOT))
        shutil.copyfile(archive,d/'data/raw/NF-UNSW-NB15-v3.zip')
        subprocess.run([sys.executable,'-B','src/extend_sample.py','unsw'],cwd=d,check=True)
        cols=pd.read_csv(d/'data/external/extension/unsw.csv',nrows=0).columns
        remove={'row_id','Label','Attack','IPV4_SRC_ADDR','IPV4_DST_ADDR','L4_SRC_PORT','DNS_QUERY_ID','FLOW_START_MILLISECONDS','FLOW_END_MILLISECONDS'}
        features=[c for c in cols if c not in remove]
        assert len(features)==47
        (d/'data/model_features.json').write_text(json.dumps({'raw_columns':features}))
        subprocess.run([sys.executable,'-B','src/extend_source.py','1','-1'],cwd=d,check=True)
        for f in ['unsw_bins','unsw1_support','unsw1_scores']:
            a,b=[p/f'results/time/{f}.csv' for p in [d,ROOT]]
            print(f,'byte-identical',a.read_bytes()==b.read_bytes(),flush=True)
            pd.testing.assert_frame_equal(pd.read_csv(a),pd.read_csv(b),rtol=1e-6,atol=1e-8)

if __name__=='__main__':
    import sys
    if sys.argv[1:2]==['replay']:
        replay(sys.argv[2])
    else:
        expanded_bot()
        units_and_scores()
