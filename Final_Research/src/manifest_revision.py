"""Record hashes for the revised paper, measurements, code and retained inputs."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(8*1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def main():
    verified=json.loads((ROOT/'results/revision_20261208/independent_verification.json').read_text())
    assert verified['all_passed']
    assert json.loads((ROOT/'results/revision_20261208/shortcut_verification.json').read_text())['all_passed']
    paths=set()
    for pattern in ['src/*.py','models/*','results/scores/*','results/revision_20261208/*','data/external/*/*.zip','figures/*.pdf','figures/*.png','paper/Revision_20261208/*']:
        paths.update(p for p in ROOT.glob(pattern) if p.is_file() and p.suffix not in ['.log','.pyc'] and p.name!='Revision_Manifest.json')
    for relative in ['configs/benchmark.json','data/benchmark_flows.csv.gz','data/manifest.json','data/model_features.json','data/leakage_audit.json','data/README.md','results/metrics.csv','results/analysis_verification.json','results/checkpoint_verification.json','references/reference_metadata.json','references/references.bib','docs/REVISION_20261208.md','docs/CLEANUP_20261208.md','requirements.txt','reproduce_revision.ps1','run_python.ps1','README.md','qa/revision_20261208/checks.json','qa/revision_20261208/visual_review.json','qa/cleanup_20261208/verification.json']:
        p=ROOT/relative
        if p.exists():paths.add(p)
    records=[dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(paths)]
    result=dict(revision='2026-12-08',files=len(records),paper='paper/Revision_20261208/Revised_IEEE_Paper.pdf',paper_sha256=sha(ROOT/'paper/Revision_20261208/Revised_IEEE_Paper.pdf'),source_raw_csv_sha256=json.loads((ROOT/'data/manifest.json').read_text())['csv_sha256'],records=records)
    dest=ROOT/'paper/Revision_20261208/Revision_Manifest.json';dest.write_text(json.dumps(result,indent=2))
    assert all(sha(ROOT/r['path'])==r['sha256'] for r in records)
    print('Revision manifest verified:',len(records),'files; paper SHA-256',result['paper_sha256'])

if __name__=='__main__':main()
