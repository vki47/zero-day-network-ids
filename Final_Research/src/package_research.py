"""Create an integrity manifest and a portable archive of all research deliverables."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(8*1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def included(p):
    rel=p.relative_to(ROOT)
    return not (rel.parts[0] in ['runtime','tools','qa'] or '__pycache__' in rel.parts or p.name in ['SHA256SUMS.txt','PACKAGE_MANIFEST.json'] or (rel.parts[:2]==('data','raw') and p.name=='NF-UNSW-NB15-v3.csv'))

def main():
    # The manuscript builder owns the structured bibliography and stable keys.
    assert (ROOT/'references/references.bib').exists()
    paths=sorted(p for p in ROOT.rglob('*') if p.is_file() and included(p))
    records=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in paths]
    (ROOT/'SHA256SUMS.txt').write_text('\n'.join(r['sha256']+'  '+r['path'] for r in records)+'\n')
    manifest={'package':'Final_Research_Package.zip','research_files':len(paths),'excluded_bulk':['runtime/ third-party Python packages','tools/ local renderer and downloads','qa/ rendered page intermediates','data/raw/**/NF-UNSW-NB15-v3.csv (already inside included official ZIP)'],'all_excluded_files_remain_in_local_project':True,'records':records}
    (ROOT/'PACKAGE_MANIFEST.json').write_text(json.dumps(manifest,indent=2))
    output=ROOT.parent/'Final_Research_Package.zip'
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in paths+[ROOT/'SHA256SUMS.txt',ROOT/'PACKAGE_MANIFEST.json']:
            compress=zipfile.ZIP_STORED if p.suffix in ['.zip','.gz','.png','.pdf','.docx'] else zipfile.ZIP_DEFLATED
            z.write(p,arcname='Final_Research/'+p.relative_to(ROOT).as_posix(),compress_type=compress)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        assert 'Final_Research/paper/Final_Draft.pdf' in z.namelist()
        assert 'Final_Research/paper/Final_Draft.docx' in z.namelist()
    (ROOT.parent/'Final_Research_Package.sha256').write_text(sha(output)+'  '+output.name+'\n')
    print(json.dumps({'archive':str(output),'bytes':output.stat().st_size,'research_files':len(records),'integrity':'ZIP CRC verified for every member'},indent=2))
if __name__=='__main__':main()
