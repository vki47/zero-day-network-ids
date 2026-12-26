"""Post hoc audit of shifted measurements and autoencoder contributions in normal traffic."""
from extend_core import *
def main():
    NEW.mkdir(exist_ok=True)
    (prep,cols,models),cuts=frozen(models=['Autoencoder'])
    train=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz').query("Label==0 and partition=='train'").replace([np.inf,-np.inf],np.nan)
    num=prep.transformers_[0][2]
    cat=prep.transformers_[1][2]
    enc=prep.named_transformers_['categorical']
    groups=[[i] for i in range(len(num))]
    start=len(num)
    for c,count,rare in zip(cat,enc.categories_,enc.infrequent_categories_):
        size=len(count)-(len(rare)-1 if rare is not None else 0)
        groups.append(list(range(start,start+size)));start+=size
    assert start==117
    rows=[];features=[];dists=[]
    for code in ['source',*TARGETS]:
        if code=='source':
            d=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz').query("partition=='calibration'").replace([np.inf,-np.inf],np.nan)
        else:
            d,_=data(code,1)
            d=d[d.role=='test']
        q=d[d.Label==0].reset_index(drop=True)
        x=matrix(prep,cols,q)
        for c,idx in zip(num+cat,groups):
            s=q[c];ref=train[c]
            features.append(dict(dataset=code,field=c,n=len(q),missing=s.isna().mean(),zero=s.eq(0).mean(),
                                 minus_one=s.eq(-1).mean(),max16=s.eq(65535).mean(),median=s.median(),
                                 outside=((s<ref.min())|(s>ref.max())).mean(),novel_category=(~s.isin(ref)).mean() if c in cat else np.nan,
                                 abs_z_gt5=(np.abs(x[:,idx[0]])>5).mean() if c in num else np.nan))
        for key,model in models.items():
            model.eval()
            with torch.no_grad():
                res=np.vstack([((model(torch.tensor(a))-torch.tensor(a))**2).numpy() for a in np.array_split(x,max(1,int(np.ceil(len(x)/4096))))])
            p=res.mean(axis=1)
            by=np.column_stack([res[:,idx].sum(axis=1)/117 for idx in groups])
            np.testing.assert_allclose(by.sum(axis=1),p,rtol=1e-5)
            t=cuts[key]
            dists.append(dict(dataset=code,seed=key[1],cutoff=t,n=len(p),minimum=p.min(),median=np.median(p),p99=np.quantile(p,.99),fpr=(p>t).mean()))
            for i,c in enumerate(num+cat):
                rows.append(dict(dataset=code,seed=key[1],field=c,share_of_total=by[:,i].sum()/p.sum(),
                                 mean_fraction=np.mean(by[:,i]/p),largest_fraction=(by.argmax(axis=1)==i).mean(),
                                 exceeds_alone=(by[:,i]>t).mean(),rest_exceeds=(p-by[:,i]>t).mean()))
        print(code,len(q),flush=True)
        del q,x,d,by,res
    save(features,NEW/'feature_shift.csv')
    save(rows,NEW/'residuals.csv')
    save(dists,NEW/'benign_scores.csv')
if __name__=='__main__':main()
