"""Build non-identifying aggregate evidence from the local V3 score archives."""
import numpy as np
import pandas as pd
from combined_fetch import ROOT, RECORDS
from combined_sample import block
from combined_verify import base, OUT, MODELS, FAMILIES, SEEDS, read

def source():
    rows=[]
    for view,table in [('Full',base),('Reduced',read(OUT/'ttl.csv'))]:
        for family in FAMILIES:
            reduced=read(OUT/f'{family}_ttl.csv.gz')
            for model in MODELS:
                for seed in SEEDS:
                    if view=='Full':
                        q=read(ROOT/f'results/scores/{family}_{seed}_{model}.csv.gz')
                    else:
                        q=reduced.assign(score=reduced[f'{model}_{seed}'])
                    s=q.query("partition=='calibration' and Label==0").score
                    cut=np.sort(s)[int(np.ceil(.99*(len(s)+1)))-1]
                    for part in ('test','later'):
                        r=table.query("model==@model and seed==@seed and held_out==@family and partition==@part").iloc[0]
                        t=q.loc[q.partition==part]
                        assert cut==r.threshold and t.row_id.is_unique
                        y=t.Label.eq(1)
                        alarm=t.score>cut
                        unseen=t.Attack.eq(family)
                        tp=int((unseen&alarm).sum())
                        assert (sum(y&alarm),sum(~y&alarm),sum(y&~alarm),sum(~y&~alarm))==(r.tp,r.fp,r.fn,r.tn)
                        assert unseen.sum()==r.unseen_n and np.isclose(tp/r.unseen_n,r.unseen_recall)
                        rows.append(dict(features=view,held_out=family,seed=seed,model=model,partition=part,unseen_tp=tp,unseen_n=int(unseen.sum()),benign=int((~y).sum()),fp=int((~y&alarm).sum()),cutoff=cut))
    pd.DataFrame(rows).to_csv(OUT/'source_counts.csv',index=False)

def external():
    ranks=[]
    exclusions=[]
    for dataset in RECORDS:
        detail=[]
        recorded=read(OUT/f'{dataset}_minutes.csv').set_index(['block','model','seed','window']).sort_index()
        for i in range(3):
            q=read(OUT/f'{dataset}_{i}.csv.gz')
            raw=pd.read_csv(ROOT/f'data/external/{dataset}/block{i}.csv',usecols=['row_id','FLOW_START_MILLISECONDS','FLOW_END_MILLISECONDS','Label']).set_index('row_id')
            minute=raw.FLOW_START_MILLISECONDS//60000
            cross=raw.FLOW_END_MILLISECONDS>=(minute+1)*60000
            assert raw.index.is_unique and q.row_id.is_unique and all(block(int(m))==i for m in minute.unique())
            assert not cross.loc[q.row_id].any()
            assert np.array_equal(minute.loc[q.row_id],q.window) and np.array_equal(raw.Label.loc[q.row_id],q.Label)
            for label in (0,1):
                ids=raw.Label==label
                exclusions.append(dict(dataset=dataset,block=i,label=label,selected=int(ids.sum()),crossing=int((ids&cross).sum()),retained=int((q.Label==label).sum())))
            for model in MODELS:
                for seed in SEEDS:
                    cut=base.query("held_out=='Exploits' and seed==@seed and model==@model and partition=='test'").threshold.item()
                    p=q[f'{model}_{seed}']>cut
                    tab=pd.crosstab(q.window,2*q.Label+p.astype(int)).reindex(columns=[3,1,2,0],fill_value=0)
                    check=recorded.loc[(i,model,seed)]
                    assert np.array_equal(check.index,tab.index) and np.array_equal(check[['tp','fp','fn','tn']],tab)
                    assert check.threshold.eq(cut).all()
            detail.append(q)
        pool=pd.concat(detail,ignore_index=True)
        assert pool.row_id.is_unique
        y=pool.Label.eq(1)
        for model in MODELS:
            for seed in SEEDS:
                mid=pool[f'{model}_{seed}'].rank(method='average')*2
                pairs=pd.DataFrame({'positive_rank2':mid.where(y,0),'negative_rank2':mid.where(~y,0)}).groupby(pool.window).sum().astype('int64')
                ranks.append(pairs.reset_index().assign(dataset=dataset,seed=seed,model=model))
        print(dataset,len(pool),'rows matched',flush=True)
    pd.concat(ranks).to_csv(OUT/'rank_sums.csv',index=False)
    pd.DataFrame(exclusions).to_csv(OUT/'selection_by_class.csv',index=False)
if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable Python assertions')
    source()
    external()
