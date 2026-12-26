# Time and window sensitivity · v1.1.0

Read the [four-page supplement](paper/Time/Time_Study.pdf) alongside the [original comparison](paper/Combined/Combined_Study.pdf). The [extension plan](configs/extension_plan.md) records the sample rules and feasibility amendment. This is an unpublished, internally checked study. Access to the GitHub release follows the repository permissions.

## Check the compact release

Use Python 3.14 in a fresh environment from this directory or the extracted verification ZIP root. Keep assertions enabled. After the dependencies are installed the checker works offline.

```sh
python -m pip install -r requirements-review.txt
python -B verify_extension.py 1.1.0
```

The checker verifies the extension hashes and the original release, reconstructs source summaries and weighting comparisons from minute counts, checks sampling and count identities, and checks the common-row totals. The raw records and per-flow scores stay outside the release. GitHub asset checksums identify the distributed ZIP. Internal checksums apply to its extracted files. The checker cannot validate how a flow was labeled or reproduce a model from counts.

## Regenerate the numbers

Use a disposable copy for rebuilding. With the review dependencies, run `python src/extend_figures.py` to recreate table bodies and the plot. Run `tectonic Time_Study.tex` inside `paper/Time`. TeX may require internet access. Rebuilding can change file hashes.

For full training, start with the [v1.0.0 from-data instructions](paper/Combined/README.md#4-regenerate-the-combined-experiment-from-data), including the original source fits, with the full dependencies. Use only locally generated model files. Keep the original flow tables, verified UQ archives and frozen models in place. Return to the folder containing this file and run in order.

```sh
python src/extend_sample.py
python src/extend_source.py 1 -1
python src/extend_source.py 5 -1
python src/extend_source.py 1 0
python src/extend_source.py 1 1
python src/extend_source.py 1 2
python src/extend_windows.py
python src/extend_time.py
python src/extend_time.py --check
python src/extend_figures.py
```

The first argument of extend_source is window width in minutes. The second is the excluded source group, with -1 for no grouping. The scripts write disposable samples and decisions to `data/external/extension`. Compare regenerated CSVs against an untouched release copy. Floating-point differences are possible across systems. The aggregate checks ran locally. An independent full refit remains pending.

## Reading the evidence

- [Original positive minutes](results/time/original_support.csv) and [later coverage](results/time/unsw1_support.csv) show denominators before family selection.
- [Source summary](results/time/source_summary.csv) gives family, model and seed outcomes. The three host groups are pooled. Files ending in scores.csv contain chronological subdivisions.
- [Weighting](results/time/weighting.csv) gives per-flow and eligible-minute fractions. The gap is flow minus minute. The interval resamples five-minute bins. The omission range removes one such bin at a time. These bins are proxies for bursts, with no claim of independent events.
- Files ending in pair.csv separate intersecting rows from width-specific rows. Files ending in support.csv give boundary, duplicate and overlap exclusions in that order. External codes bot, ton and cic refer to BoT-IoT, ToN-IoT and CSE-CIC-IDS2018. The unit for each rate in CSV is a fraction unless labeled otherwise.
