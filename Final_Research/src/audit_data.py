"""Audit the immutable official CSV and select complete time windows without labels."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
from runtime_setup import configure_runtime
configure_runtime()
import pandas as pd
import numpy as np
import hashlib, json, time

def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''): h.update(b)
    return h.hexdigest()

def main():
    from runtime_setup import ensure_raw_csv
    path=ensure_raw_csv()
    counts={}; groups=[]; samples=[]; schema=None; offset=0; missing={}; infinities={}
    # Uniform deterministic inclusion of complete one-minute start-time windows.
    # Hash-based selection does not depend on label or measured performance.
    for df in pd.read_csv(path,chunksize=150000):
        if schema is None: schema={c:str(df[c].dtype) for c in df}
        for k,v in df.Attack.value_counts().items(): counts[k]=counts.get(k,0)+int(v)
        for c in df:
            missing[c]=missing.get(c,0)+int(df[c].isna().sum())
            if pd.api.types.is_numeric_dtype(df[c]): infinities[c]=infinities.get(c,0)+int(np.isinf(df[c]).sum())
        assert ((df.Label==0)==(df.Attack=='Benign')).all()
        df['row_id']=np.arange(offset,offset+len(df),dtype=np.int64)
        df['window']=df.FLOW_START_MILLISECONDS//60000
        g=df.groupby('window').agg(rows=('Label','size'),attacks=('Label','sum'),start=('FLOW_START_MILLISECONDS','min'),end=('FLOW_END_MILLISECONDS','max'))
        groups.append(g)
        # SplitMix64 selection is stable across chunks; select approximately 5%.
        w=df.window.to_numpy(dtype=np.uint64)
        with np.errstate(over='ignore'):
            z=w+np.uint64(20260930)+np.uint64(0x9e3779b97f4a7c15)
            z=(z^(z>>30))*np.uint64(0xbf58476d1ce4e5b9)
            z=(z^(z>>27))*np.uint64(0x94d049bb133111eb)
            z=z^(z>>31)
        samples.append(df[(z%100)<5].copy())
        offset+=len(df)
        print('audited',offset,flush=True)
    g=pd.concat(groups).groupby(level=0).agg({'rows':'sum','attacks':'sum','start':'min','end':'max'})
    g.to_csv(ROOT/'data/full_window_counts.csv')
    s=pd.concat(samples,ignore_index=True).sort_values(['FLOW_START_MILLISECONDS','row_id'])
    feature_cols=[c for c in s if c not in ['Label','Attack','row_id','window']]
    dup=s.duplicated(subset=feature_cols,keep='first')
    s[dup][['row_id','window','Attack']].to_csv(ROOT/'data/exact_duplicates_removed.csv',index=False)
    s=s[~dup].copy()
    s.to_csv(ROOT/'data/selected_flows.csv.gz',index=False)
    pd.DataFrame({'column':list(schema),'dtype':[schema[c] for c in schema], 'missing':[missing.get(c,0) for c in schema], 'infinity':[infinities.get(c,0) for c in schema]}).to_csv(ROOT/'data/schema_audit.csv',index=False)
    manifest={'dataset':'NF-UNSW-NB15-v3','official_landing_page':'https://rdm.uq.edu.au/files/abd2f5d8-e268-4ff0-84fb-f2f7b3ca3e8f','license_label':'Permitted Re-Use with Commercial Use Restriction','license_url':'https://guides.library.uq.edu.au/research-and-teaching-staff/data-deposit-checklist/license-reuse-noncommercial#s-lg-box-wrapper-25741028','download_date':'2026-09-30','csv_bytes':path.stat().st_size,'csv_sha256':digest(path),'archive_sha256':digest(ROOT/'data/raw/NF-UNSW-NB15-v3.zip'),'actual_rows':offset,'class_counts':counts,'selected_rows':len(s),'selected_class_counts':s.Attack.value_counts().to_dict(),'selected_windows':int(s.window.nunique()),'full_windows':len(g),'exact_duplicates_removed_in_selection':int(dup.sum()),'window_seconds':60,'selection':'SplitMix64(window + seed 20260930) modulo 100 < 5; complete windows','start_ms':int(g.start.min()),'end_ms':int(g.end.max()),'label_consistency':True}
    (ROOT/'data/manifest.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps(manifest,indent=2),flush=True)

if __name__=='__main__': main()
