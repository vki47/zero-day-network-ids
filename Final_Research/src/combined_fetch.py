"""Fetch open UQ NetFlow V3 archives in resumable ranges. No transient links saved."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json, time, urllib.request, zipfile
ROOT = Path(__file__).resolve().parents[1]
RECORDS = {
    'NF-BoT-IoT-v3': ('db0187cc-1f78-4215-8e34-303364498866',72956946),
    'NF-ToN-IoT-v3': ('343e2e8c-6e6e-4a0c-813d-a46acea1b7f4',417476635),
    'NF-CSE-CIC-IDS2018-v3': ('4ac221b1-6bd6-42b1-bdf7-03f4fc7efb22',780113687)}
def fetch(name):
    uid, size = RECORDS[name]
    dest = ROOT/'data/external'/name/(name+'.zip')
    if dest.exists():
        assert dest.stat().st_size == size
        return dest
    dest.parent.mkdir(exist_ok=True,parents=True)
    with urllib.request.urlopen(f'https://api.rdm.uq.edu.au/datasets/{uid}/download',timeout=45) as r:
        meta=json.load(r)
    assert meta['accessType']=='OPEN'
    block=4*1024**2
    def piece(start):
        path=dest.with_suffix(f'.{start}.part')
        stop=min(size,start+block)-1
        if path.exists() and path.stat().st_size==stop-start+1: return path
        for i in range(5):
            try:
                req=urllib.request.Request(meta['url'], headers={'Range':f'bytes={start}-{stop}'})
                with urllib.request.urlopen(req,timeout=70) as r:
                    if r.headers.get('Content-Range')!=f'bytes {start}-{stop}/{size}':
                        raise ValueError(r.headers.get('Content-Range'))
                    b=r.read()
                if len(b)!=stop-start+1: raise IOError('Incomplete range')
                path.write_bytes(b)
                return path
            except Exception:
                if i==4: raise
                time.sleep(2**i)
    tmp=dest.with_suffix('.tmp')
    with ThreadPoolExecutor(5) as pool, tmp.open('wb') as out:
        pieces=[]
        for p in pool.map(piece,range(0,size,block)):
            pieces.append(p)
            out.write(p.read_bytes())
            if len(pieces)%10==0: print(name,out.tell(),flush=True)
    with zipfile.ZipFile(tmp) as z: assert z.testzip() is None
    tmp.replace(dest)
    for p in pieces: p.unlink()
    return dest
if __name__=='__main__':
    for name in RECORDS: print(fetch(name),flush=True)
