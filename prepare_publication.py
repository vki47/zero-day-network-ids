"""Prepare a scoped, verifiable Zenodo release candidate; never publish it."""

from pathlib import Path
import hashlib
import json
import shutil
import zipfile

ROOT = Path(__file__).resolve().parent
PACKAGES = ROOT / "Release_Packages"
OUT = PACKAGES / "Zenodo"
FROZEN = PACKAGES / "NetFlow-verification-v2.0.0.zip"
EXPECTED = "1b22fa72d3caca88d660058db1e987769f2be7919821162423328955b084196b"
DEST = OUT / "NetFlow-reproducibility-v2.0.1-candidate.zip"
DOCS = ("LICENSE", "LICENSE-PAPER.md", "LICENSING.md", "DATA_LICENSE.md",
        "THIRD_PARTY_NOTICES.md", "CITATION.cff", "CHANGELOG.md")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    assert digest(FROZEN.read_bytes()) == EXPECTED, "Frozen research ZIP changed"
    OUT.mkdir(exist_ok=True)
    with zipfile.ZipFile(FROZEN) as original:
        assert original.testzip() is None
        names = original.namelist()
        assert len(names) == len(set(names)), "Duplicate paths"
        for name in names:
            assert not name.startswith(("/", "\\")) and ".." not in Path(name).parts
        manifest = original.read("SHA256SUMS-v2.0.0.txt").decode().splitlines()
        for line in manifest:
            expected, name = line.split("  ", 1)
            assert digest(original.read(name)) == expected, name
        entries = {f"Final_Research/{name}": original.read(name) for name in names}

    for name in DOCS:
        entries[name] = (ROOT / name).read_bytes()
    license_path = "Final_Research/references/authors_reference_LICENSE.txt"
    entries[license_path] = (ROOT / license_path).read_bytes()
    entries["README-ARCHIVE.md"] = (
        "# NetFlow reproducibility release candidate\n\n"
        "Research edition: v2.0.0. Packaging revision: proposed v2.0.1.\n\n"
        "The frozen research files are unchanged, located in `Final_Research/`. "
        "Original software is MIT; original manuscripts are CC BY 4.0; "
        "data-derived materials remain subject to source terms. See `LICENSING.md`, "
        "`DATA_LICENSE.md`, and `THIRD_PARTY_NOTICES.md`. The two authors approved "
        "these license choices. This candidate must not be distributed publicly until "
        "remaining rights to share data-derived aggregates have been checked. "
        "The upstream Apache license is included for attribution; reference code and notebook "
        "mentioned in the notices are not in this compact archive.\n\n"
        "Use Python 3.14, install `requirements-review.txt` from `Final_Research/`, "
        "and run `python -B verify_v2.py` there to check saved aggregate evidence. "
        "These checks do not retrain models or constitute independent replication.\n\n"
        f"Original verification ZIP SHA-256: `{EXPECTED}`.\n"
        "No DOI has been assigned to this candidate.\n"
    ).encode()
    manifest_name = "SHA256SUMS-publication.txt"
    entries[manifest_name] = "".join(f"{digest(entries[n])}  {n}\n" for n in sorted(entries)).encode()
    with zipfile.ZipFile(DEST, "w") as z:
        for name in sorted(entries):
            z.writestr(zipfile.ZipInfo(name), entries[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(DEST) as z:
        assert z.testzip() is None
        for line in z.read(manifest_name).decode().splitlines():
            expected, name = line.split("  ", 1)
            assert digest(z.read(name)) == expected, name
    paper = ROOT / "preprint" / "Detecting_Unseen_Network_Intrusions_Preprint.pdf"
    shutil.copyfile(paper, OUT / paper.name)
    shutil.copyfile(ROOT / "LICENSE-PAPER.md", OUT / "LICENSE-PAPER.md")
    abstract = (PACKAGES / "arXiv" / "Metadata.txt").read_text(encoding="utf-8").split("Abstract\n", 1)[1].split("\n\nComments", 1)[0].strip()
    metadata = {
        "paper": {
            "title": "Detecting Unseen Network Intrusions Across Time and Networks",
            "type": "Publication / Preprint",
            "authors": ["Vignesh Suresh", "Rithish Kumaran J"],
            "version": "2.0.0", "license": "CC BY 4.0",
            "abstract": abstract,
            "keywords": ["Network intrusion detection", "NetFlow", "E-GraphSAGE", "autoencoder", "Isolation Forest", "threshold calibration"],
            "publication_date": "Use the actual date the preprint first became public; verify rather than inventing a date.",
            "sha256": digest(paper.read_bytes()), "file": paper.name,
            "source": "https://github.com/vki47/zero-day-network-ids/blob/main/preprint/Detecting_Unseen_Network_Intrusions_Preprint.pdf",
            "status": "Preprint; not peer reviewed; no DOI yet"
        },
        "research_package": {
            "title": "Detecting Unseen Network Intrusions Across Time and Networks: Code and Reproducibility Package",
            "type": "Software", "authors": ["Vignesh Suresh", "Rithish Kumaran J"],
            "research_version": "2.0.0", "packaging_revision": "2.0.1 candidate",
            "license": "Mixed: MIT for original software, CC BY 4.0 for original manuscripts; data terms preserved",
            "file": DEST.name, "sha256": digest(DEST.read_bytes()),
            "status": "Local candidate; public deposit pending data-derived aggregate rights review"
        }
    }
    (OUT / "Deposit-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: {len(manifest)} frozen research hashes; {len(entries)-1} publication file hashes")
    print(f"{DEST}: {DEST.stat().st_size} bytes; SHA256 {digest(DEST.read_bytes())}")
    print("No upload or publication performed.")


if __name__ == "__main__":
    main()
