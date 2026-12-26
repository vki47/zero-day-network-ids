# Reproducing the combined NetFlow study

Read [the study](Combined_Study.pdf), [the teaching guide](Defense_Guide.pdf) or [the release notes](../../RELEASE.md). This is an unpublished research draft. The compact package and the repository both support the checks below. Start in the folder containing `verify_release.py`, which is `Final_Research` in a checkout or the root of the extracted verification ZIP.

## 1. Check the released numbers without installing packages

```sh
python -B verify_release.py
```

Python 3.10+ is sufficient. This verifies SHA-256 digests and aggregate arithmetic without loading model files or contacting a server. A modified file causes a nonzero exit. Use the release asset digest from GitHub or the separately supplied checksum to check the ZIP itself. A checksum supplied only inside an archive cannot authenticate that archive.

## 2. Repeat the bootstrap and compare LaTeX rows

The original environment used Python 3.14. In a clean virtual environment install the compact dependencies, then run

```sh
python -m pip install -r requirements-review.txt
python -B verify_release.py --extended
```

The extended check copies the release inputs to a temporary folder and regenerates three CSVs, the transfer plot and four LaTeX tables. It compares the CSVs and table rows to the distributed files. The original study's earlier tables are embedded in the manuscript. The checker does not validate all narrative statements.

## 3. Rebuild the PDFs

Run in a disposable copy with the review dependencies and Tectonic installed. Rebuilding files may change their hashes. Tectonic may need to retrieve its TeX bundle.

```sh
python src/combined_tables.py
python src/combined_guide.py
cd paper/Combined
tectonic Combined_Study.tex
```

## 4. Regenerate the combined experiment from data

Use a second, fresh copy in a separate environment with Python 3.14 and the full dependencies. This route writes generated files, downloads large datasets and fits models on CPU. Allow several GB of free space. Review the University of Queensland [dataset terms](https://staff.itee.uq.edu.au/marius/NIDS_datasets/) first. Keep Python assertions enabled. The study machine used Windows. The entire sequence from a blank machine has not been independently tested.

```sh
python -m pip install -r requirements.txt
python -c "from pathlib import Path; Path('logs').mkdir(exist_ok=True)"
python src/fetch_dataset.py
python src/audit_data.py
python src/prepare.py
python src/run_benchmark.py
python src/combined_ttl.py
python src/combined_overlap.py
python src/combined_sample.py
python src/combined_score.py
python src/combined_verify.py
python src/combined_rank.py
python src/release_evidence.py
```

Compare the regenerated tables in [results/combined](../../results/combined/) with the untouched copy. Use the source CSV SHA-256 in [the manuscript](Combined_Study.tex) and the target archive digests in the three archive JSON files to identify the evaluated data. The UQ catalog calls the third target CSE-CIC-IDS2018 while the CSV uses CICIDS2018. The script accepts that naming difference. Numerical differences can arise across hardware or package versions.

The expanded checks compare the original follow-up's overlapping metric rows and the two earlier BoT-IoT confusion matrices. Row identity with the previous review scores is checked only if the historical per-flow file is available. Historical V1 control refits and earlier figures belong to the earlier experiments. They are outside this compact reproduction route. The [local protocol](../../configs/combined_protocol.md) records the design. Ranking, overlap and class-specific exclusion diagnostics were exploratory. Seeds share data. A verified computation is distinct from an independent validation of the scientific interpretation.
