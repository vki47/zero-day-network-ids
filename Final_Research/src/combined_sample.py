"""Sample whole start minutes from the three UQ CSVs, keeping raw row offsets."""
from combined_fetch import RECORDS,ROOT,fetch
import sys, zipfile, hashlib, json

OUT=ROOT/'results/combined'
OUT.mkdir(exist_ok=True)
ARCHIVES={
    "NF-BoT-IoT-v3": "cd0d3eab5b2da73a377561492aafae078432e69c7932b6302a9fbd7f51429eca",
    "NF-CSE-CIC-IDS2018-v3": "7399bdef73d29875ab388a53e2ae7e592d1952c4ef07ae6de195ba133823d97f",
    "NF-ToN-IoT-v3": "b3b6256e970a8986d87716edea4bfd436d68f04058bf5c26cf67e6d839c83698"
}

def block(m):
    z=(m+20261211+0x9e3779b97f4a7c15)&0xffffffffffffffff
    z=((z^(z>>30))*0xbf58476d1ce4e5b9)&0xffffffffffffffff
    z=((z^(z>>27))*0x94d049bb133111eb)&0xffffffffffffffff
    return ((z^(z>>31))%100)//2
def extract(name):
    archive=fetch(name)
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=ARCHIVES[name]: raise ValueError("UQ archive changed: "+name)
    folder=archive.parent
    with zipfile.ZipFile(archive) as z:
        member,=[n for n in z.namelist() if n.lower().endswith('/'+name.replace('CSE-CIC-IDS','CICIDS').lower()+'.csv')]
        with z.open(member) as f:
            head=f.readline().decode('utf-8-sig').strip()
            assert head.split(',')[0]=='FLOW_START_MILLISECONDS',head
            handles=[(folder/f'block{i}.csv').open('wb') for i in range(3)]
            for out in handles: out.write(('row_id,'+head+'\n').encode())
            buckets={}
            n=0
            try:
                for n,line in enumerate(f,1):
                    minute=int(line[:line.index(b',')])//60000
                    if minute not in buckets: buckets[minute]=block(minute)
                    b=buckets[minute]
                    if b<3: handles[b].write(str(n-1).encode()+b','+line)
                    if n%5000000==0: print(name,n,flush=True)
            finally:
                for out in handles: out.close()
    print(name,n,sha,flush=True)
    (OUT/f'{name}_archive.json').write_text(json.dumps(dict(record=RECORDS[name][0],sha256=sha,member=member,rows=n,minutes=len(buckets)),indent=2))
if __name__=='__main__':
    for name in sys.argv[1:] or RECORDS:
        extract(name)
