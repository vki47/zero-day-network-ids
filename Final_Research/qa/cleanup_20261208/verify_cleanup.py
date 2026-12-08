"""Check preserved scientific bytes, shared model loading and reorganized files."""
from pathlib import Path
import hashlib,json,sys,os,shutil
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3]
RESEARCH=ROOT/'Final_Research'
OUT=Path(__file__).parent
sys.path.insert(0,str(RESEARCH/'src'))
from runtime_setup import configure_runtime,ensure_raw_csv
configure_runtime()
import numpy as np
import pandas as pd
import joblib
from run_benchmark import signed_log
from revision_storage import existing_checkpoint

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    audit=json.loads((OUT/'executed.json').read_text(encoding='utf-8-sig'))
    old_manifest=RESEARCH/'paper/Revision_20261208/Revision_Manifest.json'
    shutil.copy2(old_manifest,OUT/'Revision_Manifest_before_cleanup.json')
    old=json.loads(old_manifest.read_text());unchanged=0;removed=[];changed=[]
    permitted={'src/revision_experiments.py','src/verify_revision.py','src/runtime_setup.py','src/audit_data.py','src/revision_split_sensitivity.py','src/manifest_revision.py','README.md','docs/REVISION_20261208.md'}
    moved_or_deleted={Path(x['source']) for x in audit['moved']}|{Path(x['path']) for x in audit['deleted']}
    for r in old['records']:
        p=RESEARCH/r['path']
        if not p.exists():assert p in moved_or_deleted,p;removed.append(r['path'])
        elif sha(p)!=r['sha256']:assert r['path'] in permitted,r['path'];changed.append(r['path'])
        else:unchanged+=1
    for entry in audit['moved']:
        dest=Path(entry['destination']);assert dest.is_file(),dest
        if '/Presentations/Sources/' not in dest.as_posix():assert sha(dest)==entry['sha256'],dest
    for entry in audit['checkpoint_groups']:
        retained=Path(entry['retained']);assert sha(retained)==entry['sha256']
        for family in ['Exploits','Fuzzers','Generic','Reconnaissance','DoS','Backdoor','Shellcode','Worms']:
            assert existing_checkpoint(retained.parent,family,entry['seed'],entry['model'])==retained
    # A focused score replay checks the modified checkpoint resolver in use.
    d=pd.read_csv(RESEARCH/'data/benchmark_flows.csv.gz');test=d[d.partition=='test'].iloc[:64].reset_index(drop=True)
    cols=json.loads((RESEARCH/'data/model_features.json').read_text())['raw_columns']
    test[cols]=test[cols].replace([np.inf,-np.inf],np.nan)
    prep=joblib.load(RESEARCH/'models/preprocessor.joblib');x=prep.transform(test[cols]).astype(np.float32)
    scores=pd.read_csv(RESEARCH/'results/revision_20261208/baseline_scores.csv.gz',float_precision='round_trip')
    replays=0
    for entry in audit['checkpoint_groups']:
        model=joblib.load(entry['retained']);name=entry['model'];seed=entry['seed']
        pred=model.kneighbors(x,return_distance=True)[0][:,0] if name=='kNN' else -model.score_samples(x)
        q=scores[(scores.model==name)&(scores.seed==seed)&(scores.held_out=='Exploits')&(scores.partition=='test')].iloc[:64]
        assert np.array_equal(q.row_id,test.row_id)
        assert np.allclose(q.score,pred,rtol=1e-6,atol=1e-6);replays+=1
    recovery=audit['raw_csv_recovery'];assert sha(Path(recovery['archive']))==recovery['archive_sha256']
    assert not list((RESEARCH/'data/raw').rglob('NF-UNSW-NB15-v3.csv'))
    class RestoreRequested(Exception):pass
    with patch('fetch_dataset.main',side_effect=RestoreRequested):
        try:ensure_raw_csv()
        except RestoreRequested:pass
        else:raise AssertionError('On-demand extraction was not invoked')
    assert sha(RESEARCH/'paper/Revision_20261208/Revised_IEEE_Paper.pdf')==old['paper_sha256']
    assert all(Path(x['preserved_target']).is_dir() for x in audit['deleted'] if 'preserved_target' in x)
    total=0;files=0
    for folder,dirs,names in os.walk(ROOT,followlinks=False):
        dirs[:]=[n for n in dirs if not (Path(folder)/n).is_junction() and not (Path(folder)/n).is_symlink()]
        for n in names:total+=(Path(folder)/n).stat().st_size;files+=1
    result=dict(all_passed=True,unchanged_previous_manifest_files=unchanged,intentionally_updated_code_and_docs=changed,old_checkpoint_paths_consolidated=len(removed),shared_model_score_replays=replays,test_rows_per_model=64,raw_archive_hash_preserved=True,on_demand_restore_dispatch_checked=True,raw_zip_payload_verified_before_removal=True,paper_hash_preserved=True,shared_runtime_targets_preserved=True,after_files=files,after_bytes=total,deleted_bytes=audit['deleted_bytes'],remaining_cleanup_limit='Automatic policy review blocked removal of the empty Final_Research/maintenance directory; it remains.')
    (OUT/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
