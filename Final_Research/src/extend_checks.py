"""Recheck per-flow decisions locally. Derive compact transfer evidence from minute counts and rank sums."""
from pathlib import Path
import numpy as np, pandas as pd
from extend_time import TARGETS,MODELS,ROOT
NEW=ROOT/'results/transfer'
CACHE=ROOT/'data/external/extension'
def read(path): return pd.read_csv(path,float_precision='round_trip')
def collect(suffix):
    return pd.concat([read(NEW/f'{c}_{n}{suffix}.csv') for c in TARGETS for n in ['external','local']]+[read(NEW/f'bot_expanded{suffix}.csv')],ignore_index=True)
KEY=['dataset','method','model','seed']
def evidence(rows,minutes):
    ranks=[]
    for (c,method),g in rows.groupby(['dataset','method']):
        path=CACHE/(f'{c}1_frozen.csv.gz' if method=='fixed' else f'{c}_{method}.csv.gz')
        q=read(path)
        assert q.row_id.is_unique and set(q.Label)=={0,1}
        if c!='unsw':
            ref=read(CACHE/f'{c}1_frozen.csv.gz')
            for f in ['row_id','minute','Label']:assert np.array_equal(q[f],ref[f])
        y=q.Label.eq(1);pos=int(y.sum());neg=int((~y).sum())
        for (m,s),a in g.groupby(['model','seed']):
            p=q[f'{m}_{s}']
            r2=p.rank(method='average')*2
            assert p.notna().all()
            # Diagnostic empirical ROC envelope, no test labels used to fit operating points.
            # At most floor(1% * n_benign) mistakes under a strict > rule with unsplit ties.
            max_fp=neg//100
            line=np.sort(p[~y].values)[-1-max_fp]
            flag=p>line
            ranks.append(dict(dataset=c,method=method,model=m,seed=s,attack_rank2=int(r2[y].sum()),benign_rank2=int(r2[~y].sum()),
                              budget_tp=int(sum(y&flag)),budget_fp=int(sum(~y&flag)),attack_min=p[y].min(),attack_max=p[y].max(),benign_min=p[~y].min(),benign_max=p[~y].max()))
            for record in a.itertuples():
                flagged=p>record.threshold
                actual=pd.DataFrame(dict(minute=q.minute,tp=flagged&y,fp=flagged&~y,attacks=y,benign=~y)).groupby('minute').sum()
                frozen=minutes.loc[(c,method,m,s,record.policy)].sort_index()
                assert np.array_equal(frozen.index,actual.index)
                np.testing.assert_array_equal(frozen[actual.columns].values,actual.values)
    pd.DataFrame(ranks).to_csv(NEW/'rank_evidence.csv',index=False)
def check_transfer(check=True):
    rows=collect('')
    w=collect('_minutes').set_index(KEY+['policy','minute']).sort_index()
    assert w.index.is_unique and not rows.duplicated(KEY+['policy']).any()
    assert len(rows)==216 and w.reset_index().groupby(KEY+['policy']).ngroups==len(rows)
    if not check:evidence(rows,w)
    ranks=read(NEW/'rank_evidence.csv').set_index(KEY)
    assert len(ranks)==126 and ranks.index.is_unique
    records=[]
    for row in rows.itertuples():
        k=tuple(getattr(row,f) for f in KEY)
        t=w.loc[k+(row.policy,)]
        for col in ['attacks','benign','tp','fp']: assert int(t[col].sum())==getattr(row,col)
        a,b=row.attacks,row.benign
        assert (t.tp<=t.attacks).all() and (t.fp<=t.benign).all() and t[['tp','fp']].min().min()>=0
        np.testing.assert_allclose([row.recall,row.fpr,row.precision],[row.tp/a,row.fp/b,row.tp/(row.tp+row.fp) if row.tp+row.fp else np.nan],rtol=1e-11,atol=1e-12,equal_nan=True)
        r=ranks.loc[k]
        assert r.attack_rank2+r.benign_rank2==(a+b)*(a+b+1)
        assert 0<=r.budget_fp<=b//100 and 0<=r.budget_tp<=a
        assert np.isclose(row.auc,(r.attack_rank2-a*(a+1))/(2*a*b))
        if row.dataset!='unsw':
            prior=read(ROOT/f'results/time/{row.dataset}_minutes.csv')
            p=prior[(prior.model==row.model)&(prior.seed==row.seed)&(prior.width==1)].set_index('minute').sort_index()
            assert np.array_equal(t.index,p.index)
            cols=['attacks','benign']
            if row.method=='fixed' and row.policy=='source':
                cols+=['tp','fp']
                assert (p.cutoff==row.threshold).all()
            np.testing.assert_array_equal(t[cols],p[cols])
        records.append(dict(dataset=row.dataset,method=row.method,policy=row.policy,model=row.model,seed=row.seed,recall=row.recall,fpr=row.fpr,precision=row.precision,auc=row.auc,
                            recall_at_one=r.budget_tp/a,minute_recall=(t.tp/t.attacks).mean(),minute_fpr=(t.fp/t.benign).mean(),minutes=len(t),fp_per_60_observed_minutes=60*row.fp/len(t)))
    output=pd.DataFrame(records)
    summary=output.groupby(['dataset','method','policy','model']).agg(recall=('recall','mean'),recall_min=('recall','min'),recall_max=('recall','max'),fpr=('fpr','mean'),fpr_min=('fpr','min'),fpr_max=('fpr','max'),precision=('precision','mean'),precision_defined=('precision','count'),auc=('auc','mean'),recall_at_one=('recall_at_one','mean'),minute_recall=('minute_recall','mean'),minute_fpr=('minute_fpr','mean'),fp_per_60_observed_minutes=('fp_per_60_observed_minutes','mean')).reset_index()
    assert len(summary)==72
    if check:pd.testing.assert_frame_equal(summary,read(NEW/'summary.csv'),rtol=1e-10,atol=1e-12)
    else:summary.to_csv(NEW/'summary.csv',index=False)
    residual=read(NEW/'residuals.csv')
    assert len(residual)==564
    np.testing.assert_allclose(residual.groupby(['dataset','seed'])[['mean_fraction','share_of_total']].sum().values,1,atol=1e-5)
    print('PASS: 216 decisions, 126 score rankings, 72 means and 564 residual summaries')
if __name__=='__main__':
    import sys
    if not __debug__:raise RuntimeError('Enable assertions')
    check_transfer('--check' in sys.argv)
