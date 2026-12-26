"""Aggregate weighting, weighting gaps, leave-one-time-bin ranges and source decisions."""
from pathlib import Path
import sys
from combined_fetch import ROOT
import numpy as np
import pandas as pd
OUT=ROOT/'results/time'
TARGETS={'bot':'NF-BoT-IoT-v3','ton':'NF-ToN-IoT-v3','cic':'NF-CSE-CIC-IDS2018-v3'}
MODELS=['EGraphSAGE','Autoencoder','IsolationForest']
FAMILIES=['Exploits','Fuzzers','Generic','Reconnaissance']
def read(name):return pd.read_csv(OUT/name,float_precision='round_trip')
def source_counts():
    from extend_core import CACHE
    original=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz').query("partition=='test' and Label==1")
    pd.crosstab(original.Attack,original.window).to_csv(OUT/'original_support.csv')
    shared=None
    for part in ['unsw1','unsw5','host0','host1','host2']:
        q=pd.read_csv(CACHE/f'{part}_decisions.csv.gz',usecols=['row_id'])
        if part.startswith('unsw'):shared=set(q.row_id) if shared is None else shared&set(q.row_id)
    rows=[];ids=set()
    for part in ['unsw1','unsw5','host0','host1','host2']:
        q=pd.read_csv(CACHE/f'{part}_decisions.csv.gz')
        assert not q.duplicated(['row_id','model','seed','family']).any()
        if part.startswith('host'):
            assert not ids&set(q.row_id)
            ids.update(q.row_id)
        if part=='unsw1':base=set(q.row_id)
        q['common']=q.row_id.isin(shared)
        q['attack']=q.Label.eq(1)
        q['hit']=q.alarm&q.attack
        q['false']=q.alarm&~q.attack
        q['benign']=~q.attack
        for f in FAMILIES:
            a=q[((q.family==f)|(q.family=='all'))&((q.Attack==f)|q.benign)]
            w=a.groupby(['model','seed','minute','common'])[['attack','benign','hit','false']].sum().reset_index()
            rows.append(w.assign(family=f,part=part))
    assert ids==base
    pd.concat(rows).to_csv(OUT/'source_minutes.csv',index=False)
def source_summary():
    q=read('source_minutes.csv')
    assert not q.duplicated(['model','seed','minute','common','family','part']).any()
    for part,g in q.groupby('part'):
        counts=g.groupby(['model','seed','family'])[['attack','benign','hit','false']].sum()
        raw=read(f'{part}_scores.csv').query("period=='all'").set_index(['model','seed','family'])
        assert len(counts)==len(raw)==(12 if part.startswith('host') else 36)
        np.testing.assert_array_equal(counts.sort_index().values,raw.sort_index()[['attacks','benign','tp','fp']].values)
    rows=[]
    q['design']=q.part.where(~q.part.str.startswith('host'),'host')
    for design,x in q.groupby('design'):
        for subset,z in [('all',x),('common',x[x.common])]:
            g=z.groupby(['model','seed','family','minute'])[['attack','benign','hit','false']].sum().reset_index()
            for (m,s,f),a in g.groupby(['model','seed','family']):
                a=a[a.attack+a.benign>0]
                out=dict(design=design,scope=subset,model=m,seed=s,family=f,n=int(a.attack.sum()),benign=int(a.benign.sum()),attack_minutes=int((a.attack>0).sum()),tp=int(a.hit.sum()),fp=int(a.false.sum()))
                assert out['n']>=20
                rows.append(dict(**out,recall=a.hit.sum()/a.attack.sum(),fpr=a.false.sum()/a.benign.sum(),minute_recall=(a.hit/a.attack).mean(),minute_fpr=(a.false/a.benign).mean()))
    df=pd.DataFrame(rows)
    return df
def weights(q,code,sample,width):
    rows=[]
    assert not q.duplicated(['model','minute','seed']).any()
    assert q.groupby('minute').size().eq(9).all()
    for k in ['attacks','benign']: assert q.groupby('minute')[k].nunique().eq(1).all()
    for m,g in q.groupby('model'):
        r=g.groupby('minute')[['attacks','benign','tp','fp']].mean()
        for k,num,den in [('recall','tp','attacks'),('fpr','fp','benign')]:
            t=r.loc[r[den]>0,[num,den]].copy()
            if not len(t):continue
            t['sumrates']=t[num]/t[den];t['n']=1
            b=t.groupby(t.index//5).sum().values
            totals=b.sum(axis=0)
            j=totals-b
            j=j[j[:,1]>0]
            boot=b[np.random.default_rng(7).integers(len(b),size=(2000,len(b)))].sum(axis=1)
            delta=boot[:,0]/boot[:,1]-boot[:,2]/boot[:,3]
            rate=totals[0]/totals[1]
            mr=totals[2]/totals[3]
            loo=j[:,0]/j[:,1] if len(j) else [np.nan]
            rows.append(dict(dataset=code,sample=sample,width=width,model=m,metric=k,minutes=len(t),bins=len(b),n=int(totals[1]),flow=rate,minute=mr,gap=rate-mr,top5=t[den].nlargest(5).sum()/totals[1],loo_low=min(loo),loo_high=max(loo),gap_lo=np.quantile(delta,.025),gap_hi=np.quantile(delta,.975)))
    return rows
def summarize():
    rows=[]
    for d,name in TARGETS.items():
        q=read(f'../combined/{name}_minutes.csv').rename(columns={'window':'minute'})
        q['attacks']=q.tp+q.fn;q['benign']=q.fp+q.tn
        rows+=weights(q,d,'original',1)
        for width in (1,5):
            z=read(d+'_minutes.csv').query('width==@width')
            a=read(d+'_pair.csv').query("width==@width and scope=='all'")
            assert len(a)==9
            cols=['attacks','benign','tp','fp']
            np.testing.assert_array_equal(z.groupby(['model','seed'])[cols].sum().sort_index(),a.set_index(['model','seed'])[cols].sort_index())
            rows+=weights(z,d,'fresh',width)
    return pd.DataFrame(rows)
def main(check=False):
    if not check:source_counts()
    for f,x in [('weighting',summarize()),('source_summary',source_summary())]:
        if check:pd.testing.assert_frame_equal(x,read(f+'.csv'),rtol=1e-10,atol=1e-12)
        else:x.to_csv(OUT/f'{f}.csv',index=False)
        print(f,len(x),'rows verified')
if __name__=='__main__':main('--check' in sys.argv)
