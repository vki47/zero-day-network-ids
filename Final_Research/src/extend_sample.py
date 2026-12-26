"""Extract disjoint bins from the UQ archives. Only the aggregate counts are released."""
from combined_sample import ARCHIVES, block, fetch, ROOT
from pathlib import Path
import csv,hashlib,zipfile,json,sys
CACHE=ROOT/'data/external/extension'
OUT=ROOT/'results/time'
NEW=ROOT/'results/transfer'
TARGETS={'bot':'NF-BoT-IoT-v3','ton':'NF-ToN-IoT-v3','cic':'NF-CSE-CIC-IDS2018-v3'}
ROLES=['train','development','calibration','test']
def source_bins():
    def read(f):
        with (ROOT/'data'/f).open() as h:return sorted({int(r['window'])//5 for r in csv.DictReader(h)})
    bins=sorted(set(read('full_window_counts.csv'))-set(read('partition_windows.csv')))
    gap,=[i for i in range(1,len(bins)) if bins[i]-bins[i-1]>288]
    chosen=[a[(2*i+1)*len(a)//32] for a in (bins[:gap],bins[gap:]) for i in range(16)]
    return dict(zip(chosen,['train']*10+['development']*3+['calibration']*3+['test']*16))
def select(b,limit=3):
    if any(block(m)<3 for m in range(5*b,5*b+5)):return False
    mask=2**64-1
    z=(b+20261226+0x9e3779b97f4a7c15)&mask
    z=((z^(z>>30))*0xbf58476d1ce4e5b9)&mask
    z=((z^(z>>27))*0x94d049bb133111eb)&mask
    return (z^(z>>31))%100<limit
def extract(code):
    CACHE.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    if code=='unsw':
        path=ROOT/'data/raw/NF-UNSW-NB15-v3.zip'
        sha=json.loads((ROOT/'data/manifest.json').read_text())['archive_sha256']
        bins=source_bins()
        name='NF-UNSW-NB15-v3'
    else:
        name=TARGETS[code]
        path=fetch(name);sha=ARCHIVES[name]
    with path.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==sha
    counts={};eligible={}
    with zipfile.ZipFile(path) as z,(CACHE/f'{code}.tmp').open('wb') as out:
        member,=[p for p in z.namelist() if p.split('/')[-1]==name.replace('CSE-CIC-IDS','CICIDS')+'.csv']
        limit=3
        if code=='bot':
            with z.open(member) as stream:
                next(stream)
                occupied={int(row[:row.index(b',')])//300000 for row in stream}
            while sum(select(b,limit) for b in occupied)<12:
                limit+=3
                assert limit<=99
            print('BoT limit',limit,flush=True)
        with z.open(member) as data:
            header=data.readline().decode('utf-8-sig').strip()
            assert header.startswith('FLOW_START_MILLISECONDS,')
            out.write(('row_id,'+header+'\n').encode())
            for i,row in enumerate(data):
                b=int(row[:row.index(b',')])//300000
                if b not in eligible:eligible[b]=(b in bins if code=='unsw' else select(b,limit))
                if eligible[b]:
                    counts[b]=counts.get(b,0)+1
                    out.write(str(i).encode()+b','+row)
    if code!='unsw':
        n=len(counts)
        bins={b:ROLES[sum(i>=int(q*n) for q in (.25,.35,.55))] for i,b in enumerate(sorted(counts))}
    assert set(bins)==set(counts) and set(bins.values())==set(ROLES)
    with (OUT/f'{code}_bins.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['bin','role','rows'])
        for b in sorted(counts):w.writerow([b,bins[b],counts[b]])
    (CACHE/f'{code}.tmp').replace(CACHE/f'{code}.csv')
    print(code,i+1,len(bins),sum(counts.values()),flush=True)
if __name__=='__main__':
    for c in sys.argv[1:] or ['unsw',*TARGETS]:extract(c)
