"""Paired packet-TTL retraining and out-of-source-host forest evaluation."""
import hashlib
import json
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from run_benchmark import ROOT, transformer, fit_neural, make_graphs, graph_scores, ae_scores, threshold, measure

OUT = ROOT / "results/followup"
OLD = ROOT / "results/revision_20261208"
FAMILIES = ["Exploits", "Fuzzers", "Generic", "Reconnaissance"]
SEED = 7


def inputs():
    OUT.mkdir(exist_ok=True)
    data = pd.read_csv(ROOT / "data/benchmark_flows.csv.gz")
    cols = json.loads((ROOT / "data/model_features.json").read_text())["raw_columns"]
    data[cols] = data[cols].replace([np.inf, -np.inf], np.nan)
    return data, cols


def forest():
    return RandomForestClassifier(n_estimators=100, min_samples_leaf=10, class_weight="balanced", random_state=SEED, n_jobs=1)


def ttl_ablation(data, cols):
    cfg = json.loads((ROOT / "configs/benchmark.json").read_text())
    train = data[data.partition == "train"]
    prep, keep = transformer(train[train.Label == 0], [c for c in cols if c not in {"MIN_TTL", "MAX_TTL"}])
    assert len(keep) == len(cols) - 2
    rows = []
    predictions = []
    for family in FAMILIES:
        parts = {s: q[(q.Attack != family) | (s in {"test", "later"})].reset_index(drop=True)
                 for s, q in data.groupby("partition")}
        xs = {s: prep.transform(q[keep]).astype(np.float32) for s, q in parts.items()}
        graphs = {s: make_graphs(q, xs[s]) for s, q in parts.items()}
        for name in ["RandomForest", "Autoencoder", "EdgeMLP", "EGraphSAGE"]:
            if name == "RandomForest":
                fitted = forest().fit(xs["train"], parts["train"].Label)
            else:
                dev = xs["development"]
                if name == "Autoencoder":
                    dev = dev[parts["development"].Label == 0]
                fitted, _, _, _ = fit_neural(name, xs["train"].shape[1],
                    xs["train"][parts["train"].Label == 0], dev, graphs["train"],
                    graphs["development"], SEED, cfg)
            scores = {}
            for s in ["calibration", "test", "later"]:
                if name == "RandomForest":
                    scores[s] = fitted.predict_proba(xs[s])[:, 1]
                elif name == "Autoencoder":
                    scores[s] = ae_scores(fitted, xs[s])
                else:
                    scores[s] = graph_scores(fitted, graphs[s], len(parts[s]))
                q = parts[s][["row_id", "Attack", "Label", "window"]].copy()
                predictions.append(q.assign(partition=s, held_out=family, model=name, score=scores[s]))
            t = threshold(scores["calibration"][parts["calibration"].Label == 0], .01)
            for s in ["test", "later"]:
                rows.append(dict(held_out=family, model=name, partition=s, seed=SEED,
                                 **measure(parts[s], scores[s], t, family)))
            print("TTL refit", family, name, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "without_packet_ttl.csv", index=False)
    pd.concat(predictions).to_csv(OUT / "ttl_scores.csv.gz", index=False)


def host_holdout(data, cols):
    def bucket(ip):
        return int.from_bytes(hashlib.sha256(ip.encode("ascii")).digest()[:8], "big") % 5
    groups = data.IPV4_SRC_ADDR.map({ip: bucket(ip) for ip in data.IPV4_SRC_ADDR.unique()})
    rows = []
    for group in range(5):
        train = data[(data.partition == "train") & (groups != group)]
        cal = data[(data.partition == "calibration") & (groups != group) & (data.Label == 0)]
        test = data[(data.partition == "test") & (groups == group)]
        if test.empty:
            continue
        assert set(test.IPV4_SRC_ADDR).isdisjoint(set(train.IPV4_SRC_ADDR) | set(cal.IPV4_SRC_ADDR))
        prep, keep = transformer(train[train.Label == 0], cols)
        x, xc, xt = [prep.transform(q[keep]).astype(np.float32) for q in (train, cal, test)]
        for family in FAMILIES:
            fit = train.Attack != family
            assert train.loc[fit, "Label"].nunique() == 2
            model = forest().fit(x[fit], train.loc[fit, "Label"])
            t = threshold(model.predict_proba(xc)[:, 1], .01)
            q = test[["row_id", "IPV4_SRC_ADDR", "window", "Attack", "Label"]].copy()
            rows.append(q.assign(group=group, held_out=family, threshold=t, score=model.predict_proba(xt)[:, 1]))
    scores = pd.concat(rows)
    metrics = []
    for family, q in scores.groupby("held_out"):
        assert q.row_id.is_unique and len(q) == (data.partition == "test").sum()
        unseen = q[q.Attack == family]
        counts = measure(q, q.score.to_numpy(), q.threshold.to_numpy(), family)
        del counts["threshold"]
        metrics.append(dict(held_out=family, sources=q.IPV4_SRC_ADDR.nunique(), unseen_sources=unseen.IPV4_SRC_ADDR.nunique(),
                            unseen_windows=unseen.window.nunique(), **counts))
    scores.to_csv(OUT / "host_scores.csv.gz", index=False)
    pd.DataFrame(metrics).to_csv(OUT / "source_host_holdout.csv", index=False)


if __name__ == "__main__":
    data, cols = inputs()
    ttl_ablation(data, cols)
    host_holdout(data, cols)
