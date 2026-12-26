"""Evaluate the two window rules on untouched target bins."""
from extend_core import *
import sys,gc
def main(code):
    bundle,cuts=frozen()
    supports=[]; flows=[]; counts=[]; ids=[]
    for width in [1,5]:
        d,n=data(code,width)
        print(code,width,n,flush=True)
        supports+=n
        q=d[d.role=='test'].reset_index(drop=True)
        del d
        pred=score(bundle,q)
        detail=q[['row_id','minute','Label']].copy()
        for key,p in pred.items():
            m,s=key
            detail[f'{m}_{s}']=p
            a=minute_counts(q,p,cuts[key]).assign(dataset=code,width=width,model=m,seed=s,cutoff=cuts[key])
            counts.append(a)
        detail.to_csv(CACHE/f'{code}{width}_frozen.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
        ids.append(set(q.row_id))
        del q,detail,pred;gc.collect()
    common=ids[0]&ids[1]
    for width in (1,5):
        q=read(CACHE/f'{code}{width}_frozen.csv.gz')
        for subset,sel in [('all',np.ones(len(q),bool)),('paired',q.row_id.isin(common)),('exclusive',~q.row_id.isin(common))]:
            z=q[sel]
            for (m,s),cut in cuts.items():
                flows.append(dict(dataset=code,width=width,scope=subset,model=m,seed=s,**stats(z,z[f'{m}_{s}'].values,cut)))
    save(supports,OUT/f'{code}_support.csv')
    save(flows,OUT/f'{code}_pair.csv')
    pd.concat(counts).to_csv(OUT/f'{code}_minutes.csv',index=False)
if __name__=='__main__':
    for d in sys.argv[1:] or TARGETS:main(d)
