"""Write LaTeX numbers from the verified operating-point tables."""
import json
import pandas as pd
from followup_source import ROOT, OUT, OLD, FAMILIES


def main():
    assert json.loads((OUT / "score_verification.json").read_text())["all_passed"]
    original = pd.read_csv(ROOT / "results/metrics.csv")
    original = original[(original.seed == 7) & original.held_out.isin(FAMILIES) &
                        (original.operating_point == "FPR0.01")]
    rf = pd.read_csv(OLD / "feature_ablations.csv")
    full = pd.concat([original, rf[rf.variant == "all"].assign(model="RandomForest")])
    reduced = pd.read_csv(OUT / "without_packet_ttl.csv")
    out = []
    def macro(name, value):
        out.append(r"\newcommand{\%s}{%s}" % (name, value))
    def row(cells):
        return " & ".join(str(c) for c in cells) + r" \\"
    names = {"EGraphSAGE": "E-GraphSAGE", "Autoencoder": "Autoencoder", "EdgeMLP": "Edge MLP", "RandomForest": "Forest"}
    rows = []
    for name, label in names.items():
        for title, df in [("Full", full), ("No TTL", reduced)]:
            m = df[df.model == name].groupby("partition")[["unseen_recall", "fpr"]].mean() * 100
            rows.append(row([label, title] + [f"{m.loc[s, k]:.2f}" for s in ["test", "later"] for k in ["unseen_recall", "fpr"]]))
    macro("AblationRows", "\n".join(rows))
    hosts = pd.read_csv(OUT / "source_host_holdout.csv")
    macro("HostFpr", f"{100*hosts.fpr.mean():.2f}")
    macro("HostRecall", f"{100*hosts.unseen_recall.mean():.2f}")
    v1 = pd.read_csv(OUT / "v1_target_controls.csv")
    old = pd.read_csv(OLD / "external_metrics.csv")
    rows = []
    for _, r in v1.iterrows():
        a = old[(old.target == r.target) & (old.model == "RandomForest") & (old.seed == 7)]
        local = r.target.replace("NF-", "").replace("CSE-CIC-IDS2018", "CIC-2018")
        for label, q in [("Source", a[a.calibration == "source_threshold"].iloc[0]),
                         ("Oracle", a[a.calibration == "oracle_target_recalibration"].iloc[0]), ("Local", r)]:
            rows.append(row([local, label, f"{100*q.recall:.2f}", f"{100*q.fpr:.2f}", f"{q.ap:.3f}"]))
    macro("TransferRows", "\n".join(rows))
    v3 = pd.read_csv(OUT / "v3_external.csv").set_index("model")
    r = v3.loc["EGraphSAGE"]
    p = json.loads((OUT / "v3_provenance.json").read_text())
    for name, val in [("RawRows", p["raw_rows"]), ("SelectedRows", p["selection"]), ("CrossRemoved", p["cross_minute_removed"]),
                      ("DupRemoved", p["exact_duplicates_removed"]), ("OverlapRemoved", p["source_overlaps_removed"]),
                      ("ExtRows", r.n), ("ExtAttacks", r.attacks), ("ExtBenign", r.benign),
                      ("ExtWindows", r.windows), ("AttackWindows", r.attack_windows), ("BenignWindows", r.benign_windows)]:
        macro(name, f"{int(val):,}")
    macro("Prevalence", f"{100*r.prevalence:.2f}")
    rows = []
    for name in ["EGraphSAGE", "Autoencoder"]:
        q = v3.loc[name]
        rows.append(row([names[name], f"{int(q.tp):,}", f"{int(q.fp):,}", f"{100*q.recall:.2f}", f"{100*q.fpr:.2f}", f"{q.ap:.4f}"]))
        prefix = "Graph" if name == "EGraphSAGE" else "Auto"
        for key, suffix in [("recall", "Recall"), ("fpr", "Fpr")]:
            macro(prefix+suffix, f"{100*q[key]:.2f}")
            macro(prefix+suffix+"Range", f"{100*q[key+'_lo']:.2f}--{100*q[key+'_hi']:.2f}")
    macro("ExternalRows", "\n".join(rows))
    dest = ROOT / "paper/Followup/measurements.tex"
    dest.write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
