"""Recompute counts and uncertainty. --tables uses only compact aggregate outputs."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from combined_fetch import RECORDS,ROOT
OUT=ROOT/'results/combined'
SEEDS=[7,19,43]
MODELS=['EGraphSAGE','Autoencoder','IsolationForest']
FAMILIES=['Exploits','Fuzzers','Generic','Reconnaissance']
def read(p): return pd.read_csv(p,float_precision='round_trip')
base=read(ROOT/'results/metrics.csv').query("held_out in @FAMILIES and model in @MODELS and operating_point=='FPR0.01'")
def ttl_check(full):
    ttl=read(OUT/'ttl.csv')
    keys=['held_out','seed','model','partition']
    assert len(ttl)==72 and not ttl.duplicated(keys).any()
    old=read(ROOT/'results/followup/without_packet_ttl.csv')
    joined=old.merge(ttl,on=keys)
    assert len(joined)==16
    for k in ['tp','fp','tn','fn','unseen_recall','threshold']:
        np.testing.assert_allclose(joined[k+'_x'],joined[k+'_y'],rtol=1e-8,atol=1e-10)
    if full:
        for family,group in ttl.groupby('held_out'):
            s=read(OUT/f'{family}_ttl.csv.gz')
            assert s.row_id.is_unique
            cal=s.query("partition=='calibration' and Label==0")
            for r in group.itertuples():
                col=f'{r.model}_{r.seed}'
                cut=sorted(cal[col])[int(np.ceil(.99*(len(cal)+1)))-1]
                assert cut==r.threshold
                q=s[s.partition==r.partition]
                flag=q[col]>cut
                a=q.Label==1
                assert (sum(flag&a),sum(flag&~a),sum(~flag&a),sum(~flag&~a))==(r.tp,r.fp,r.fn,r.tn)
                assert np.isclose(flag[q.Attack==family].mean(),r.unseen_recall)
                assert np.isclose(flag[~a].mean(),r.fpr)
    both=pd.concat([base.assign(features='Full'),ttl.assign(features='Reduced')])
    assert len(both)==144 and not both.duplicated(keys+['features']).any()
    avg=both.groupby(['model','features','partition'])[['unseen_recall','fpr']].mean()
    print(avg)
    avg.to_csv(OUT/'ttl_means.csv')
def windows(dataset):
    rows=[]
    cuts=base.query("held_out=='Exploits' and partition=='test'").set_index(['model','seed']).threshold
    support=read(OUT/f'{dataset}_support.csv').set_index('block')
    for block in range(3):
        q=read(OUT/f'{dataset}_{block}.csv.gz')
        s=support.loc[block]
        assert q.row_id.is_unique and len(q)==s.retained==s.selected-s.crossing-s.duplicates-s.overlap
        assert q.Label.sum()==s.attacks and q.window.nunique()==s.minutes
        assert set(q.Label.unique())<={0,1}
        a=q.Label==1
        for m in MODELS:
            for seed in SEEDS:
                cut=cuts[m,seed]
                score=q[f'{m}_{seed}']
                assert np.isfinite(score).all()
                flag=score>cut
                counts=pd.DataFrame(dict(tp=flag&a,fp=flag&~a,fn=~flag&a,tn=~flag&~a)).groupby(q.window).sum()
                assert counts.tp.sum()==sum(score[a]>cut) and counts.fp.sum()==sum(score[~a]>cut)
                rows.append(counts.reset_index().assign(block=block,model=m,seed=seed,threshold=cut))
                if dataset=='NF-BoT-IoT-v3' and block==0 and seed==7 and m!='IsolationForest':
                    previous=read(ROOT/'results/followup/v3_external.csv').set_index('model').loc[m]
                    assert np.array_equal(counts.sum().values,previous[['tp','fp','fn','tn']].values)
                    prior_path=ROOT/'results/followup/v3_scores.csv.gz'
                    if prior_path.exists():
                        prior=read(prior_path).query('model==@m')
                        assert np.array_equal(q.row_id,prior.row_id) and np.array_equal(q.Label,prior.Label)
                    else:
                        print('Historical score archive absent. Compared prior counts only.')
    pd.concat(rows).to_csv(OUT/f'{dataset}_minutes.csv',index=False)
def summarize(dataset):
    w=read(OUT/f'{dataset}_minutes.csv')
    assert not w.duplicated(['window','model','seed']).any()
    assert w.groupby('window').size().eq(9).all()
    assert w.groupby('window').block.nunique().eq(1).all()
    assert (w.tp+w.fn).groupby(w.window).nunique().eq(1).all()
    assert (w.fp+w.tn).groupby(w.window).nunique().eq(1).all()
    per=[];summary=[]
    for block in [0,1,2,'pooled']:
        for m in MODELS:
            q=w[w.model==m]
            if block!='pooled': q=q[q.block==block]
            by=q.groupby('seed')[['tp','fp','fn','tn']].sum()
            assert list(by.index)==SEEDS
            by['recall']=by.tp/(by.tp+by.fn)
            by['fpr']=by.fp/(by.tn+by.fp)
            per.append(by.reset_index().assign(dataset=dataset,model=m,block=block))
            c=q.groupby('window')[['tp','fp','fn','tn']].mean().to_numpy()
            z=np.random.default_rng(7).integers(len(c),size=(1000,len(c)))
            boot=c[z].sum(axis=1)
            row=dict(dataset=dataset,block=block,model=m,windows=len(c))
            for j,k,den in [(0,'recall','attacks'),(1,'fpr','benign')]:
                d=c[:,j]+c[:,j+2]
                row[den]=round(d.sum())
                row[den+'_minutes']=int((d>0).sum())
                b=boot[:,j]+boot[:,j+2]
                v=boot[b>0,j]/b[b>0]
                row[k]=by[k].mean()
                row[k+'_min']=by[k].min()
                row[k+'_max']=by[k].max()
                row[k+'_valid']=len(v)
                row[k+'_lo'],row[k+'_hi']=np.quantile(v,[.025,.975]) if len(v) else [np.nan,np.nan]
                if d.sum(): assert np.isclose(row[k],c[:,j].sum()/d.sum())
            summary.append(row)
    return pd.concat(per),pd.DataFrame(summary)
if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable Python assertions')
    protocol=hashlib.sha256((ROOT/'configs/combined_protocol.md').read_bytes()).hexdigest()
    assert protocol=='eee592a34bb09896381b71f2a5a7a904a124d1f04f8b5f0fc965a9eb8deb4319'
    full='--tables' not in sys.argv
    ttl_check(full)
    all_rows=[];all_means=[]
    for dataset in RECORDS:
        if full: windows(dataset)
        rows,means=summarize(dataset)
        all_rows.append(rows);all_means.append(means)
        print(means[['dataset','block','model','attacks','benign','recall','fpr']].to_string(index=False),flush=True)
    pd.concat(all_rows).to_csv(OUT/'external_by_seed.csv',index=False)
    pd.concat(all_means).to_csv(OUT/'external_means.csv',index=False)
    if full:
        (OUT/'checks.json').write_text(json.dumps(dict(protocol_sha256=protocol,ttl_rows=72,ttl_prior_matches=16,external_block_rows=81,external_prior_count_matches=2,pooled_seed_rows=27,passed=True),indent=2))
