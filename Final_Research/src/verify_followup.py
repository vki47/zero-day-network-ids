"""Recompute operating points from score exports; requires no checkpoints or archives."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/followup"
FAMILIES = {"Exploits", "Fuzzers", "Generic", "Reconnaissance"}


def read(name):
    return pd.read_csv(OUT / name, float_precision="round_trip")


def check(record, q, threshold):
    y = q.Label == 1
    positive = q.score > threshold
    assert q.row_id.is_unique and len(q) == record.n
    tp, fp = int((positive & y).sum()), int((positive & ~y).sum())
    for key, value in dict(tp=tp, fp=fp, tn=(~y).sum()-fp, fn=y.sum()-tp,
                           attacks=y.sum(), benign=(~y).sum()).items():
        assert record[key] == value, key
    for key, value in dict(fpr=positive[~y].mean(), recall=positive[y].mean(),
                           ap=average_precision_score(y, q.score)).items():
        np.testing.assert_allclose(record[key], value, rtol=1e-12, atol=1e-12)
    if "held_out" in record:
        u = q.Attack == record.held_out
        assert record.unseen_n == u.sum()
        np.testing.assert_allclose(record.unseen_recall, positive[u].mean())


def main():
    protocol = hashlib.sha256((ROOT / "configs/followup_protocol.md").read_bytes()).hexdigest()
    assert protocol == "958c499dffad4f7dbeec157235c2bd7004af523cd1cd58f1d68015143aee6825"
    ttl = read("ttl_scores.csv.gz")
    metrics = read("without_packet_ttl.csv")
    assert len(metrics) == 32 and set(metrics.held_out) == FAMILIES
    assert not metrics.duplicated(["model", "held_out", "partition"]).any()
    for _, row in metrics.iterrows():
        subset = ttl[(ttl.model == row.model) & (ttl.held_out == row.held_out)]
        cal = subset[(subset.partition == "calibration") & (subset.Label == 0)]
        t = np.sort(cal.score)[int(np.ceil(.99 * (len(cal)+1))) - 1]
        assert t == row.threshold
        check(row, subset[subset.partition == row.partition], t)
    hosts = read("host_scores.csv.gz")
    host_metrics = read("source_host_holdout.csv")
    assert set(host_metrics.held_out) == FAMILIES and len(host_metrics) == 4
    for _, row in host_metrics.iterrows():
        q = hosts[hosts.held_out == row.held_out]
        assert q.IPV4_SRC_ADDR.map(lambda s: int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], "big") % 5).eq(q.group).all()
        check(row, q, q.threshold)
    controls = read("v1_target_controls.csv")
    assert set(controls.target) == {"NF-ToN-IoT", "NF-CSE-CIC-IDS2018"} and len(controls) == 2
    for _, row in controls.iterrows():
        check(row, read(row.target + "_control_scores.csv.gz"), row.threshold)
    external = read("v3_external.csv")
    scores = read("v3_scores.csv.gz")
    base = pd.read_csv(ROOT / "results/metrics.csv", float_precision="round_trip")
    base = base.query("held_out == 'Exploits' and seed == 7 and partition == 'test' and operating_point == 'FPR0.01'")
    assert set(external.model) == {"Autoencoder", "EGraphSAGE"} and len(external) == 2
    for _, row in external.iterrows():
        q = scores[scores.model == row.model]
        assert row.threshold == base.loc[base.model == row.model, "threshold"].item()
        check(row, q, row.threshold)
        assert row.windows == q.window.nunique() and row.attack_windows == q[q.Label == 1].window.nunique()
        assert row.benign_windows == q.loc[q.Label == 0, "window"].nunique()
        windows = sorted(q.window.unique())
        draws = np.random.default_rng(7).choice(len(windows), size=(1000, len(windows)))
        for label, metric in [(0, "fpr"), (1, "recall")]:
            subset = q[q.Label == label]
            counts = (subset.score > row.threshold).groupby(subset.window).agg(["sum", "size"])
            sampled = counts.reindex(windows, fill_value=0).to_numpy()[draws].sum(axis=1)
            valid = sampled[:, 1] > 0
            assert valid.sum() == row[metric + "_valid_draws"]
            bounds = np.percentile(sampled[valid, 0] / sampled[valid, 1], [2.5, 97.5])
            np.testing.assert_allclose(bounds, [row[metric + "_lo"], row[metric + "_hi"]], atol=1e-12)
    report = dict(ttl_metric_rows=len(metrics), source_host_folds=hosts.held_out.nunique(),
                  v1_target_controls=len(controls), v3_checkpoint_evaluations=len(external),
                  protocol_sha256=protocol, all_passed=True)
    (OUT / "score_verification.json").write_text(json.dumps(report, indent=2))
    print(report)


if __name__ == "__main__":
    main()
