"""Prepare a bounded cleanup plan after proving duplicate inputs/checkpoints."""
from pathlib import Path
import hashlib,json,zipfile,os,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[3]
RESEARCH=ROOT/'Final_Research'
OUT=Path(__file__).parent

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    files=[]
    for directory,dirs,names in os.walk(ROOT,followlinks=False):
        dirs[:]=[n for n in dirs if not (Path(directory)/n).is_junction() and not (Path(directory)/n).is_symlink()]
        files.extend(Path(directory)/n for n in names)
    plan=dict(workspace=str(ROOT),before_files=len(files),before_bytes=sum(p.stat().st_size for p in files),moves=[],delete_files=[],delete_directories=[],delete_links=[],checkpoint_groups=[])
    def move(src,dst):
        a=ROOT/src;b=ROOT/dst
        assert a.is_file() and not b.exists(),(a,b)
        plan['moves'].append(dict(source=str(a),destination=str(b),bytes=a.stat().st_size,sha256=sha(a)))
    def delete(path,reason):
        assert path.is_file()
        plan['delete_files'].append(dict(path=str(path),bytes=path.stat().st_size,sha256=sha(path),reason=reason))
    # Identical benign checkpoint copies collapse to one independent file per seed.
    results=RESEARCH/'results/revision_20261208'
    for model in ['kNN','IF_benign_selected']:
        for seed in [7,19,43]:
            copies=sorted(results.glob(f'*_{seed}_{model}.joblib'))
            assert len(copies)==8,(model,seed,len(copies))
            hashes={sha(p) for p in copies};assert len(hashes)==1,(model,seed,'not byte-identical')
            target=results/f'shared_{seed}_{model}.joblib'
            move(copies[0].relative_to(ROOT),target.relative_to(ROOT))
            for p in copies[1:]:delete(p,'byte-identical copy of retained shared benign checkpoint')
            plan['checkpoint_groups'].append(dict(model=model,seed=seed,original_copies=8,retained=str(target),sha256=next(iter(hashes))))
    # Prove the expanded CSV can be recovered byte-for-byte from the retained ZIP.
    raw=next((RESEARCH/'data/raw').rglob('NF-UNSW-NB15-v3.csv'))
    archive=RESEARCH/'data/raw/NF-UNSW-NB15-v3.zip'
    expected=json.loads((RESEARCH/'data/manifest.json').read_text())['csv_sha256']
    assert sha(raw)==expected
    with zipfile.ZipFile(archive) as z:
        names=[n for n in z.namelist() if Path(n).name=='NF-UNSW-NB15-v3.csv'];assert len(names)==1
        h=hashlib.sha256();size=0
        with z.open(names[0]) as stream:
            for block in iter(lambda:stream.read(8*1024*1024),b''):h.update(block);size+=len(block)
        assert h.hexdigest()==expected and size==raw.stat().st_size
    plan['raw_csv_recovery']=dict(archive=str(archive),member=names[0],csv_sha256=expected,expanded_bytes=size,archive_sha256=sha(archive))
    delete(raw,'expanded copy verified byte-for-byte inside retained official ZIP; scripts restore on demand')
    # Retain presentation sources and embedded/unique input assets, discard build products.
    source_files=['build.mjs','export.mjs','finalize.mjs','data.json','deck.proto.json','validation.json','srmist.png','srmist-wide.png','srm-logo.png','srm-footer.png']
    for name in source_files:
        if (ROOT/'.ppt-build'/name).exists():move(Path('.ppt-build')/name,Path('Presentations/Sources/Research_20261027')/name)
    move('.ppt-build/START_HERE.ipynb','Archives/Colab_20261015/START_HERE.ipynb')
    for name in ['build.mjs','finalize.mjs','merge.ps1','original.pptx','additions.pptx']:
        move(Path('.slide-edit')/name,Path('Presentations/Sources/Legacy_Edit')/name)
    move('output/SRM_Research_Presentation_Updated.pptx','Presentations/Legacy_Updated/SRM_Research_Presentation_Updated.pptx')
    if (ROOT/'ZeroDay_Colab_Research.zip').is_file():
        move('ZeroDay_Colab_Research.zip','Archives/Colab_20261015/ZeroDay_Colab_Research.zip')
    else:
        plan['already_absent_at_execution_preparation']=['ZeroDay_Colab_Research.zip; no deletion or move performed by this cleanup']
    for folder in ['.ppt-build','.slide-edit','output']+[p.name for p in ROOT.glob('.chart-data-*') if p.is_dir()]:
        a=ROOT/folder
        if a.is_dir():plan['delete_directories'].append(dict(path=str(a),reason='temporary build/cache directory; useful sources moved before removal'))
    for folder in ['.ppt-build','.slide-edit']:
        p=ROOT/folder/'node_modules'
        if p.is_junction():plan['delete_links'].append(dict(path=str(p),target=str(p.resolve()),reason='temporary build junction; unlink only, preserve external runtime target'))
    for p in (RESEARCH/'qa').rglob('*.png'):
        if p.parent==RESEARCH/'qa/revision_20261208' and p.name.startswith('page-'):continue
        delete(p,'regenerable render/contact-sheet image; retained source PDF or document remains')
    for p in sorted({p.parent for p in files if p.parent.name=='__pycache__'}):
        plan['delete_directories'].append(dict(path=str(p),reason='regenerable Python bytecode cache'))
    for p in (RESEARCH/'qa/pre_revision_20261208').glob('renderer_probe.*'):delete(p,'temporary renderer dependency probe')
    # Presentation final files must be self-contained before chart scratch is removed.
    pptx=list((ROOT/'Presentations').rglob('*.pptx'))+[ROOT/'output/SRM_Research_Presentation_Updated.pptx']
    for p in pptx:
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None,p
            for name in z.namelist():
                if name.endswith('.rels'):
                    for rel in ET.fromstring(z.read(name)):
                        target=rel.attrib.get('Target','')
                        if rel.attrib.get('TargetMode')=='External':
                            assert not (target.lower().startswith('file:') or '.chart-data-' in target),(p,target)
    (OUT/'plan.json').write_text(json.dumps(plan,indent=2))
    print(json.dumps(dict(before_bytes=plan['before_bytes'],moves=len(plan['moves']),duplicate_checkpoints_removed=42,expanded_csv_bytes=size,individual_deletions=len(plan['delete_files']),temporary_directories=len(plan['delete_directories']),plan=str(OUT/'plan.json')),indent=2))

if __name__=='__main__':main()
