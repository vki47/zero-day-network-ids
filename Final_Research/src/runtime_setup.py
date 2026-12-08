"""Use bundled native packages only with the interpreter they were built for."""
import sys
import sysconfig
from pathlib import Path


def ensure_raw_csv():
    """Restore the working CSV from the retained official ZIP when required."""
    root = Path(__file__).resolve().parents[1]
    files = list((root / 'data/raw').rglob('NF-UNSW-NB15-v3.csv'))
    if not files:
        from fetch_dataset import main
        main()
        files = list((root / 'data/raw').rglob('NF-UNSW-NB15-v3.csv'))
    if len(files) != 1:
        raise RuntimeError(f'Expected exactly one raw CSV, found {len(files)}')
    return files[0]


def configure_runtime():
    runtime = Path(__file__).resolve().parents[1] / "runtime"
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    # The extension filename identifies both Python version and architecture.
    if suffix and (runtime / "numpy" / "_core" / ("_multiarray_umath" + suffix)).is_file():
        location = str(runtime)
        if location not in sys.path:
            sys.path.insert(0, location)

