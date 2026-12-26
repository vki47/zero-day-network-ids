"""Within-target controls on the exact V1 test rows used for source transfer."""
import json
import zipfile
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from followup_source import inputs, OUT, OLD, ROOT, transformer, threshold
from revision_external import digest, metrics


def main():
    data, _ = inputs()
    source = data[data.partition == "train"]
    provenance = json.loads((OLD / "external_provenance.json").read_text())
    cols = provenance["common_features"]
    distributions, outcomes = [], []
    for record in provenance["datasets"]:
        name = record["dataset"]
        archive = ROOT / "data/external" / name / (name + ".zip")
        assert digest(archive) == record["archive_sha256"]
        manifest = pd.read_csv(OLD / (name + "_sample_manifest.csv.gz"))
        wanted = set(manifest.row_id)
        chunks = []
        with zipfile.ZipFile(archive) as z, z.open(record["csv_member"]) as stream:
            for q in pd.read_csv(stream, usecols=cols + ["Label"], chunksize=150000):
                chunks.append(q[q.index.isin(wanted)].copy())
        retained = pd.concat(chunks)
        assert set(retained.index) == wanted
        train = retained[retained.index % 10 == 0]
        cal = retained[(retained.index % 10 == 5) & (retained.Label == 0)]
        test = retained[retained.index % 5 != 0]
        assert len(test) == record["retained_target_test_rows"] and test.Label.sum() == record["target_test_attacks"]
        prep, keep = transformer(train[train.Label == 0], cols)
        x, xc, xt = [prep.transform(q[keep]).astype(np.float32) for q in (train, cal, test)]
        model = RandomForestClassifier(n_estimators=200, min_samples_leaf=10, class_weight="balanced",
                                       random_state=7, n_jobs=1).fit(x, train.Label)
        t = threshold(model.predict_proba(xc)[:, 1], .01)
        pred = model.predict_proba(xt)[:, 1]
        outcomes.append(dict(target=name, train_n=len(train), train_attacks=int(train.Label.sum()), cal_benign=len(cal),
                             prevalence=test.Label.mean(), **metrics(test, pred, t)))
        test[["Label"]].assign(score=pred).to_csv(OUT / (name + "_control_scores.csv.gz"), index_label="row_id")
        for col in cols:
            for subset in ["all", "benign"]:
                a = source if subset == "all" else source[source.Label == 0]
                b = test if subset == "all" else test[test.Label == 0]
                stats = {}
                for label, q in [("source", a), ("target", b)]:
                    for suffix, v in q[col].quantile([.25, .5, .75]).items():
                        stats[label + "_q" + str(int(suffix * 100))] = v
                distributions.append(dict(target=name, subset=subset, feature=col,
                    target_unseen_category_fraction=(~b[col].isin(a[col])).mean() if col in {"L4_DST_PORT", "PROTOCOL", "L7_PROTO"} else None,
                    **stats))
        print("V1 target control", name, flush=True)
    pd.DataFrame(distributions).to_csv(OUT / "v1_distributions.csv", index=False)
    pd.DataFrame(outcomes).to_csv(OUT / "v1_target_controls.csv", index=False)


if __name__ == "__main__":
    main()
