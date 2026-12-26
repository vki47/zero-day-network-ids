"""Chronological held-family fits and training-source exclusion."""
from extend_core import *
import sys
def main(width,host):
    tag=f'unsw{width}' if host<0 else f'host{host}'
    d,counts=data('unsw',width)
    if host<0:save(counts,OUT/f'{tag}_support.csv')
    if host>=0:
        ip=d.IPV4_SRC_ADDR
        bucket=ip.map({s:int.from_bytes(hashlib.sha256(s.encode()).digest()[:8],'big')%3 for s in ip.unique()})
        d=d[(bucket==host)==(d.role=='test')].copy()
        assert not set(d.loc[d.role=='test','IPV4_SRC_ADDR'])&set(d.loc[d.role!='test','IPV4_SRC_ADDR'])
    test=d[d.role=='test'].reset_index(drop=True)
    thirds=np.array_split(np.sort(read(OUT/'unsw_bins.csv').query("role=='test'").bin.unique()),3)
    rows=[];predictions=[]
    for family in [None]+FAMILIES:
        parts=[d[(d.role==r)&(d.Attack!=family)].reset_index(drop=True) for r in ROLES[:3]]
        train,dev,cal=parts
        models=MODELS[1:] if family is None else MODELS[:1]
        if len(train)==0 or (train.Label==0).sum()==0:raise ValueError('No benign training records')
        bundle,epochs=fit(train,dev,COLS,models,SEEDS if host<0 else [7])
        pred=score(bundle,test);cal_scores=score(bundle,cal)
        for (m,s),p in pred.items():
            t=threshold(cal_scores[m,s][cal.Label==0],.01)
            assert np.isfinite(t)
            for f in ([family] if family else FAMILIES):
                key=dict(width=width,host=host,family=f,model=m,seed=s)
                for label,mask in [('all',np.ones(len(test),bool))]+[(str(i+1),test.bin.isin(b).values) for i,b in enumerate(thirds)]:
                    keep=mask&((test.Attack==f)|(test.Label==0)).values
                    q=test[keep]
                    rows.append(dict(**key,period=label,train=len(train),train_attacks=int(train.Label.sum()),dev=len(dev),dev_attacks=int(dev.Label.sum()),cal_benign=int((cal.Label==0).sum()),epoch=epochs[m,s],attack_minutes=q.loc[q.Label==1,'minute'].nunique(),source_hosts=q.loc[q.Label==1,'IPV4_SRC_ADDR'].nunique(),**stats(q,p[keep],t)))
            predictions.append(test[['row_id','minute','Label','Attack']].assign(model=m,seed=s,family=family or 'all',alarm=p>t))
        print(tag,family,len(bundle[2]),len(test),flush=True)
    save(rows,OUT/f'{tag}_scores.csv')
    pd.concat(predictions).to_csv(CACHE/f'{tag}_decisions.csv.gz',index=False)
if __name__=='__main__':main(int(sys.argv[1]),int(sys.argv[2]))
