"""Build a compact verification archive. Run only in a clean release preparation copy."""
from pathlib import Path
import hashlib, subprocess, sys, tempfile, zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent/'Release_Packages'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hashes(paths,base):
    return ''.join(f'{digest(p)}  {p.relative_to(base).as_posix()}\n' for p in sorted(paths))
def build(v):
    if v not in ('1.1.0','1.2.0') or not __debug__:raise ValueError('Use 1.1.0 or 1.2.0 with assertions enabled')
    latest=v=='1.2.0'
    prior=ROOT/'SHA256SUMS-v1.0.0.txt'
    old={ROOT/line.split('  ',1)[1] for line in prior.read_text().splitlines()}
    scripts=['sample','core','source','windows','time','figures']
    include={prior,ROOT/'verify_extension.py',ROOT/'configs/extension_plan.md',ROOT/'data/full_window_counts.csv',
             ROOT/'data/partition_windows.csv',ROOT/'src/package_extension.py',ROOT/'TIME.md'}
    if latest:
        include.update([ROOT/'SHA256SUMS-v1.1.0.txt',ROOT/'TRANSFER.md'])
        scripts+=['transfer','diagnose','support','checks','transfer_tables']
    include.update(ROOT/f'src/extend_{name}.py' for name in scripts)
    for name,folder in [('time','Time')]+([('transfer','Extended')] if latest else []):
        include.update((ROOT/'results'/name).glob('*.csv'))
        for ext in ['.tex','.pdf','.md']:
            include.update((ROOT/'paper'/folder).glob('*'+ext))
    manifest=ROOT/f'SHA256SUMS-v{v}.txt'
    manifest.write_text(hashes(include,ROOT),encoding='ascii',newline='\n')
    OUT.mkdir(exist_ok=True)
    filename=OUT/f'NetFlow-verification-v{v}.zip'
    with zipfile.ZipFile(filename,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(include|old|{manifest}):
            assert p.is_file() and p.resolve().is_relative_to(ROOT) and p.stat().st_size<8_000_000
            entry=zipfile.ZipInfo(p.relative_to(ROOT).as_posix(),(2026,12,26,0,0,0))
            z.writestr(entry,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with tempfile.TemporaryDirectory() as temp,zipfile.ZipFile(filename) as z:
        z.extractall(temp)
        cmd=[sys.executable,'-B','verify_extension.py',v]
        subprocess.run(cmd,cwd=temp,check=True)
        file=Path(temp)/'results/time/weighting.csv'
        with file.open('ab') as f:f.write(b'x')
        failure=subprocess.run(cmd,cwd=temp,capture_output=True)
        assert failure.returncode and b'weighting.csv' in failure.stderr
        print('Clean ZIP passed. Changed CSV rejected.',len(z.namelist()),'files.')
    paper='Extended' if latest else 'Time'
    assets=[filename,ROOT/f'paper/{paper}/{paper}_Study.pdf']
    if latest:assets.append(ROOT/'paper/Extended/Defense_Guide.md')
    (OUT/f'SHA256SUMS-v{v}.txt').write_text(''.join(f'{digest(p)}  {p.name}\n' for p in assets),encoding='ascii',newline='\n')
    print(filename.name,filename.stat().st_size,digest(filename))
if __name__=='__main__':build(sys.argv[1])
