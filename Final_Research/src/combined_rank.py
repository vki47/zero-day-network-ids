"""Exploratory ranking diagnostic after seeing saturated decisions. No refit."""
from combined_fetch import ROOT, RECORDS
import pandas as pd, numpy as np
from sklearn.metrics import roc_auc_score
out=ROOT/'results/combined'
rows=[]
for d in RECORDS:
    q=pd.concat([pd.read_csv(out/f'{d}_{i}.csv.gz',float_precision='round_trip') for i in range(3)],ignore_index=True)
    assert q.row_id.is_unique
    for col in q.columns[3:]:
        name,seed=col.split('_')
        s=q[col]
        y=q.Label
        auc=roc_auc_score(y,s)
        ranks=s.rank(method='average')
        n=int(y.sum())
        assert np.isclose(auc,(ranks[y==1].sum()-n*(n+1)/2)/(n*(len(y)-n)))
        rows.append(dict(dataset=d,model=name,seed=int(seed),auc=auc,minimum=s.min(),maximum=s.max(),benign_median=s[y==0].median(),attack_median=s[y==1].median()))
a=pd.DataFrame(rows)
a.to_csv(out/'ranking.csv',index=False)
print(a.groupby(['dataset','model']).auc.agg(['mean','min','max']))
