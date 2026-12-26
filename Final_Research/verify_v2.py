"""Verify v2.0.0 without downloads or model deserialization."""
import csv
import hashlib
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
if not __debug__:
    raise SystemExit("Run with assertions enabled.")


def records(path):
    with (BASE / path).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def verify():
    manifest = (BASE / "SHA256SUMS-v2.0.0.txt").read_text().splitlines()
    for line in manifest:
        digest, name = line.split("  ", 1)
        path = (BASE / name).resolve()
        if not path.is_relative_to(BASE) or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Changed file " + name)
    print(f"PASS  {len(manifest)} v2 files", flush=True)
    subprocess.run([sys.executable, "-B", str(BASE / "verify_extension.py"), "1.2.0"], check=True)
    tex = (BASE / "paper/Study/Manuscript.tex").read_text(encoding="utf-8")
    labels = re.findall(r"\\label\{(.*?)\}", tex)
    assert len(labels) == len(set(labels)) == 10
    assert set(labels) == set(re.findall(r"\\ref\{(.*?)\}", tex))
    cited = [k for group in re.findall(r"\\cite\{(.*?)\}", tex) for k in group.split(",")]
    assert list(dict.fromkeys(cited)) == re.findall(r"\\bibitem\{(.*?)\}", tex)
    for file in ("Time/temporal", "Time/weights", "Time/contexts", "Extended/decisions", "Extended/removed"):
        rows = (BASE / ("paper/" + file + ".tex")).read_text(encoding="utf-8-sig").strip()
        assert rows in tex, file
    count = 0
    for row in records("results/time/weighting.csv"):
        key = row["dataset"], row["model"], row["metric"]
        names = {("bot", "IsolationForest", "recall"): "BoT",
                 ("ton", "EGraphSAGE", "fpr"): "ToN", ("cic", "EGraphSAGE", "recall"): "CIC"}
        if row["width"] != "1" or key not in names:
            continue
        prefix = names[key] + (" original &" if row["sample"] == "original" else " new &")
        line, = (line for line in tex.splitlines() if line.startswith(prefix))
        numbers = re.findall(r"-?\d+\.\d+", line.replace("--", " "))
        assert line.split("&")[1] == row["bins"]
        assert numbers == [format(100 * float(row[k]), ".2f") for k in
                           ("gap", "gap_lo", "gap_hi", "loo_low", "loo_high")], prefix
        count += 1
    assert count == 6
    reverse = [r for r in records("results/transfer/ton_local.csv")
               if r["method"] == "reverse" and r["model"] == "EGraphSAGE"]
    assert len(reverse) == 6
    assert all(int(r["tp"]) == 0 for r in reverse if r["policy"] == "source")
    for r in reverse:
        if r["policy"] == "recal" and r["seed"] in ("7", "19"):
            for k in ("tp", "fp"):
                assert format(int(r[k]), ",") in tex
    print("PASS  Five inherited tables, six influence rows, reverse example and cross-references.")
    print("This checks saved evidence. It does not repeat training or establish independent replication.")


if __name__ == "__main__":
    verify()
