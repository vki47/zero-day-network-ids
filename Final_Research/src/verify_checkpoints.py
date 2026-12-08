"""Replay saved detector checkpoints against persisted scores."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from runtime_setup import configure_runtime
configure_runtime()
import pandas as pd,numpy as np,torch,joblib,json,time
from models import Autoencoder,EGraphSAGE,EdgeMLP,make_graphs,graph_scores,ae_scores
from run_benchmark import signed_log
torch.set_num_threads(1)

def main():
    started=time.perf_counter();d=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz')
    features=json.loads((ROOT/'data/model_features.json').read_text())['raw_columns']
    d[features]=d[features].replace([np.inf,-np.inf],np.nan)
    p=joblib.load(ROOT/'models/preprocessor.joblib');rows=[]
    for path in sorted((ROOT/'models').glob('*_*_*.*')):
        family,seed,name=path.stem.split('_');s=pd.read_csv(ROOT/'results/scores'/f'{path.stem}.csv.gz')
        if name=='IsolationForest':model=joblib.load(path)
        else:
            ck=torch.load(path,weights_only=True);dd=ck['dimension']
            model=Autoencoder(dd) if name=='Autoencoder' else EdgeMLP(dd) if name=='EdgeMLP' else EGraphSAGE(dd,ck['hidden_dim'])
            model.load_state_dict(ck['state_dict'])
        checks=[]
        for partition in ['development','calibration','test','later']:
            test=d[d.partition==partition]
            if partition in ['development','calibration']:test=test[test.Attack!=family]
            test=test.reset_index(drop=True);saved=s[s.partition==partition]
            assert np.array_equal(test.row_id.to_numpy(),saved.row_id.to_numpy()),(path,partition,'row alignment')
            x=p.transform(test[features]).astype(np.float32)
            if name=='IsolationForest':pred=-model.score_samples(x)
            elif name=='Autoencoder':pred=ae_scores(model,x)
            else:pred=graph_scores(model,make_graphs(test,x,name=='RewiredSAGE',20260930),len(test))
            error=float(np.max(np.abs(saved.score.to_numpy()-pred)))
            assert np.allclose(saved.score,pred,rtol=1e-6,atol=1e-6),(path,partition,error)
            checks.append({'partition':partition,'scores_replayed':len(pred),'maximum_absolute_error':error})
        rows.append({'checkpoint':path.name,'partitions':checks,'passed':True})
    result={'checkpoints_replayed':len(rows),'elapsed_seconds':time.perf_counter()-started,'all_passed':True,'details':rows}
    (ROOT/'results/checkpoint_verification.json').write_text(json.dumps(result,indent=2));print('replayed',len(rows),'checkpoints; all passed')
if __name__=='__main__':main()
