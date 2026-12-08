"""Download the official open-access archive; keep extraction inside data/raw."""
from pathlib import Path
import urllib.request,json,zipfile,hashlib
ROOT=Path(__file__).resolve().parents[1]
UUID='abd2f5d8-e268-4ff0-84fb-f2f7b3ca3e8f'

def main():
    raw=ROOT/'data/raw';raw.mkdir(parents=True,exist_ok=True);path=raw/'NF-UNSW-NB15-v3.zip'
    if not path.exists():
        with urllib.request.urlopen(f'https://api.rdm.uq.edu.au/datasets/{UUID}/download',timeout=60) as response:metadata=json.load(response)
        assert metadata['accessType']=='OPEN' and metadata['packagingStatus']==0
        urllib.request.urlretrieve(metadata['url'],path)
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            target=(raw/entry.filename).resolve()
            if not target.is_relative_to(raw.resolve()):raise ValueError('Unsafe archive path')
        archive.extractall(raw)
    print('Official dataset saved under',raw)
if __name__=='__main__':main()
