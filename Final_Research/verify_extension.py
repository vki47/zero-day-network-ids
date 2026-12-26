"""Read-only versioned checks. Run with Python 3.14, pandas and NumPy installed."""
import hashlib,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
if not __debug__: raise SystemExit('Verification requires Python assertions.')
import pandas as pd,numpy as np
from extend_time import TARGETS,MODELS,read,main as time_checks
def window_checks():
    from combined_sample import block
    from extend_sample import select,source_bins
    old=pd.read_csv(ROOT/'data/partition_windows.csv')
    a=read('unsw_bins.csv')
    assert not set(a.bin)&set(old.window//5) and dict(zip(a.bin,a.role))==source_bins()
    for c in TARGETS:
        bins=read(c+'_bins.csv')
        assert bins.bin.is_unique and bins.bin.is_monotonic_increasing
        assert all(select(int(b),6 if c=='bot' else 3) for b in bins.bin)
        assert all(block(int(b)*5+i)>=3 for b in bins.bin for i in range(5))
        p=read(c+'_pair.csv')
        assert len(p)==54
        cols=['attacks','benign','tp','fp']
        def frame(scope):
            return p[p.scope==scope].set_index(['width','model','seed'])[cols].sort_index()
        pd.testing.assert_frame_equal(frame('all'),frame('paired')+frame('exclusive'))
        pair=frame('paired')
        for m in MODELS[1:]:
            np.testing.assert_array_equal(pair.loc[1,m].values,pair.loc[5,m].values)
        u=read(c+'_support.csv')
        assert (u.selected-u.cross-u.duplicates-u.purge==u.rows).all()
        for w in [1,5]:
            row=u.query("role=='test' and width==@w").iloc[0]
            t=frame('all').loc[w]
            assert t.attacks.eq(row.attacks).all() and (t.attacks+t.benign).eq(row.rows).all()
    print('PASS: disjoint time bins, counts, intersections and fixed tabular decisions')
def main():
    version=(sys.argv[1] if len(sys.argv)>1 else '1.1.0')
    if version not in ('1.1.0','1.2.0'):raise SystemExit('Use 1.1.0 or 1.2.0')
    for line in (ROOT/f'SHA256SUMS-v{version}.txt').read_text().splitlines():
        digest,path=line.split('  ',1)
        p=(ROOT/path).resolve()
        if not p.is_relative_to(ROOT) or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError('File differs: '+path)
    subprocess.run([sys.executable,'-B',str(ROOT/'verify_release.py')],check=True)
    window_checks()
    time_checks(True)
    if version=='1.2.0':
        from extend_checks import check_transfer
        check_transfer(True)
    print('PASS: v'+version+' extensions. Aggregate checks only, not a model refit.')
if __name__=='__main__':main()
