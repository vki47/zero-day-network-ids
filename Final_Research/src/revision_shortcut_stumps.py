"""Development-selected one-feature, one-split shortcut diagnostic."""
from pathlib import Path
from runtime_setup import configure_runtime
configure_runtime()
import json
import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import average_precision_score
from run_benchmark import threshold,measure
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/revision_20261208'

def main():
    d=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz')
    columns=json.loads((ROOT/'data/model_features.json').read_text())['raw_columns']
    d[columns]=d[columns].replace([np.inf,-np.inf],np.nan)
    parts={s:d[d.partition==s].reset_index(drop=True) for s in ['train','development','calibration','test','later']}
    candidates=[];rows=[];frames=[]
    for family in ['Exploits','Fuzzers','Generic','Reconnaissance']:
        keep=parts['train'].Attack!=family;dev=parts['development'].Attack!=family;best=None
        for feature in columns:
            median=float(parts['train'].loc[parts['train'].Label==0,feature].median())
            x={s:q[[feature]].fillna(median).to_numpy(dtype=np.float64) for s,q in parts.items()}
            model=DecisionTreeClassifier(max_depth=1,class_weight='balanced',random_state=7).fit(x['train'][keep],parts['train'].loc[keep,'Label'])
            ap=average_precision_score(parts['development'].loc[dev,'Label'],model.predict_proba(x['development'][dev])[:,1])
            candidates.append(dict(held_out=family,feature=feature,development_ap=ap))
            if best is None or ap>best[0]:best=(ap,feature,median,x,model)
        ap,feature,median,x,model=best
        t=threshold(model.predict_proba(x['calibration'][parts['calibration'].Label==0])[:,1],.01)
        for s in ['test','later']:
            score=model.predict_proba(x[s])[:,1]
            rows.append(dict(held_out=family,feature=feature,imputation_median=median,development_ap=ap,tree_split=float(model.tree_.threshold[0]),partition=s,**measure(parts[s],score,t,family)))
            q=parts[s][['row_id','window','Label','Attack']].copy();q['score']=score;q['held_out']=family;q['partition']=s;frames.append(q)
    pd.DataFrame(rows).to_csv(OUT/'shortcut_stumps.csv',index=False)
    pd.DataFrame(candidates).to_csv(OUT/'shortcut_candidates.csv',index=False)
    pd.concat(frames).to_csv(OUT/'shortcut_scores.csv.gz',index=False)
    print(pd.DataFrame(rows)[['held_out','feature','partition','unseen_recall','fpr','tree_split']].to_string(index=False))

if __name__=='__main__':main()
