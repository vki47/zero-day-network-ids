"""Package only the frozen evidence and the current research edition."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

BASE = Path(__file__).resolve().parents[1]
OUT = BASE.parent / "Release_Packages"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build():
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    OUT.mkdir(exist_ok=True)
    names = {"verify_v2.py", "src/package_v2.py", "VERSION2.md",
             "paper/Study/Manuscript.pdf", "paper/Study/Manuscript.tex",
             "paper/Study/Defense_Guide.md", "paper/Study/weight_gap.pdf"}
    for version in ("1.0.0", "1.1.0", "1.2.0"):
        name = f"SHA256SUMS-v{version}.txt"
        names.add(name)
        for line in (BASE / name).read_text().splitlines():
            expected, item = line.split("  ", 1)
            assert (BASE / item).resolve().is_relative_to(BASE)
            assert digest(BASE / item) == expected, item
            names.add(item)
    manifest = "SHA256SUMS-v2.0.0.txt"
    (BASE / manifest).write_text("".join(f"{digest(BASE/n)}  {n}\n" for n in sorted(names)),
                                 encoding="ascii", newline="\n")
    archive = OUT / "NetFlow-verification-v2.0.0.zip"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        test = folder / "release.zip"
        with zipfile.ZipFile(test, "w") as z:
            for name in sorted(names | {manifest}):
                p = BASE / name
                assert p.suffix in {".py", ".tex", ".txt", ".md", ".pdf", ".csv", ".json"}
                assert p.stat().st_size < 8_000_000
                z.writestr(zipfile.ZipInfo(name), p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with zipfile.ZipFile(test) as z:
            z.extractall(folder)
        cmd = [sys.executable, "-B", "verify_v2.py"]
        subprocess.run(cmd, cwd=folder, check=True)
        with (folder / "results/transfer/summary.csv").open("ab") as f:
            f.write(b"x")
        failed = subprocess.run(cmd, cwd=folder, capture_output=True)
        assert failed.returncode and b"summary.csv" in failed.stderr
        print("PASS  Modified CSV rejected in temporary copy")
        archive.write_bytes(test.read_bytes())
    files = [archive, BASE / "paper/Study/Manuscript.pdf", BASE / "paper/Study/Defense_Guide.md"]
    (OUT / manifest).write_text("".join(f"{digest(p)}  {p.name}\n" for p in files), encoding="ascii", newline="\n")
    print(archive.name, archive.stat().st_size, digest(archive))


if __name__ == "__main__":
    build()
