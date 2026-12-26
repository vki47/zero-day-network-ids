"""Maintainer utility. Run only from the reviewed working tree to build v1.0.0."""
from pathlib import Path
import hashlib
import zipfile
import subprocess
import sys
from tempfile import TemporaryDirectory
from combined_fetch import ROOT

patterns=[
    'verify_release.py','RELEASE.md','requirements.txt','requirements-review.txt',
    'paper/Combined/*.tex','paper/Combined/*.pdf','paper/Combined/README.md',
    'configs/combined_protocol.md','configs/benchmark.json','data/manifest.json',
    'results/metrics.csv','results/followup/without_packet_ttl.csv','results/followup/v3_external.csv',
    'results/combined/*.csv','results/combined/*.json','src/combined*.py','src/release_evidence.py',
    *['src/'+s+'.py' for s in ['fetch_dataset','audit_data','prepare','run_benchmark','models','runtime_setup',
                              'followup_source','followup_v3','revision_external']],
    *['figures/'+f+'.pdf' for f in ['family_recall','precision_recall','calibration_transfer','training_cost']]]
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    manifest=ROOT/'SHA256SUMS-v1.0.0.txt'
    files=set()
    for pattern in patterns:
        hits=list(ROOT.glob(pattern))
        if not hits: raise FileNotFoundError(pattern)
        files.update(hits)
    if any(p.is_symlink() or not p.is_file() or p.stat().st_size>3000000 for p in files):
        raise ValueError('Unexpected input')
    manifest.write_bytes(''.join(f'{digest(p)}  {p.relative_to(ROOT).as_posix()}\n' for p in sorted(files)).encode())
    folder=ROOT.parent/'Release_Packages'
    folder.mkdir(exist_ok=True)
    archive=folder/'NetFlow-verification-v1.0.0.zip'
    with zipfile.ZipFile(archive,'w') as z:
        for p in sorted(files|{manifest}):
            entry=zipfile.ZipInfo(p.relative_to(ROOT).as_posix(),(2026,12,26,0,0,0))
            z.writestr(entry,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    with TemporaryDirectory() as tmp:
        with zipfile.ZipFile(archive) as z:
            if z.testzip(): raise ValueError('Bad ZIP member')
            z.extractall(tmp)
        subprocess.run([sys.executable,'-B','verify_release.py','--extended'],cwd=tmp,check=True)
        p=Path(tmp)/'results/combined/ttl.csv'
        p.write_bytes(p.read_bytes()+b'X')
        bad=subprocess.run([sys.executable,'-B','verify_release.py'],cwd=tmp,capture_output=True)
        if not bad.returncode or b'Hash mismatch' not in bad.stderr: raise ValueError('Tamper check failed')
    assets=[archive,ROOT/'paper/Combined/Combined_Study.pdf',ROOT/'paper/Combined/Defense_Guide.pdf']
    (folder/'SHA256SUMS-v1.0.0.txt').write_bytes(''.join(f'{digest(p)}  {p.name}\n' for p in assets).encode())
    print('Tamper test passed.',archive,archive.stat().st_size)
if __name__=='__main__': main()
