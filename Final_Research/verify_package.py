"""Verify the frozen input snapshot before any replay rewrites generated files."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
manifest = json.loads((root / "paper/Revision_20261208/Revision_Manifest.json").read_text())
failed = []
for record in manifest["records"]:
    p = root / record["path"]
    # Only the historical folder guide moved. Verify its original bytes.
    if record['path']=='README.md' and (root/'docs/README_20261208.md').exists():
        p=root/'docs/README_20261208.md'
    if not p.is_file() or p.stat().st_size != record["bytes"]:
        failed.append(record["path"])
        continue
    with p.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != record["sha256"]:
            failed.append(record["path"])
if failed:
    raise SystemExit("Frozen snapshot mismatches:\n" + "\n".join(failed))
print(f"Matched all {len(manifest['records'])} frozen file hashes.")
