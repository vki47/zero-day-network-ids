"""Post hoc audit of exact raw-input recurrence after removing packet TTL."""
import json, pandas as pd,numpy as np
from combined_fetch import ROOT
d=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz')
cols=json.loads((ROOT/'data/model_features.json').read_text())['raw_columns']
assert len(cols)==47
rows=[]
for view,features in [('full',cols),('reduced',[c for c in cols if c not in ['MIN_TTL','MAX_TTL']])]:
    v=d[features].astype(float).replace([np.inf,-np.inf],np.nan)
    h=pd.util.hash_pandas_object(v.mask(v==0,0.),index=False)
    seen=set()
    for part in ['train','development','calibration','test','later']:
        inside=d.partition==part
        overlap=inside&h.isin(seen)
        rows.append(dict(view=view,partition=part,n=int(inside.sum()),overlap=int(overlap.sum()),attacks=int(d.loc[overlap,'Label'].sum())))
        seen.update(h[inside])
a=pd.DataFrame(rows)
print(a)
a.to_csv(ROOT/'results/combined/overlap.csv',index=False)
