"""Fixed external test of the original graph and reconstruction checkpoints."""
import json
import re
import urllib.request
import zipfile
import joblib
import numpy as np
import pandas as pd
import torch
from followup_source import inputs, ROOT, OUT, make_graphs, graph_scores, ae_scores
from models import Autoencoder, EGraphSAGE
from revision_external import metrics, digest
from run_benchmark import signed_log  # Historical CLI joblib transformers reference __main__.signed_log.

DATASET = "NF-BoT-IoT-v3"
RECORD = "db0187cc-1f78-4215-8e34-303364498866"


def acquire():
    dest = ROOT / "data/external" / DATASET / (DATASET + ".zip")
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(f"https://api.rdm.uq.edu.au/datasets/{RECORD}/download", timeout=60) as response:
        meta = json.load(response)
    if meta["accessType"] != "OPEN":
        raise ValueError("Expected an openly downloadable UQ archive")
    tmp = dest.with_suffix(".download")
    # Read bounded ranges so an interrupted large response can be retried.
    with tmp.open("wb") as out:
        total = None
        while total is None or out.tell() < total:
            start = out.tell()
            stop = start + 1024 * 1024 - 1
            for attempt in range(3):
                try:
                    request = urllib.request.Request(meta["url"], headers={"Range": f"bytes={start}-{stop}"})
                    with urllib.request.urlopen(request, timeout=45) as response:
                        end = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
                        if not end or int(end[1]) != start:
                            raise ValueError("Unexpected archive byte range")
                        block = response.read()
                        if len(block) != int(end[2]) - start + 1:
                            raise OSError("Incomplete response")
                        total = int(end[3])
                    break
                except OSError:
                    if attempt == 2:
                        raise
            out.write(block)
    with zipfile.ZipFile(tmp) as archive:
        if archive.testzip() is not None:
            raise ValueError("Archive integrity check failed")
    tmp.replace(dest)
    return dest


def selected(minutes):
    with np.errstate(over="ignore"):
        z = np.asarray(minutes, dtype=np.uint64) + np.uint64(20261211) + np.uint64(0x9e3779b97f4a7c15)
        z = (z ^ (z >> 30)) * np.uint64(0xbf58476d1ce4e5b9)
        z = (z ^ (z >> 27)) * np.uint64(0x94d049bb133111eb)
        return ((z ^ (z >> 31)) % 100) < 2


def window_intervals(q):
    counts = q.groupby("window")[["tp", "fp", "attacks", "benign"]].sum().to_numpy()
    rng = np.random.default_rng(7)
    boot = counts[rng.integers(len(counts), size=(1000, len(counts)))].sum(axis=1)
    bounds = {}
    for i, name in enumerate(["recall", "fpr"]):
        valid = boot[:, i + 2] > 0
        vals = boot[valid, i] / boot[valid, i + 2]
        bounds[name + "_valid_draws"] = int(valid.sum())
        bounds[name + "_lo"], bounds[name + "_hi"] = np.quantile(vals, [.025, .975]) if len(vals) else (np.nan, np.nan)
    return bounds


def hashes(q, cols):
    # Canonical numeric dtypes prevent int/float representation differences across captures.
    values = q[cols].astype("float64").replace([np.inf, -np.inf], np.nan)
    return pd.util.hash_pandas_object(values.mask(values == 0, 0.), index=False)


def main():
    source, cols = inputs()
    path = acquire()
    archive_hash = digest(path)
    if archive_hash != "cd0d3eab5b2da73a377561492aafae078432e69c7932b6302a9fbd7f51429eca":
        raise ValueError("The BoT-IoT archive differs from the evaluated version")
    raw_rows = 0
    chunks = []
    with zipfile.ZipFile(path) as z:
        member, = [n for n in z.namelist() if n.endswith("/" + DATASET + ".csv")]
        with z.open(member) as stream:
            for q in pd.read_csv(stream, chunksize=100000):
                raw_rows += len(q)
                minutes = q.FLOW_START_MILLISECONDS // 60000
                chunks.append(q.loc[selected(minutes)].copy())
    target = pd.concat(chunks)
    selected_n = len(target)
    target = target[target.FLOW_END_MILLISECONDS < (target.FLOW_START_MILLISECONDS // 60000 + 1) * 60000]
    within = len(target)
    target = target.drop_duplicates()
    unique = len(target)
    target = target[~hashes(target, cols).isin(hashes(source, cols))].copy()
    target["row_id"] = target.index
    target["window"] = target.FLOW_START_MILLISECONDS // 60000
    target.reset_index(drop=True, inplace=True)
    assert len(target) and target.row_id.is_unique and set(target.Label.unique()) <= {0, 1}
    prep = joblib.load(ROOT / "models/preprocessor.joblib")
    x = prep.transform(target[cols].replace([np.inf, -np.inf], np.nan)).astype(np.float32)
    graphs = make_graphs(target, x)
    baseline = pd.read_csv(ROOT / "results/metrics.csv", float_precision="round_trip").query(
        "seed == 7 and held_out == 'Exploits' and partition == 'test' and operating_point == 'FPR0.01'")
    rows, scores = [], []
    for name in ["EGraphSAGE", "Autoencoder"]:
        ck = torch.load(ROOT / "models" / ("Exploits_7_" + name + ".pt"), weights_only=True)
        model = Autoencoder(ck["dimension"]) if name == "Autoencoder" else EGraphSAGE(ck["dimension"], ck["hidden_dim"])
        model.load_state_dict(ck["state_dict"])
        pred = ae_scores(model, x) if name == "Autoencoder" else graph_scores(model, graphs, len(target))
        t = baseline.loc[baseline.model == name, "threshold"].item()
        attacked = target.Label == 1
        flagged = pred > t
        detail = target[["row_id", "window", "Label", "Attack"]].assign(model=name, score=pred)
        scores.append(detail)
        counts = detail.assign(tp=flagged & attacked, fp=flagged & ~attacked, attacks=attacked, benign=~attacked)
        stats = metrics(target, pred, t)
        if not attacked.any():
            stats["recall"] = stats["ap"] = np.nan
        if attacked.all():
            stats["fpr"] = np.nan
        rows.append(dict(model=name, windows=target.window.nunique(), attack_windows=target.loc[attacked, "window"].nunique(),
                         benign_windows=target.loc[~attacked, "window"].nunique(), prevalence=attacked.mean(),
                         **stats, **window_intervals(counts)))
    pd.DataFrame(rows).to_csv(OUT / "v3_external.csv", index=False)
    pd.concat(scores).to_csv(OUT / "v3_scores.csv.gz", index=False)
    provenance = dict(archive_sha256=archive_hash, official_record=f"https://rdm.uq.edu.au/files/{RECORD}",
                      member=member, raw_rows=raw_rows, selection=selected_n, cross_minute_removed=selected_n-within,
                      exact_duplicates_removed=within-unique, source_overlaps_removed=unique-len(target),
                      retained=len(target), protocol_sha256=digest(ROOT / "configs/followup_protocol.md"))
    (OUT / "v3_provenance.json").write_text(json.dumps(provenance, indent=2))
    print(provenance)


if __name__ == "__main__":
    main()
