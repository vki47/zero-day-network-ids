"""Frozen, refit, recalibrated, and reverse tests. No test row fits an alarm threshold."""
from extend_core import *
import sys,gc
NEW.mkdir(parents=True,exist_ok=True)
def parts(d):
    return [d[d.role==r].reset_index(drop=True) for r in ROLES]
def original_reduced():
    d=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz')
    d[COLS]=d[COLS].replace([np.inf,-np.inf],np.nan)
    a,b,c=[d[(d.partition==r)&(d.Attack!='Exploits')].reset_index(drop=True) for r in ROLES[:3]]
    bundle,epochs=fit(a,b,RED,MODELS,SEEDS)
    scores=score(bundle,c)
    cuts={k:threshold(p[c.Label==0],.01) for k,p in scores.items()}
    old=read(ROOT/'results/combined/ttl.csv').query("partition=='test' and held_out=='Exploits'")
    for (m,s),t in cuts.items(): assert np.isclose(t,old.query('model==@m and seed==@s').threshold.item(),rtol=1e-8,atol=1e-9)
    print('Reduced refits matched all nine source thresholds',flush=True)
    return bundle,cuts
def bound(q,budget):
    sizes=q.groupby('minute').size()
    chosen=[]
    # Spread the candidate set over time before admitting additional whole minutes.
    for n in range(1,len(sizes)+1):
        candidate=sizes.iloc[((np.arange(n)+.5)*len(sizes)/n).astype(int)]
        if candidate.sum()<=budget and len(candidate)>len(chosen):chosen=list(candidate.index)
    if not chosen:chosen=[sizes.idxmin()]
    for w,size in sizes.sort_values().items():
        if w not in chosen and sizes.loc[chosen].sum()+size<=budget:chosen.append(w)
    sub=q[q.minute.isin(chosen)]
    if sub.Label.nunique()<q.Label.nunique():
        rest=q[~q.Label.isin(sub.Label)]
        chosen.append(sizes.loc[rest.minute.unique()].idxmin())
    return q[q.minute.isin(chosen)].reset_index(drop=True)
def evaluate(code,method,bundle,cuts,cal,test,results,minutes,save_scores=False):
    pc=score(bundle,cal)
    if method=='fixed':
        archived=read(CACHE/f'{code}1_frozen.csv.gz')
        assert np.array_equal(archived.row_id,test.row_id) and np.array_equal(archived.Label,test.Label)
        scores={(m,s):archived[f'{m}_{s}'].values for m,s in cuts}
    else:scores=score(bundle,test)
    sub=test[['row_id','minute','Label']].copy()
    n=int((cal.Label==0).sum())
    for (m,s),p in scores.items():
        tc=threshold(pc[m,s][cal.Label==0],.01)
        auc=roc_auc_score(test.Label,p) if test.Label.nunique()==2 else np.nan
        name=f'{m}_{s}'
        sub[name]=p
        thresholds={'local':tc} if method in ('target_fit','expanded') else {'source':cuts[m,s],'recal':tc}
        for policy,t in thresholds.items():
            labels=dict(dataset=code,method=method,model=m,seed=s,policy=policy)
            if not np.isfinite(t):
                print('Non-estimable rank threshold',labels,n,flush=True);continue
            r=stats(test,p,t)
            results.append(dict(**labels,cal_benign=n,auc=auc,**r))
            minutes.append(minute_counts(test,p,t).assign(**labels))
    if save_scores:sub.to_csv(CACHE/f'{code}_{method}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
def cross():
    reduced,cut=original_reduced()
    full,original=frozen()
    other={f:frozen(f,['EGraphSAGE']) for f in FAMILIES[1:]}
    for code in TARGETS:
        d,_=data(code,1)
        cal,test=parts(d)[2:]
        del d
        rows=[];minutes=[]
        evaluate(code,'fixed',full,original,cal,test,rows,minutes)
        evaluate(code,'reduced',reduced,cut,cal,test,rows,minutes,True)
        for f,(bundle,cuts) in other.items():
            evaluate(code,f,bundle,cuts,cal,test,rows,minutes,True)
        save(rows,NEW/f'{code}_external.csv')
        pd.concat(minutes).to_csv(NEW/f'{code}_external_minutes.csv',index=False)
        print('Transferred',code,len(rows),flush=True)
        del test,cal,minutes;gc.collect()
def local(code):
    d,_=data(code,1)
    train,dev,cal,test=parts(d)
    del d
    train=bound(train,45000);dev=bound(dev,15000)
    assert train.Label.nunique()==2 and len(cal)
    print(code,len(train),train.Label.sum(),len(dev),dev.Label.sum(),len(cal),cal.Label.sum(),flush=True)
    bundle,epochs=fit(train,dev,COLS,MODELS,SEEDS)
    support=[]
    for (m,s),epoch in epochs.items():
        support.append(dict(dataset=code,model=m,seed=s,epoch=epoch,train_n=len(train),train_attacks=int(train.Label.sum()),dev_n=len(dev),dev_attacks=int(dev.Label.sum()),cal_benign=int((cal.Label==0).sum()),dim=len(bundle[1]),encoded=bundle[0].transform(train[bundle[1]].iloc[:1]).shape[1]))
    save(support,NEW/f'{code}_training.csv')
    rows=[];minutes=[]
    evaluate(code,'target_fit',bundle,{},cal,test,rows,minutes,True)
    if code=='ton':
        cuts={k:threshold(p[cal.Label==0],.01) for k,p in score(bundle,cal).items()}
        d,_=data('unsw',1)
        # Remove exact matches to all ToN fitting/selection/calibration inputs.
        used=hashes(pd.concat([train,dev,cal]),COLS)
        d=d[~hashes(d,COLS).isin(used)]
        ac,at=parts(d)[2:]
        evaluate('unsw','reverse',bundle,cuts,ac,at,rows,minutes,True)
    save(rows,NEW/f'{code}_local.csv')
    if minutes:pd.concat(minutes).to_csv(NEW/f'{code}_local_minutes.csv',index=False)
    print('Local',code,len(rows),flush=True)
if __name__=='__main__':
    for name in sys.argv[1:] or ['cross',*TARGETS]:
        cross() if name=='cross' else local(name)
